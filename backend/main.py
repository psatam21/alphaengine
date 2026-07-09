"""
AlphaEngine — FastAPI Web Server
Exposes endpoints for submitting and listing backtests, loading configuration,
and viewing reports.

Persistence: completed BacktestResult objects are saved as JSON to the
`backtest_results` table in alphaengine.db so they survive server restarts.
"""
import uuid
import json
import sqlite3
from pathlib import Path
from datetime import datetime
import os
import jwt
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any

# Security Configuration
from models import BacktestRequest, BacktestResult, BacktestSummary, BacktestStatus
from engine.data_audit import get_data_audit
from engine.run import run_backtest_job
from engine.registry import get_options, get_page_config

JWT_SECRET = os.environ.get("ADMIN_JWT_SECRET", "AlphaEngineSecretKey_ChangeMeInProd")
JWT_ALGORITHM = "HS256"
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

security = HTTPBearer()
security_optional = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token")


def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(security_optional)):
    """Return the logged-in username, or None for anonymous (guest) requests."""
    if credentials is None:
        return None
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token")


# Guest rate limiting — ponytail: in-memory per-IP counter, resets on restart;
# move to the DB if the server ever runs multiple workers.
GUEST_DAILY_LIMIT = int(os.environ.get("GUEST_DAILY_LIMIT", "5"))
GUEST_RUNS: Dict[str, List[str]] = {}

def check_guest_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    today = datetime.utcnow().date().isoformat()
    runs = [d for d in GUEST_RUNS.get(ip, []) if d == today]
    if len(runs) >= GUEST_DAILY_LIMIT:
        raise HTTPException(
            status_code=429,
            detail=f"Guest limit of {GUEST_DAILY_LIMIT} backtests/day reached. Log in for unlimited runs.",
        )
    GUEST_RUNS[ip] = runs + [today]

app = FastAPI(title="AlphaEngine BetaAnalytics API", version="1.0.0")

# Enable CORS for frontend integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/auth/login")
def login(payload: Dict[str, str]):
    username = payload.get("username")
    password = payload.get("password")
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        token = jwt.encode({"sub": username}, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return {"token": token}
    raise HTTPException(status_code=401, detail="Incorrect username or password")


# ── Storage ───────────────────────────────────────────────────────────────────
# In-memory cache (fast reads); persisted to SQLite on completion.
BACKTEST_QUEUE: Dict[str, BacktestResult] = {}
DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parent / "alphaengine.db"))


# ── DB Helpers ────────────────────────────────────────────────────────────────

def _ensure_results_table():
    """Create the backtest_results table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS backtest_results (
            ticket_id   TEXT PRIMARY KEY,
            name        TEXT,
            status      TEXT,
            from_date   TEXT,
            to_date     TEXT,
            created_at  TEXT,
            result_json TEXT
        )
    """)
    conn.commit()
    conn.close()


def _save_result(result: BacktestResult):
    """Persist a completed result to SQLite."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            """INSERT OR REPLACE INTO backtest_results
               (ticket_id, name, status, from_date, to_date, created_at, result_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                result.ticket_id,
                result.config.portfolio.name if result.config else "",
                result.status.value,
                result.config.portfolio.from_date if result.config else "",
                result.config.portfolio.to_date if result.config else "",
                result.created_at or datetime.utcnow().isoformat(),
                result.model_dump_json(),
            ),
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[persistence] Failed to save {result.ticket_id}: {e}")


def _load_all_results() -> Dict[str, BacktestResult]:
    """Load all persisted results from SQLite into memory."""
    results: Dict[str, BacktestResult] = {}
    try:
        conn = sqlite3.connect(DB_PATH)
        rows = conn.execute(
            "SELECT ticket_id, result_json FROM backtest_results ORDER BY created_at"
        ).fetchall()
        conn.close()
        for ticket_id, json_str in rows:
            try:
                results[ticket_id] = BacktestResult.model_validate_json(json_str)
            except Exception as e:
                print(f"[persistence] Failed to deserialize {ticket_id}: {e}")
    except Exception as e:
        print(f"[persistence] Failed to load results: {e}")
    return results


def _delete_result_db(ticket_id: str):
    """Remove a result from SQLite."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM backtest_results WHERE ticket_id = ?", (ticket_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[persistence] Failed to delete {ticket_id}: {e}")


# ── Startup ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    """Create persistence table and load any saved results."""
    _ensure_results_table()
    loaded = _load_all_results()
    BACKTEST_QUEUE.update(loaded)
    print(f"[startup] Loaded {len(loaded)} persisted backtests from DB.")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    """Verify API and DB status."""
    try:
        conn = sqlite3.connect(DB_PATH)
        scrip_count = conn.execute("SELECT COUNT(*) FROM scrips").fetchone()[0]
        price_count = conn.execute("SELECT COUNT(*) FROM daily_prices").fetchone()[0]
        saved_count = conn.execute("SELECT COUNT(*) FROM backtest_results").fetchone()[0]
        conn.close()
        return {
            "status": "healthy",
            "database": {
                "connected": True,
                "scrips_loaded": scrip_count,
                "prices_loaded": price_count,
                "saved_backtests": saved_count,
            },
        }
    except Exception as e:
        return {"status": "degraded", "database": {"connected": False, "error": str(e)}}


@app.get("/api/backtest/config")
def backtest_config():
    """Load page-level backtest defaults and supported config lists."""
    return get_page_config()


@app.get("/api/backtest/options")
def backtest_options():
    """Load AlphaEngine option registry for dropdowns and engine support."""
    return get_options()


@app.get("/api/backtest/data-audit")
def backtest_data_audit():
    """Show data coverage gaps that affect backtest accuracy."""
    return get_data_audit()


@app.post("/api/backtest", response_model=BacktestSummary)
def submit_backtest(request: BacktestRequest, background_tasks: BackgroundTasks, http_request: Request, user: str = Depends(get_optional_user)):
    """Submit a backtest. Guests are rate-limited; logged-in users are not."""
    if user is None:
        check_guest_limit(http_request)
    ticket_id = f"T{uuid.uuid4().hex[:6].upper()}"

    result = BacktestResult(
        ticket_id=ticket_id,
        status=BacktestStatus.PENDING,
        config=request,
        created_at=datetime.utcnow().isoformat(),
    )
    BACKTEST_QUEUE[ticket_id] = result

    def run_async():
        BACKTEST_QUEUE[ticket_id].status = BacktestStatus.PROCESSING
        try:
            res = run_backtest_job(request, ticket_id)
            BACKTEST_QUEUE[ticket_id] = res
            _save_result(res)  # persist on success
        except Exception as e:
            BACKTEST_QUEUE[ticket_id].status = BacktestStatus.ERROR
            BACKTEST_QUEUE[ticket_id].error_message = str(e)
            print(f"Error executing backtest {ticket_id}: {e}")

    background_tasks.add_task(run_async)

    freq_val = getattr(request.portfolio.rebalance_frequency, "value",
                       str(request.portfolio.rebalance_frequency))
    freq_label = {"3": "Monthly", "6": "Quarterly", "12": "Semi-Annual", "24": "Annual"}.get(
        freq_val, freq_val
    )

    return BacktestSummary(
        ticket_id=ticket_id,
        name=request.portfolio.name,
        status=BacktestStatus.PENDING,
        from_date=request.portfolio.from_date,
        to_date=request.portfolio.to_date,
        num_stocks=request.portfolio.top_stocks_count,
        weighting_method=str(request.portfolio.weighting_method_1),
        rebalance_frequency=freq_label,
        created_at=datetime.utcnow().isoformat(),
    )


@app.get("/api/backtests", response_model=List[BacktestSummary])
def list_backtests():
    """List all submitted backtests and their statuses (public — results are shareable)."""
    summaries = []
    for ticket_id, result in BACKTEST_QUEUE.items():
        cagr = result.portfolio_metrics.cagr if result.portfolio_metrics else None
        sharpe = result.portfolio_metrics.sharpe_ratio if result.portfolio_metrics else None

        freq_val = ""
        if result.config:
            freq_val = getattr(result.config.portfolio.rebalance_frequency, "value",
                               str(result.config.portfolio.rebalance_frequency))
        freq_label = {"3": "Monthly", "6": "Quarterly", "12": "Semi-Annual", "24": "Annual"}.get(
            freq_val, freq_val
        )

        summaries.append(BacktestSummary(
            ticket_id=ticket_id,
            name=result.config.portfolio.name if result.config else "Unknown",
            status=result.status,
            from_date=result.config.portfolio.from_date if result.config else "",
            to_date=result.config.portfolio.to_date if result.config else "",
            num_stocks=result.config.portfolio.top_stocks_count if result.config else 0,
            weighting_method=str(result.config.portfolio.weighting_method_1) if result.config else "",
            rebalance_frequency=freq_label,
            created_at=result.created_at or "",
            cagr=cagr,
            sharpe=sharpe,
        ))
    return sorted(summaries, key=lambda x: x.created_at, reverse=True)


@app.get("/api/backtest/{ticket_id}", response_model=BacktestResult)
def get_backtest_result(ticket_id: str):
    """Retrieve detailed results for a backtest ticket (public — powers share links)."""
    if ticket_id not in BACKTEST_QUEUE:
        raise HTTPException(status_code=404, detail="Backtest ticket not found")
    return BACKTEST_QUEUE[ticket_id]


@app.delete("/api/backtest/{ticket_id}")
def delete_backtest(ticket_id: str, user: str = Depends(get_current_user)):
    """Delete a backtest ticket from queue and DB."""
    if ticket_id not in BACKTEST_QUEUE:
        raise HTTPException(status_code=404, detail="Backtest ticket not found")
    del BACKTEST_QUEUE[ticket_id]
    _delete_result_db(ticket_id)
    return {"message": f"Ticket {ticket_id} deleted successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
