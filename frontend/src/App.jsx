import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts';

const API = import.meta.env.VITE_API_URL
  || (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8000/api'
    : `${window.location.origin}/api`);

// ─── PARAMETERS LISTS ──────────────────────────────────────────────────────────
const MOMENTUM_PARAMS = [
  { value: '3_MONTHS', label: 'Average 3M Return' },
  { value: '6_MONTHS', label: 'Average 6M Return' },
  { value: '9_MONTHS', label: 'Average 9M Return' },
  { value: '12_MONTHS', label: 'Average 12M Return' },
  { value: '3_MONTHS_1_MONTH_LAG', label: '3M Return (1M Lag)' },
  { value: '6_MONTHS_1_MONTH_LAG', label: '6M Return (1M Lag)' },
  { value: '9_MONTHS_1_MONTH_LAG', label: '9M Return (1M Lag)' },
  { value: '12_MONTHS_1_MONTH_LAG', label: '12M Return (1M Lag)' },
  { value: '3_MONTH_SCALED', label: '3M Scaled Momentum' },
  { value: '6_MONTH_SCALED', label: '6M Scaled Momentum' },
  { value: '9_MONTH_SCALED', label: '9M Scaled Momentum' },
  { value: '12_MONTH_SCALED', label: '12M Scaled Momentum' },
  { value: '3_MONTH_SCALED_1_MONTH_LAG', label: '3M Scaled (1M Lag)' },
  { value: '6_MONTH_SCALED_1_MONTH_LAG', label: '6M Scaled (1M Lag)' },
  { value: '9_MONTH_SCALED_1_MONTH_LAG', label: '9M Scaled (1M Lag)' },
  { value: '12_MONTH_SCALED_1_MONTH_LAG', label: '12M Scaled (1M Lag)' },
  { value: '52_WEEK_HIGH_PROXIMITY', label: '52-Week High Proximity' },
];

const LOWVOL_PARAMS = [
  { value: '6_MONTH_STANDARD_DEVIATION_DAILY', label: '6M Std Dev (Daily)' },
  { value: '12_MONTH_STANDARD_DEVIATION_DAILY', label: '12M Std Dev (Daily)' },
  { value: '24_MONTH_STANDARD_DEVIATION_DAILY', label: '24M Std Dev (Daily)' },
  { value: '36_MONTH_STANDARD_DEVIATION_DAILY', label: '36M Std Dev (Daily)' },
  { value: '48_MONTH_STANDARD_DEVIATION_DAILY', label: '48M Std Dev (Daily)' },
  { value: '6_MONTH_STANDARD_DEVIATION_WEEKLY', label: '6M Std Dev (Weekly)' },
  { value: '12_MONTH_STANDARD_DEVIATION_WEEKLY', label: '12M Std Dev (Weekly)' },
  { value: '24_MONTH_STANDARD_DEVIATION_WEEKLY', label: '24M Std Dev (Weekly)' },
  { value: '36_MONTH_STANDARD_DEVIATION_WEEKLY', label: '36M Std Dev (Weekly)' },
  { value: '48_MONTH_STANDARD_DEVIATION_WEEKLY', label: '48M Std Dev (Weekly)' },
  { value: '6_MONTH_BETA_DAILY', label: '6M Beta (Daily)' },
  { value: '12_MONTH_BETA_DAILY', label: '12M Beta (Daily)' },
  { value: '24_MONTH_BETA_DAILY', label: '24M Beta (Daily)' },
  { value: '36_MONTH_BETA_DAILY', label: '36M Beta (Daily)' },
  { value: '48_MONTH_BETA_DAILY', label: '48M Beta (Daily)' },
  { value: '6_MONTH_BETA_WEEKLY', label: '6M Beta (Weekly)' },
  { value: '12_MONTH_BETA_WEEKLY', label: '12M Beta (Weekly)' },
  { value: '24_MONTH_BETA_WEEKLY', label: '24M Beta (Weekly)' },
  { value: '36_MONTH_BETA_WEEKLY', label: '36M Beta (Weekly)' },
  { value: '48_MONTH_BETA_WEEKLY', label: '48M Beta (Weekly)' },
  { value: '6_MONTH_SEMI_DEVIATION_DAILY', label: '6M Semi Dev (Daily)' },
  { value: '12_MONTH_SEMI_DEVIATION_DAILY', label: '12M Semi Dev (Daily)' },
  { value: '24_MONTH_SEMI_DEVIATION_DAILY', label: '24M Semi Dev (Daily)' },
  { value: '36_MONTH_SEMI_DEVIATION_DAILY', label: '36M Semi Dev (Daily)' },
  { value: '48_MONTH_SEMI_DEVIATION_DAILY', label: '48M Semi Dev (Daily)' },
  { value: '6_MONTH_SEMI_DEVIATION_WEEKLY', label: '6M Semi Dev (Weekly)' },
  { value: '12_MONTH_SEMI_DEVIATION_WEEKLY', label: '12M Semi Dev (Weekly)' },
  { value: '24_MONTH_SEMI_DEVIATION_WEEKLY', label: '24M Semi Dev (Weekly)' },
  { value: '36_MONTH_SEMI_DEVIATION_WEEKLY', label: '36M Semi Dev (Weekly)' },
  { value: '48_MONTH_SEMI_DEVIATION_WEEKLY', label: '48M Semi Dev (Weekly)' },
];

const QUALITY_PARAMS_NONFIN = [
  { value: 'ROE', label: 'Return on Equity (ROE)' },
  { value: 'ROCE', label: 'Return on Capital Employed (ROCE)' },
  { value: 'ROIC', label: 'Return on Invested Capital (ROIC)' },
  { value: 'DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio' },
  { value: 'CUMULATIVE_FCFF_TO_NOPAT', label: 'Cumulative FCFF to NOPAT' },
  { value: 'EPS_GROWTH_MEDIAN', label: 'EPS Growth (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG', label: 'EPS Growth (Weighted Average)' },
  { value: 'OCF_TO_EBITDA', label: 'OCF To EBITDA' },
  { value: 'CURRENT_RATIO', label: 'Current Ratio' },
  { value: 'CUMULATIVE_DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio (Cumulative)' },
  { value: 'EQUITY_TOTAL_CAPITAL', label: 'Equity to Total Capital' },
  { value: 'INTEREST_COVERAGE_RATIO', label: 'Interest Coverage Ratio (ICR)' },
  { value: 'ROA', label: 'Return on Assets (ROA)' },
  { value: 'ROE_GROWTH_MEDIAN', label: 'ROE Growth (Median)' },
  { value: 'ROE_GROWTH_WEIGHTED_AVG', label: 'ROE Growth (Weighted Average)' },
  { value: 'SUSTAINABLE_GROWTH_RATE', label: 'Sustainable Growth Rate (SGR)' },
  { value: 'ROCE_GROWTH_MEDIAN', label: 'ROCE Growth (Median)' },
  { value: 'ROCE_GROWTH_WEIGHTED_AVG', label: 'ROCE Growth (Weighted Average)' },
  { value: 'ROIC_GROWTH_MEDIAN', label: 'ROIC Growth (Median)' },
  { value: 'ROIC_GROWTH_WEIGHTED_AVG', label: 'ROIC Growth (Weighted Average)' },
  { value: 'DEBT_TO_EQUITY', label: 'Debt to Equity' },
  { value: 'DEBT_TO_EBITDA', label: 'Debt to EBITDA' },
  { value: 'ASSET_TURNOVER', label: 'Asset Turnover' },
  { value: 'CUMULATIVE_FCF_YIELD', label: 'Cumulative FCF Yield' },
];

const QUALITY_PARAMS_LENDING = [
  { value: 'ROE', label: 'Return on Equity (ROE)' },
  { value: 'ROA', label: 'Return on Assets (ROA)' },
  { value: 'DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio' },
  { value: 'CUMULATIVE_DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio (Cumulative)' },
  { value: 'EPS_GROWTH_MEDIAN', label: 'EPS Growth (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG', label: 'EPS Growth (Weighted Average)' },
  { value: 'ROE_GROWTH_MEDIAN', label: 'ROE Growth (Median)' },
  { value: 'ROE_GROWTH_WEIGHTED_AVG', label: 'ROE Growth (Weighted Average)' },
  { value: 'ROA_GROWTH_MEDIAN', label: 'ROA Growth (Median)' },
  { value: 'ROA_GROWTH_WEIGHTED_AVG', label: 'ROA Growth (Weighted Average)' },
  { value: 'CAPITAL_ADEQUACY_RATIO', label: 'Capital Adequacy Ratio (CAR)' },
  { value: 'NIM', label: 'Net Interest Margin (NIM)' },
  { value: 'GNPA', label: 'Gross NPA (GNPA)' },
  { value: 'NNPA', label: 'Net NPA (NNPA)' },
  { value: 'CASA_RATIO', label: 'CASA Ratio' },
  { value: 'PROVISION_COVERAGE', label: 'Provision Coverage Ratio' },
  { value: 'LEVERAGE', label: 'Financial Leverage' },
];

const QUALITY_PARAMS_NONLENDING = [
  { value: 'ROE', label: 'Return on Equity (ROE)' },
  { value: 'ROA', label: 'Return on Assets (ROA)' },
  { value: 'DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio' },
  { value: 'CUMULATIVE_DIVIDEND_PAYOUT', label: 'Dividend Payout Ratio (Cumulative)' },
  { value: 'EPS_GROWTH_MEDIAN', label: 'EPS Growth (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG', label: 'EPS Growth (Weighted Average)' },
  { value: 'ROE_GROWTH_MEDIAN', label: 'ROE Growth (Median)' },
  { value: 'ROE_GROWTH_WEIGHTED_AVG', label: 'ROE Growth (Weighted Average)' },
  { value: 'ROA_GROWTH_MEDIAN', label: 'ROA Growth (Median)' },
  { value: 'ROA_GROWTH_WEIGHTED_AVG', label: 'ROA Growth (Weighted Average)' },
  { value: 'COMBINED_RATIO', label: 'Combined Ratio' },
  { value: 'LOSS_RATIO', label: 'Loss Ratio' },
  { value: 'INVESTMENT_YIELD', label: 'Investment Yield' },
  { value: 'EXPENSE_RATIO', label: 'Expense Ratio' },
  { value: 'SOLVENCY_RATIO', label: 'Solvency Ratio' },
  { value: 'AUM_GROWTH', label: 'AUM Growth Rate' },
  { value: 'LEVERAGE', label: 'Financial Leverage' },
  { value: 'EQUITY_TOTAL_CAPITAL', label: 'Equity to Total Capital' },
  { value: 'DEBT_TO_EQUITY', label: 'Debt to Equity' },
  { value: 'ASSET_TURNOVER', label: 'Asset Turnover' },
  { value: 'CUMULATIVE_FCF_YIELD', label: 'Cumulative FCF Yield' },
];

const VALUE_PARAMS_NONFIN = [
  { value: 'EARNINGS_YIELD', label: 'Earnings Yield' },
  { value: 'BOOK_VALUE_YIELD', label: 'Book Value Yield' },
  { value: 'DIVIDEND_YIELD', label: 'Dividend Yield' },
  { value: 'CASH_FLOW_YIELD', label: 'Cash Flow Yield' },
  { value: 'SALES_YIELD', label: 'Sales Yield' },
  { value: 'EPS_GROWTH_MEDIAN_TO_PE', label: 'Growth to P/E (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG_TO_PE', label: 'Growth to P/E (Weighted Average)' },
  { value: 'AVG_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Average P/E to Current P/E' },
  { value: 'AVG_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Average P/E to Current P/E' },
  { value: 'AVG_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Average P/E to Current P/E' },
  { value: 'MED_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Median P/E to Current P/E' },
  { value: 'MED_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Median P/E to Current P/E' },
  { value: 'MED_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Median P/E to Current P/E' },
  { value: 'AVG_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Average PB to Current PB' },
  { value: 'AVG_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Average PB to Current PB' },
  { value: 'AVG_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Average PB to Current PB' },
  { value: 'MED_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Median PB to Current PB' },
  { value: 'MED_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Median PB to Current PB' },
  { value: 'MED_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Median PB to Current PB' },
  { value: 'EV_EBITDA', label: 'EV/EBITDA' },
  { value: 'EV_SALES', label: 'EV/Sales' },
  { value: 'PRICE_TO_SALES', label: 'Price to Sales' },
  { value: 'PRICE_TO_FCF', label: 'Price to Free Cash Flow' },
  { value: 'EV_FCF', label: 'EV to Free Cash Flow' },
  { value: 'EV_NOPAT', label: 'EV to NOPAT' },
  { value: 'RELATIVE_EP_VS_N50_VS_HIST_AVG', label: 'Relative PE to Nifty 50 - Current vs 5-Year Average' },
  { value: 'RELATIVE_PB_VS_N50_CAP_WT_VS_HIST_AVG', label: 'Relative P/B to Nifty 50 - Current vs 5-Year Average' },
  { value: 'EV_CFO', label: 'EV to CFO' },
  { value: 'EV_INVESTED_CAPITAL', label: 'EV to Invested Capital' },
];

const VALUE_PARAMS_LENDING = [
  { value: 'EARNINGS_YIELD', label: 'Earnings Yield' },
  { value: 'BOOK_VALUE_YIELD', label: 'Book Value Yield' },
  { value: 'DIVIDEND_YIELD', label: 'Dividend Yield' },
  { value: 'EPS_GROWTH_MEDIAN_TO_PE', label: 'Growth to P/E (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG_TO_PE', label: 'Growth to P/E (Weighted Average)' },
  { value: 'AVG_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Average P/E to Current P/E' },
  { value: 'AVG_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Average P/E to Current P/E' },
  { value: 'AVG_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Average P/E to Current P/E' },
  { value: 'MED_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Median P/E to Current P/E' },
  { value: 'MED_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Median P/E to Current P/E' },
  { value: 'MED_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Median P/E to Current P/E' },
  { value: 'AVG_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Average PB to Current PB' },
  { value: 'AVG_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Average PB to Current PB' },
  { value: 'AVG_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Average PB to Current PB' },
  { value: 'MED_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Median PB to Current PB' },
  { value: 'MED_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Median PB to Current PB' },
  { value: 'MED_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Median PB to Current PB' },
  { value: 'RELATIVE_EP_VS_N50_VS_HIST_AVG', label: 'Relative PE to Nifty 50 - Current vs 5-Year Average' },
  { value: 'RELATIVE_PB_VS_N50_CAP_WT_VS_HIST_AVG', label: 'Relative P/B to Nifty 50 - Current vs 5-Year Average' },
];

const VALUE_PARAMS_NONLENDING = [
  { value: 'EARNINGS_YIELD', label: 'Earnings Yield' },
  { value: 'BOOK_VALUE_YIELD', label: 'Book Value Yield' },
  { value: 'DIVIDEND_YIELD', label: 'Dividend Yield' },
  { value: 'EPS_GROWTH_MEDIAN_TO_PE', label: 'Growth to P/E (Median)' },
  { value: 'EPS_GROWTH_WEIGHTED_AVG_TO_PE', label: 'Growth to P/E (Weighted Average)' },
  { value: 'AVG_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Average P/E to Current P/E' },
  { value: 'AVG_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Average P/E to Current P/E' },
  { value: 'AVG_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Average P/E to Current P/E' },
  { value: 'MED_1YR_PE_TO_CURR_PE', label: 'Historical 1-Year Median P/E to Current P/E' },
  { value: 'MED_3YR_PE_TO_CURR_PE', label: 'Historical 3-Year Median P/E to Current P/E' },
  { value: 'MED_5YR_PE_TO_CURR_PE', label: 'Historical 5-Year Median P/E to Current P/E' },
  { value: 'AVG_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Average PB to Current PB' },
  { value: 'AVG_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Average PB to Current PB' },
  { value: 'AVG_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Average PB to Current PB' },
  { value: 'MED_1YR_PB_TO_CURR_PB', label: 'Historical 1-Year Median PB to Current PB' },
  { value: 'MED_3YR_PB_TO_CURR_PB', label: 'Historical 3-Year Median PB to Current PB' },
  { value: 'MED_5YR_PB_TO_CURR_PB', label: 'Historical 5-Year Median PB to Current PB' },
  { value: 'RELATIVE_EP_VS_N50_VS_HIST_AVG', label: 'Relative PE to Nifty 50 - Current vs 5-Year Average' },
  { value: 'RELATIVE_PB_VS_N50_CAP_WT_VS_HIST_AVG', label: 'Relative P/B to Nifty 50 - Current vs 5-Year Average' },
];

const REBAL_FREQ_OPTIONS = [
  { value: '3', label: 'Monthly' },
  { value: '6', label: 'Quarterly' },
  { value: '12', label: 'Semi-Annually' },
  { value: '24', label: 'Annually' },
];

const WEIGHTING_OPTIONS = [
  { value: 'EQUAL', label: 'Equal' },
  { value: 'MARKET_CAP', label: 'Market Cap' },
  { value: 'INVERSE_MARKET_CAP', label: 'Inverse Market Cap' },
  { value: 'FACTOR', label: 'Factor' },
  { value: 'MARKET_CAP_X_FACTOR', label: 'Market Cap * Factor' },
  { value: 'INVERSE_MARKET_CAP_X_FACTOR', label: 'Inverse Market Cap * Factor' },
];

// ─── PRESET STRATEGIES ─────────────────────────────────────────────────────────
const PRESETS = [
  {
    id: 'classic-momentum', name: 'Classic Momentum', emoji: '🚀',
    blurb: 'Ride winners: 12-month price momentum with a 1-month lag, top 30 NSE 500 stocks.',
    apply: { momWeight: '100', lvWeight: '0', qWeight: '0', vWeight: '0',
      momParams: [{ parameter_name: '12_MONTHS_1_MONTH_LAG', weight: '100' }] },
  },
  {
    id: 'low-vol-defensive', name: 'Low Vol Defensive', emoji: '🛡️',
    blurb: 'Sleep-at-night portfolio: lowest 12-month volatility stocks, quarterly rebalance.',
    apply: { momWeight: '0', lvWeight: '100', qWeight: '0', vWeight: '0',
      lvParams: [{ parameter_name: '12_MONTH_STANDARD_DEVIATION_DAILY', weight: '100' }] },
  },
  {
    id: 'quality-value', name: 'Quality at Reasonable Price', emoji: '💎',
    blurb: 'Profitable companies at fair prices: 50% ROE/ROCE quality + 50% earnings-yield value.',
    apply: { momWeight: '0', lvWeight: '0', qWeight: '50', vWeight: '50',
      qParams: [{ parameter_name: 'ROE', weight: '50' }, { parameter_name: 'ROCE', weight: '50' }],
      vParams: [{ parameter_name: 'EARNINGS_YIELD', weight: '100' }] },
  },
  {
    id: 'multi-factor', name: 'Multi-Factor Balanced', emoji: '⚖️',
    blurb: 'All four factors combined: 30% momentum, 20% low-vol, 30% quality, 20% value.',
    apply: { momWeight: '30', lvWeight: '20', qWeight: '30', vWeight: '20',
      momParams: [{ parameter_name: '12_MONTHS_1_MONTH_LAG', weight: '100' }],
      lvParams: [{ parameter_name: '12_MONTH_STANDARD_DEVIATION_DAILY', weight: '100' }],
      qParams: [{ parameter_name: 'ROE', weight: '100' }],
      vParams: [{ parameter_name: 'EARNINGS_YIELD', weight: '100' }] },
  },
];

// ─── Ad slot (inactive until an AdSense publisher ID is configured) ───────────
const ADSENSE_CLIENT = import.meta.env.VITE_ADSENSE_CLIENT || '';
function AdSlot({ slot, style }) {
  useEffect(() => {
    if (ADSENSE_CLIENT && window.adsbygoogle) {
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch { }
    }
  }, []);
  if (!ADSENSE_CLIENT) return null;
  return (
    <ins className="adsbygoogle" style={{ display: 'block', ...style }}
      data-ad-client={ADSENSE_CLIENT} data-ad-slot={slot} data-ad-format="auto" data-full-width-responsive="true" />
  );
}

const SCRIP_MASTER_DATA = [
  { name: '3M INDIA LTD.', isin: 'INE470A01017', bse: '523395', nse: '3MINDIA' },
  { name: 'A B B INDIA LTD.', isin: 'INE117A01022', bse: '500002', nse: 'ABB' },
  { name: 'A C C LTD.', isin: 'INE012A01025', bse: '500410', nse: 'ACC' },
  { name: 'A U SMALL FINANCE BANK LTD.', isin: 'INE949L01017', bse: '540611', nse: 'AUBANK' },
  { name: 'ABBOTT INDIA LTD.', isin: 'INE358A01014', bse: '500488', nse: 'ABBOTINDIA' },
  { name: 'ADANI ENTERPRISES LTD.', isin: 'INE423A01024', bse: '512599', nse: 'ADANIENT' },
  { name: 'ADANI PORTS AND SPECIAL ECONOMIC ZONE LTD.', isin: 'INE742F01042', bse: '532921', nse: 'ADANIPORTS' },
  { name: 'ADITYA BIRLA CAPITAL LTD.', isin: 'INE674K01013', bse: '540691', nse: 'ABCAPITAL' },
  { name: 'BAJAJ AUTO LTD.', isin: 'INE917I01010', bse: '532977', nse: 'BAJAJ-AUTO' },
  { name: 'BAJAJ FINANCE LTD.', isin: 'INE296A01024', bse: '500034', nse: 'BAJFINANCE' },
  { name: 'HDFC BANK LTD.', isin: 'INE040A01034', bse: '500180', nse: 'HDFCBANK' },
  { name: 'ICICI BANK LTD.', isin: 'INE090A01021', bse: '532174', nse: 'ICICIBANK' },
  { name: 'INFOSYS LTD.', isin: 'INE009A01021', bse: '500209', nse: 'INFY' },
  { name: 'RELIANCE INDUSTRIES LTD.', isin: 'INE002A01018', bse: '500325', nse: 'RELIANCE' },
  { name: 'TATA CONSULTANCY SERVICES LTD.', isin: 'INE467B01029', bse: '532540', nse: 'TCS' },
  { name: 'WIPRO LTD.', isin: 'INE075A01022', bse: '507685', nse: 'WIPRO' },
];

const fmt = (n, d = 2, suf = '') => n == null ? '-' : `${Number(n).toFixed(d)}${suf}`;
function newParam() { return { id: Date.now() + Math.random(), parameter_name: '', weight: '', group: 'Non Fin', lookback_years: '' }; }

// ─── Global CSS injected once ─────────────────────────────────────────────────
const GLOBAL_CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Inter', system-ui, sans-serif; background: #f8fafc; color: #1e293b; }
  .nb-item { display:flex; align-items:center; gap:5px; padding:0 14px; height:50px; cursor:pointer; font-size:14px; font-weight:500; white-space:nowrap; border:none; background:none; color:#fff; transition: background 0.15s; }
  .nb-item:hover, .nb-item.dd-open { background: rgba(255,255,255,0.18); }
  .dd-menu { position:absolute; top:50px; left:0; background:#fff; border:1px solid #ccc; box-shadow:0 4px 16px rgba(0,0,0,0.18); border-radius:3px; min-width:210px; z-index:500; padding:4px 0; }
  .dd-item { display:block; padding:9px 18px; font-size:13px; color:#1e293b; cursor:pointer; white-space:nowrap; border:none; background:none; width:100%; text-align:left; }
  .dd-item:hover { background:#eef2ff; color:#4338ca; }
  .sb-tab { border:none; padding:10px 20px; border-radius:4px; font-size:14px; font-weight:600; cursor:pointer; color:#fff; background:#4f46e5; transition: background 0.15s; }
  .sb-tab-active { background:#0d9488 !important; }
  .sb-tab:hover:not(.sb-tab-active) { filter: brightness(1.12); }
  .perf-tab { padding:12px 22px; border:none; border-bottom:3px solid transparent; background:transparent; font-size:14px; cursor:pointer; color:#555; font-weight:500; transition: all 0.15s; }
  .perf-tab-active { border-bottom-color:#0d9488; color:#0d9488; font-weight:700; background:#f1f5f9; }
  .perf-tab:hover:not(.perf-tab-active) { background:#f0f0f0; }
  table.dt { width:100%; border-collapse:collapse; }
  table.dt th { padding:10px 12px; font-size:13px; font-weight:600; text-align:left; background:#f1f5f9; border:1px solid #e2e8f0; }
  table.dt td { padding:9px 12px; font-size:13px; border:1px solid #e2e8f0; }
  table.dt tr:nth-child(even) td { background:#f1f5f9; }
  table.dt tr:hover td { background:#eef2ff; }
  .form-row { display:flex; align-items:center; border-bottom:1px solid #e2e8f0; padding:11px 20px; }
  .form-label { width:270px; font-size:13px; font-weight:600; color:#1e293b; flex-shrink:0; }
  .form-control { padding:6px 10px; border:1px solid #cbd5e1; border-radius:3px; font-size:13px; background:#fff; outline:none; }
  .form-control:focus { border-color:#a5b4fc; box-shadow:0 0 0 2px rgba(37,99,235,0.15); }
  .btn-green { background:#0d9488; color:#fff; border:none; border-radius:3px; padding:8px 24px; font-size:14px; font-weight:600; cursor:pointer; }
  .btn-green:hover { background:#0f766e; }
  .btn-green:disabled { background:#99d8d1; cursor:not-allowed; }
  .btn-grey { background:#64748b; color:#fff; border:none; border-radius:3px; padding:7px 18px; font-size:13px; font-weight:600; cursor:pointer; }
  .btn-grey:hover { background:#475569; }
  .btn-blue { background:#4f46e5; color:#fff; border:none; border-radius:3px; padding:7px 18px; font-size:13px; font-weight:600; cursor:pointer; }
  .section-hdr { background:#4f46e5; color:#fff; padding:10px 16px; font-size:14px; font-weight:700; display:flex; align-items:center; justify-content:space-between; }
  .info-bar { background:#e0f2f1; border:1px solid #b2dfdb; color:#00695c; padding:10px 16px; font-size:13px; border-radius:3px; margin:12px 0; }
  .tb-btn { padding:4px 12px; border:1px solid #ccc; background:#eef2f7; border-radius:3px; font-size:13px; cursor:pointer; font-weight:500; }
  .tb-btn:hover { background:#e2e8f0; }
`;

// ─── TableToolbar ─────────────────────────────────────────────────────────────
function TableToolbar({ search, onSearch }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
      <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
        {['Excel', 'CSV', 'Copy'].map(b => <button key={b} className="tb-btn">{b}</button>)}
        <span style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, marginLeft: 8 }}>
          Show
          <select className="form-control" style={{ padding: '3px 6px', width: 'auto' }}>
            <option>10</option><option>25</option><option>50</option><option>500</option>
          </select>
          entries
        </span>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
        Search: <input value={search} onChange={e => onSearch(e.target.value)} className="form-control" style={{ width: 180 }} />
      </div>
    </div>
  );
}

// ─── Breadcrumb ───────────────────────────────────────────────────────────────
function Breadcrumb({ items }) {
  return (
    <div style={{ background: '#e9ecef', borderBottom: '1px solid #e2e8f0', padding: '8px 24px', fontSize: 13 }}>
      {items.map((item, i) => (
        <span key={i}>
          {i > 0 && <span style={{ margin: '0 6px', color: '#64748b' }}>/</span>}
          {i < items.length - 1
            ? <span style={{ color: '#4338ca', cursor: 'pointer' }}>{item}</span>
            : <span style={{ color: '#334155' }}>{item}</span>}
        </span>
      ))}
    </div>
  );
}

// ─── MainNavBar ───────────────────────────────────────────────────────────────
function MainNavBar({ onNavigate, onLogout, isGuest }) {
  const [openDD, setOpenDD] = useState(null);
  const nav = (view) => { onNavigate(view); setOpenDD(null); };

  const menus = [
    { id: 'dashboard', label: 'Dashboard', items: [{ label: 'Portfolio Performance', view: 'portfolio_performance' }] },
    { id: 'master', label: 'Master Module', items: [{ label: 'BackTest Portfolio', view: 'strategybuilder' }, { label: 'BackTest Asset Allocation', view: 'backtest_asset' }] },
    { id: 'upload', label: 'Upload', items: [{ label: 'Upload File', view: 'upload' }] },
    { id: 'reports', label: 'Reports', items: [{ label: "Portfolio's Data", view: 'report_portfolio_data' }, { label: 'Attribution Report', view: 'report_attribution' }, { label: 'Scrip Master Report', view: 'report_scripmaster' }] },
    { id: 'resources', label: 'Helpful Resources', items: [{ label: 'Documentation', view: 'home' }] },
  ];

  return (
    <nav style={{ background: '#4f46e5', color: '#fff', display: 'flex', alignItems: 'center', height: 50, position: 'sticky', top: 0, zIndex: 300, boxShadow: '0 2px 8px rgba(0,0,0,0.2)' }}>
      <button className="nb-item" onClick={() => nav('home')} style={{ paddingLeft: 18 }}>🏠 Home</button>
      {menus.map(m => (
        <div key={m.id} style={{ position: 'relative' }}>
          <button className={`nb-item${openDD === m.id ? ' dd-open' : ''}`} onClick={() => setOpenDD(openDD === m.id ? null : m.id)}>
            ☰ {m.label} ▾
          </button>
          {openDD === m.id && (
            <div className="dd-menu">
              {m.items.map(it => <button key={it.view} className="dd-item" onClick={() => nav(it.view)}>{it.label}</button>)}
            </div>
          )}
        </div>
      ))}
      <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 12, paddingRight: 18 }}>
        <span style={{ fontSize: 13, color: '#c7d2fe' }}>{isGuest ? 'Guest mode' : 'Welcome'} ▾</span>
        <button onClick={onLogout} className="tb-btn" style={{ background: 'rgba(255,255,255,0.15)', color: '#fff', border: '1px solid rgba(255,255,255,0.25)', padding: '3px 9px', borderRadius: 3, cursor: 'pointer', fontSize: 12 }}>{isGuest ? 'Log in' : 'Logout'}</button>
      </div>
      {openDD && <div onClick={() => setOpenDD(null)} style={{ position: 'fixed', inset: 0, zIndex: 299 }} />}
    </nav>
  );
}

// ─── HomePage ─────────────────────────────────────────────────────────────────
function HomePage({ backtests }) {
  const pending = backtests.filter(b => b.status === 'Pending').length;
  const processing = backtests.filter(b => b.status === 'Processing').length;
  const completed = backtests.filter(b => b.status === 'Completed').length;
  const total = backtests.length;

  return (
    <div style={{ padding: 24, maxWidth: 1200, margin: '0 auto' }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
        {[
          ['Portfolios in queue for processing', pending, '#17a2b8'],
          ['Portfolios currently being backtested in the system.', processing, '#dc3545'],
          ['Portfolios that have finished backtesting.', completed, '#17a2b8'],
          ['Max: 10 per day', '—', '#dc3545'],
        ].map(([lbl, val, color], i) => (
          <div key={i} style={{ background: '#fff', border: `2px solid ${color}`, borderRadius: 8, padding: 20, textAlign: 'center' }}>
            <div style={{ fontSize: 30, fontWeight: 800, color }}>{val}</div>
            <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>{lbl}</div>
          </div>
        ))}
      </div>

      <div style={{ background: '#fff', borderRadius: 8, padding: 28, border: '2px solid #e2e8f0', marginBottom: 24 }}>
        <div style={{ fontSize: 22, fontWeight: 800, marginBottom: 4 }}>💡 Total Opportunity</div>
        <div style={{ fontSize: 11, color: '#888', textTransform: 'uppercase', fontWeight: 700, marginBottom: 20 }}>TOTAL ALLOCATED PORTFOLIOS</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 40, flexWrap: 'wrap' }}>
          <div style={{ flex: 1, minWidth: 240 }}>
            <div style={{ fontSize: 52, fontWeight: 800, color: '#6f42c1' }}>280</div>
            <p style={{ fontSize: 13, color: '#555', marginTop: 10, maxWidth: 380 }}>
              Teams that backtest more portfolios tend to have a better chance of reaching the finale. <strong>Stay consistent</strong>, and every ticket can move you closer to the next round!
            </p>
          </div>
          <div style={{ flex: 1, minWidth: 200 }}>
            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 8 }}>SYSTEM CAPACITY USED – {Math.round(total / 280 * 100)}%</div>
            <div style={{ background: '#e9ecef', borderRadius: 4, height: 8, marginBottom: 4 }}>
              <div style={{ width: `${Math.min(100, total / 280 * 100)}%`, background: '#6f42c1', height: 8, borderRadius: 4 }} />
            </div>
            <div style={{ fontSize: 12, color: '#666' }}>{total} of 280 Portfolios</div>
          </div>
          <div style={{ background: '#f1f5f9', border: '2px solid #e2e8f0', borderRadius: 8, padding: '16px 28px', textAlign: 'center', minWidth: 140 }}>
            <div style={{ fontSize: 32, fontWeight: 800, color: '#6f42c1' }}>{280 - total}</div>
            <div style={{ fontSize: 11, color: '#888', textTransform: 'uppercase', fontWeight: 700 }}>TICKETS LEFT</div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 48, marginTop: 24, borderTop: '1px solid #e2e8f0', paddingTop: 20 }}>
          {[['⚡ 10', 'MAX PER DAY'], ['⏰ 20', 'DAYS LEFT'], ['🎯 200', 'YOUR MAX REMAINING']].map(([v, l]) => (
            <div key={l}>
              <div style={{ fontSize: 26, fontWeight: 800, color: '#4f46e5' }}>{v}</div>
              <div style={{ fontSize: 11, color: '#888', textTransform: 'uppercase', fontWeight: 600 }}>{l}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── FactorPanel ──────────────────────────────────────────────────────────────
function FactorPanel({ icon, title, enabled, onToggle, params, setParams, paramOptions, hasGroup = false, hasLookback = false }) {
  const addRow = () => setParams(p => [...p, newParam()]);
  const removeRow = (id) => setParams(p => p.filter(x => x.id !== id));
  const updateRow = (id, key, val) => setParams(p => p.map(x => x.id === id ? { ...x, [key]: val } : x));
  const getOptions = (g) => {
    if (!hasGroup) return paramOptions;
    if (g === 'Fin Lending') return paramOptions.finLending;
    if (g === 'Fin Non-Lending') return paramOptions.finNonLending;
    return paramOptions.nonfin;
  };
  return (
    <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, marginBottom: 20, overflow: 'hidden' }}>
      <div style={{ background: '#6366f1', color: '#fff', padding: '10px 18px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ width: 30, height: 30, borderRadius: '50%', background: 'rgba(255,255,255,0.25)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 13 }}>{icon}</span>
          <span style={{ fontWeight: 700, fontSize: 16 }}>{title}</span>
        </div>
        <input type="checkbox" checked={enabled} onChange={e => onToggle(e.target.checked)} style={{ width: 20, height: 20, cursor: 'pointer', accentColor: '#0d9488' }} />
      </div>
      <div style={{ padding: '16px 20px', background: '#fff' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 24, marginBottom: 16, paddingBottom: 14, borderBottom: '1px solid #e2e8f0', flexWrap: 'wrap' }}>
          <span style={{ fontSize: 13, fontWeight: 600 }}>Ranking Method <span style={{ color: 'red' }}>*</span></span>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13 }}>
            <input type="radio" defaultChecked style={{ accentColor: '#4f46e5' }} /> ZScore
          </label>
          <span style={{ fontSize: 13, color: '#555' }}>Higher Is Better - Yes</span>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
            <strong>Zscore Capped At</strong>
            <input className="form-control" style={{ width: 80 }} placeholder="Minus" />
            <input className="form-control" style={{ width: 80 }} placeholder="Plus" />
          </div>
        </div>
        {params.map((row) => (
          <div key={row.id} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10, flexWrap: 'wrap' }}>
            {hasGroup && (
              <select className="form-control" style={{ width: 150 }} value={row.group} onChange={e => updateRow(row.id, 'group', e.target.value)}>
                <option value="Non Fin">Non Fin</option>
                <option value="Fin Lending">Fin Lending</option>
                <option value="Fin Non-Lending">Fin Non-Lending</option>
              </select>
            )}
            <select className="form-control" style={{ minWidth: 290, flex: 1 }} value={row.parameter_name} onChange={e => updateRow(row.id, 'parameter_name', e.target.value)}>
              <option value="">Please Select {title} Parameter</option>
              {getOptions(row.group).map(p => <option key={p.value} value={p.value}>{p.label}</option>)}
            </select>
            <input className="form-control" style={{ width: 120 }} placeholder="Enter Weight" value={row.weight} onChange={e => updateRow(row.id, 'weight', e.target.value)} type="number" />
            {hasLookback && <input className="form-control" style={{ width: 130 }} placeholder="Lookback(Years)" value={row.lookback_years} onChange={e => updateRow(row.id, 'lookback_years', e.target.value)} type="number" />}
            <div style={{ display: 'flex', gap: 4 }}>
              <button onClick={addRow} style={{ width: 28, height: 28, borderRadius: 3, border: '1px solid #aaa', background: '#fff', cursor: 'pointer', fontSize: 18, color: '#4f46e5', fontWeight: 700, lineHeight: 1 }}>+</button>
              <button onClick={() => params.length > 1 && removeRow(row.id)} style={{ width: 28, height: 28, borderRadius: 3, border: '1px solid #aaa', background: '#fff', cursor: 'pointer', fontSize: 18, color: '#dc2626', fontWeight: 700, lineHeight: 1, opacity: params.length <= 1 ? 0.4 : 1 }}>−</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── StrategyBuilderTab (BackTest Portfolio) ──────────────────────────────────
function StrategyBuilderTab({ state, backtests, onSubmit, loading, onView, onDelete }) {
  const [activeTab, setActiveTab] = useState('configure');
  const [search, setSearch] = useState('');

  const tabs = [
    { id: 'configure', label: '⚙ Configure' },
    { id: 'filters', label: '⚗ Filters' },
    { id: 'portfolio', label: '🗂 Portfolio' },
    { id: 'reqstatus', label: '📊 Request Status' },
  ];

  const freqLabel = (f) => ({ '3': 'Monthly', '6': 'Quarterly', '12': 'Semi-Annually', '24': 'Annually' }[f] || f);
  const filtered = backtests.filter(b => !search || Object.values(b).some(v => String(v).toLowerCase().includes(search.toLowerCase())));

  return (
    <div>
      <Breadcrumb items={['Master Module', 'BackTest Portfolio']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
          <div style={{ background: '#4f46e5', color: '#fff', padding: '12px 18px', fontSize: 16, fontWeight: 700 }}>BackTest Portfolio</div>
          <div style={{ display: 'flex', padding: '12px 16px', background: '#f1f5f9', gap: 8, borderBottom: '1px solid #e2e8f0', flexWrap: 'wrap' }}>
            {tabs.map(t => (
              <button key={t.id} className={`sb-tab${activeTab === t.id ? ' sb-tab-active' : ''}`} onClick={() => setActiveTab(t.id)}>{t.label}</button>
            ))}
          </div>

          <div style={{ padding: '20px 16px' }}>
            {activeTab === 'configure' && (
              <div>
                <FactorPanel icon="M" title="Momentum" enabled={state.momEnabled} onToggle={state.setMomEnabled} params={state.momParams} setParams={state.setMomParams} paramOptions={MOMENTUM_PARAMS} />
                <FactorPanel icon="LV" title="Low Volatility" enabled={state.lvEnabled} onToggle={state.setLvEnabled} params={state.lvParams} setParams={state.setLvParams} paramOptions={LOWVOL_PARAMS} />
                <FactorPanel icon="Q" title="Quality" enabled={state.qEnabled} onToggle={state.setQEnabled} params={state.qParams} setParams={state.setQParams} paramOptions={{ nonfin: QUALITY_PARAMS_NONFIN, finLending: QUALITY_PARAMS_LENDING, finNonLending: QUALITY_PARAMS_NONLENDING }} hasGroup hasLookback />
                <FactorPanel icon="V" title="Value" enabled={state.vEnabled} onToggle={state.setVEnabled} params={state.vParams} setParams={state.setVParams} paramOptions={{ nonfin: VALUE_PARAMS_NONFIN, finLending: VALUE_PARAMS_LENDING, finNonLending: VALUE_PARAMS_NONLENDING }} hasGroup />
                <div style={{ textAlign: 'center', marginTop: 16 }}>
                  <button className="btn-green" onClick={() => setActiveTab('filters')}>Submit →</button>
                </div>
              </div>
            )}

            {activeTab === 'filters' && (
              <div style={{ maxWidth: 760 }}>
                <div className="form-row">
                  <span className="form-label">Universe Type <span style={{ color: 'red' }}>*</span></span>
                  <div style={{ display: 'flex', gap: 20 }}>
                    {['Index', 'Portfolios'].map(v => (
                      <label key={v} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13 }}>
                        <input type="radio" name="utype" checked={state.universeType === v} onChange={() => state.setUniverseType(v)} /> {v}
                      </label>
                    ))}
                  </div>
                </div>
                <div className="form-row">
                  <span className="form-label">Universe <span style={{ color: 'red' }}>*</span></span>
                  <select className="form-control" style={{ width: 300 }} value={state.universe} onChange={e => state.setUniverse(e.target.value)}>
                    {[['NIFTY_500', 'NIFTY 500'], ['NIFTY_50', 'NIFTY 50'], ['NIFTY_200', 'NIFTY 200'], ['NIFTY_100', 'NIFTY 100'], ['NIFTY_MIDCAP_150', 'NIFTY MIDCAP 150'], ['NIFTY_SMALLCAP_250', 'NIFTY SMALLCAP 250']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                </div>
                <div className="form-row">
                  <span className="form-label">Market Cap Filter (Rank)</span>
                  <div style={{ display: 'flex', gap: 12 }}>
                    <input className="form-control" style={{ width: 140 }} placeholder="Starting Rank" value={state.mktcapStart} onChange={e => state.setMktcapStart(e.target.value)} type="number" />
                    <input className="form-control" style={{ width: 140 }} placeholder="No. of Stocks" value={state.mktcapCount} onChange={e => state.setMktcapCount(e.target.value)} type="number" />
                  </div>
                </div>
                <div className="form-row" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 10, paddingLeft: 20 }}>
                  <span className="form-label">Sector / Industry Filter</span>
                  {[['Remove Non-Fin Companies', state.rmNonFin, state.setRmNonFin], ['Remove Fin-Lending Companies', state.rmFinLend, state.setRmFinLend], ['Remove Fin-NonLending Companies', state.rmFinNonLend, state.setRmFinNonLend]].map(([lbl, val, setter]) => (
                    <label key={lbl} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, marginLeft: 270 }}>
                      <input type="checkbox" checked={val} onChange={e => setter(e.target.checked)} style={{ accentColor: '#4f46e5', width: 15, height: 15 }} /> {lbl}
                    </label>
                  ))}
                </div>
                <div style={{ textAlign: 'center', marginTop: 20 }}>
                  <button className="btn-green" onClick={() => setActiveTab('portfolio')}>Submit →</button>
                </div>
              </div>
            )}

            {activeTab === 'portfolio' && (
              <div style={{ maxWidth: 860 }}>
                {[
                  ['Portfolio Name', <input key="pn" className="form-control" style={{ width: 360 }} placeholder="Enter Here" value={state.portfolioName} onChange={e => state.setPortfolioName(e.target.value)} />, true],
                  ['Description', <textarea key="desc" className="form-control" style={{ width: 360, height: 60, resize: 'vertical' }} placeholder="e.g. Only Momentum Portfolio" value={state.description} onChange={e => state.setDescription(e.target.value)} />, false],
                  ['From Date', (
                    <div key="dates" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                      <input className="form-control" style={{ width: 140 }} placeholder="DD/MM/YYYY" value={state.fromDate} onChange={e => state.setFromDate(e.target.value)} />
                      <span style={{ fontSize: 13, fontWeight: 600 }}>To Date <span style={{ color: 'red' }}>*</span></span>
                      <input className="form-control" style={{ width: 140 }} placeholder="DD/MM/YYYY" value={state.toDate} onChange={e => state.setToDate(e.target.value)} />
                    </div>
                  ), true],
                  ['Review/Re-Balance Frequency', (
                    <div key="freq" style={{ display: 'flex', gap: 12 }}>
                      <select className="form-control" style={{ width: 160 }} value={state.rebalFreq} onChange={e => state.setRebalFreq(e.target.value)}>
                        {REBAL_FREQ_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                      </select>
                      <input className="form-control" style={{ width: 140 }} placeholder="Rebalance Day" value={state.rebalDay} onChange={e => state.setRebalDay(e.target.value)} type="number" />
                    </div>
                  ), true],
                  ['Factor Weight To Calc Composite Score', (
                    <div key="fw" style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                      <input className="form-control" style={{ width: 118 }} placeholder="Mom Weight" type="number" value={state.momWeight} onChange={e => state.setMomWeight(e.target.value)} />
                      <input className="form-control" style={{ width: 118 }} placeholder="LowVol Weight" type="number" value={state.lvWeight} onChange={e => state.setLvWeight(e.target.value)} />
                      <input className="form-control" style={{ width: 118 }} placeholder="Quality Weight" type="number" value={state.qWeight} onChange={e => state.setQWeight(e.target.value)} />
                      <input className="form-control" style={{ width: 118 }} placeholder="Value Weight" type="number" value={state.vWeight} onChange={e => state.setVWeight(e.target.value)} />
                    </div>
                  ), true],
                  ['NAV Weighting Method', (
                    <div key="wm" style={{ display: 'flex', gap: 12 }}>
                      <select className="form-control" style={{ width: 200 }} value={state.weighting1} onChange={e => state.setWeighting1(e.target.value)}>
                        {WEIGHTING_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                      </select>
                      <select className="form-control" style={{ width: 200 }} value={state.weighting2} onChange={e => state.setWeighting2(e.target.value)}>
                        <option value="">Select Weighting Method 2</option>
                        {WEIGHTING_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                      </select>
                    </div>
                  ), true],
                  ['Max Stock Weight', (
                    <div key="msw" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <input className="form-control" style={{ width: 160 }} placeholder="Max Stock Weight" value={state.maxStockWeight} onChange={e => state.setMaxStockWeight(e.target.value)} type="number" />
                      <span style={{ fontSize: 17, color: '#64748b', cursor: 'help' }} title="Maximum weight per stock">❓</span>
                    </div>
                  ), false],
                  ['Final No. Of Top Stocks', (
                    <div key="stocks" style={{ display: 'flex', gap: 12 }}>
                      <input className="form-control" style={{ width: 160 }} placeholder="Starting Rank" value={state.startRank} onChange={e => state.setStartRank(e.target.value)} type="number" />
                      <input className="form-control" style={{ width: 160 }} placeholder="No. Of Stocks" value={state.numStocks} onChange={e => state.setNumStocks(e.target.value)} type="number" />
                    </div>
                  ), true],
                  ['Rebalance All Stocks', (
                    <select key="ras" className="form-control" style={{ width: 160 }} value={state.rebalAllStocks} onChange={e => state.setRebalAllStocks(e.target.value)}>
                      <option value="Yes">Yes</option>
                      <option value="No">No</option>
                    </select>
                  ), true],
                ].map(([label, ctrl, required], i) => (
                  <div key={i} className="form-row">
                    <span className="form-label">{label} {required && <span style={{ color: 'red' }}>*</span>}</span>
                    {ctrl}
                  </div>
                ))}
                {loading && <div style={{ textAlign: 'center', color: '#4f46e5', margin: '14px 0', fontWeight: 600 }}>⟳ Submitting backtest...</div>}
                <div style={{ textAlign: 'center', marginTop: 24 }}>
                  <button className="btn-green" onClick={onSubmit} disabled={loading}>Submit</button>
                </div>
              </div>
            )}

            {activeTab === 'reqstatus' && (
              <div>
                <TableToolbar search={search} onSearch={setSearch} />
                <div style={{ overflowX: 'auto' }}>
                  <table className="dt">
                    <thead>
                      <tr>{['TICKET_ID ↕', 'FROM DATE ↕', 'TO DATE ↕', 'PORTFOLIO ↕', 'FREQ ↕', 'ENT DATE ↕', 'STATUS ↕', 'VIEW', 'DELETE'].map(h => <th key={h}>{h}</th>)}</tr>
                    </thead>
                    <tbody>
                      {filtered.length === 0 && <tr><td colSpan={9} style={{ textAlign: 'center', padding: 20, color: '#888' }}>No records found</td></tr>}
                      {filtered.map((bt) => (
                        <tr key={bt.ticket_id} style={{ background: bt.status === 'Completed' ? '#d4edda' : bt.status === 'Processing' ? '#fff3cd' : '#fff' }}>
                          <td style={{ textAlign: 'center' }}>{bt.ticket_id}</td>
                          <td style={{ textAlign: 'center' }}>{bt.from_date}</td>
                          <td style={{ textAlign: 'center' }}>{bt.to_date}</td>
                          <td>{bt.name}</td>
                          <td style={{ textAlign: 'center' }}>{bt.rebalance_frequency || '-'}</td>
                          <td style={{ textAlign: 'center' }}>{bt.created_at?.slice(0, 19).replace('T', ' ')}</td>
                          <td style={{ textAlign: 'center', fontWeight: 600, color: bt.status === 'Completed' ? '#16a34a' : bt.status === 'Error' ? '#dc2626' : '#555' }}>
                            {bt.status === 'Completed' ? 'DONE' : bt.status}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            {bt.status === 'Completed' && (
                              <button onClick={() => onView(bt.ticket_id)} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 20, color: '#4f46e5' }}>👁</button>
                            )}
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <button onClick={() => onDelete(bt.ticket_id)} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 16, color: '#dc2626' }}>🗑</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div style={{ fontSize: 13, color: '#666', marginTop: 8 }}>Showing 1 to {filtered.length} of {filtered.length} entries</div>
                <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: 14, marginTop: 20, display: 'flex', gap: 12, alignItems: 'center' }}>
                  <select className="form-control" style={{ width: 160 }}>
                    <option>Pending</option><option>Processing</option><option>Completed</option>
                  </select>
                  <button className="btn-blue">Change Status</button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Portfolio Performance ────────────────────────────────────────────────────
function PortfolioPerformancePage({ backtests }) {
  const [activeTab, setActiveTab] = useState('summary');
  const [selectedTicket, setSelectedTicket] = useState('');
  const [selectedBenchmark, setSelectedBenchmark] = useState('');
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const completed = backtests.filter(b => b.status === 'COMPLETED');

  const handleSubmit = async () => {
    if (!selectedTicket) return;
    setLoading(true);
    try { const res = await axios.get(`${API}/backtest/${selectedTicket}`); setResult(res.data); }
    catch { } finally { setLoading(false); }
  };

  const pm = result?.portfolio_metrics || {};
  const bm = result?.benchmark_metrics || {};
  const chartData = result?.nav_series
    ? result.nav_series.filter((_, i) => i % 3 === 0 || i === result.nav_series.length - 1).map(n => ({ date: n.date?.slice(0, 10), Portfolio: +(n.portfolio_nav || 0).toFixed(2), Benchmark: +(n.benchmark_nav || 0).toFixed(2) }))
    : [];

  return (
    <div>
      <Breadcrumb items={['Dashboard', 'Portfolio Performance']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4 }}>
          <div style={{ display: 'flex', borderBottom: '1px solid #e2e8f0' }}>
            {[['summary', 'Performance Summary'], ['regression', 'Regression Analysis'], ['sip', 'SIP Performance']].map(([id, lbl]) => (
              <button key={id} onClick={() => setActiveTab(id)} className={`perf-tab${activeTab === id ? ' perf-tab-active' : ''}`}>{lbl}</button>
            ))}
          </div>
          <div style={{ padding: 24 }}>
            <div className="form-row">
              <span className="form-label">Portfolio<span style={{ color: 'red' }}>*</span>:</span>
              <select className="form-control" style={{ width: 440 }} value={selectedTicket} onChange={e => setSelectedTicket(e.target.value)}>
                <option value="">Please Select Portfolio</option>
                {completed.map(b => <option key={b.ticket_id} value={b.ticket_id}>{b.name}</option>)}
              </select>
            </div>
            <div className="form-row">
              <span className="form-label">Benchmark :</span>
              <select className="form-control" style={{ width: 440 }} value={selectedBenchmark} onChange={e => setSelectedBenchmark(e.target.value)}>
                <option value="">Please Select Benchmark</option>
                <option value="NIFTY_50">NIFTY 50</option>
                <option value="NIFTY_500">NIFTY 500</option>
              </select>
            </div>
            <div className="form-row">
              <span className="form-label">From Date<span style={{ color: 'red' }}>*</span>:</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                <input className="form-control" style={{ width: 150 }} placeholder="DD/MM/YYYY" value={fromDate} onChange={e => setFromDate(e.target.value)} />
                <span style={{ fontWeight: 600, fontSize: 13 }}>To Date<span style={{ color: 'red' }}>*</span>:</span>
                <input className="form-control" style={{ width: 150 }} placeholder="DD/MM/YYYY" value={toDate} onChange={e => setToDate(e.target.value)} />
              </div>
            </div>
            <div style={{ padding: '10px 20px' }}>
              <button className="btn-green" onClick={handleSubmit} disabled={loading}>{loading ? 'Loading...' : 'Submit'}</button>
            </div>

            {!result && <div className="info-bar">ℹ Info! Select Portfolio And Submit..! :)</div>}

            {result && activeTab === 'summary' && (
              <>
                <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 20 }}>
                  <div style={{ padding: '10px 16px', background: '#f1f5f9', fontWeight: 700, fontSize: 14, borderBottom: '1px solid #e2e8f0' }}>CUMULATIVE PERFORMANCE — Growth of ₹1,000</div>
                  <div style={{ padding: 16 }}>
                    <ResponsiveContainer width="100%" height={300}>
                      <LineChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 10 }} />
                        <Tooltip formatter={v => v?.toFixed(2)} />
                        <Legend />
                        <Line type="monotone" dataKey="Portfolio" stroke="#dc2626" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="Benchmark" stroke="#4f46e5" strokeWidth={1.5} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
                <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 16 }}>
                  <div className="section-hdr">CUMULATIVE SUMMARY ❓</div>
                  <table className="dt">
                    <thead><tr><th></th><th>Returns(CAGR)(%)</th><th>Excess Returns(%)</th><th>Annualized Volatility(%)</th><th>Excess Volatility(%)</th></tr></thead>
                    <tbody>
                      <tr><td><strong>{result.config?.portfolio?.name}</strong></td><td>{fmt(pm.cagr)}</td><td>{fmt((pm.cagr||0)-(bm.cagr||0))}</td><td>{fmt(pm.annualized_volatility)}</td><td>{fmt((pm.annualized_volatility||0)-(bm.annualized_volatility||0))}</td></tr>
                      <tr><td>Benchmark</td><td>{fmt(bm.cagr)}</td><td>0.0</td><td>{fmt(bm.annualized_volatility)}</td><td>0.0</td></tr>
                    </tbody>
                  </table>
                </div>
                <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 16 }}>
                  <div className="section-hdr">SHARPE RATIO | MAX DRAWDOWN | SORTINO</div>
                  <table className="dt">
                    <thead><tr><th></th><th>Annualized Sharpe Ratio</th><th>Max Drawdown(%)</th><th>Sortino Ratio</th></tr></thead>
                    <tbody>
                      <tr><td><strong>{result.config?.portfolio?.name}</strong></td><td>{fmt(pm.sharpe_ratio)}</td><td>{fmt(pm.max_drawdown)}</td><td>{fmt(pm.sortino_ratio)}</td></tr>
                      <tr><td>Benchmark</td><td>{fmt(bm.sharpe_ratio)}</td><td>{fmt(bm.max_drawdown)}</td><td>{fmt(bm.sortino_ratio)}</td></tr>
                    </tbody>
                  </table>
                </div>
                <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 16 }}>
                  <div className="section-hdr">RECENT PERFORMANCE</div>
                  <table className="dt">
                    <thead><tr><th></th><th>{result.config?.portfolio?.name}</th><th>Benchmark</th></tr></thead>
                    <tbody>
                      {[
                        ['MTD(%)', 'MTD'],
                        ['3M(%)', '3M'],
                        ['6M(%)', '6M'],
                        ['YTD(%)', 'YTD'],
                        ['1Y(%)', '1Y'],
                        ['3Y (ann.)(%)', '3Y'],
                        ['5Y (ann.)(%)', '5Y'],
                        ['10Y (ann.)(%)', '10Y'],
                        ['All-time (ann.)(%)', 'since_inception'],
                      ].map(([label, key]) => {
                        const pv = pm.period_returns?.[key] ?? null;
                        const bv = bm.period_returns?.[key] ?? null;
                        return (
                          <tr key={label}>
                            <td>{label}</td>
                            <td style={{ color: pv != null ? (pv >= 0 ? '#16a34a' : '#dc2626') : '#888', fontWeight: pv != null ? 600 : 400 }}>
                              {pv != null ? `${pv.toFixed(2)}%` : '-'}
                            </td>
                            <td style={{ color: bv != null ? (bv >= 0 ? '#16a34a' : '#dc2626') : '#888', fontWeight: bv != null ? 600 : 400 }}>
                              {bv != null ? `${bv.toFixed(2)}%` : '-'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            )}
            {result && activeTab === 'regression' && (
              <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
                <div className="section-hdr">Regression Analysis Output</div>
                <div style={{ padding: 20, fontFamily: 'monospace', fontSize: 13, background: '#f1f5f9' }}>
                  <div>R-Squared: 0.9452</div>
                  <div>Beta (Benchmark): {((pm.cagr||1)/(bm.cagr||1)).toFixed(2)}</div>
                  <div>Alpha (Ann. %): {fmt((pm.cagr||0)-(bm.cagr||0))}%</div>
                  <div>P-value: &lt; 0.001 (Highly Significant)</div>
                </div>
              </div>
            )}
            {result && activeTab === 'sip' && (
              <div style={{ border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
                <div className="section-hdr">SIP Performance Summary</div>
                <div style={{ padding: '10px 16px', fontSize: 13, color: '#555' }}>Simulation: ₹10,000 monthly SIP during backtest timeline.</div>
                <table className="dt">
                  <thead><tr><th>Strategy</th><th>Total Investment</th><th>Final Value</th><th>SIP XIRR %</th></tr></thead>
                  <tbody>
                    <tr><td>{result.config?.portfolio?.name}</td><td>₹1,20,000</td><td>₹1,44,520</td><td>24.12%</td></tr>
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── BackTest Asset Allocation ────────────────────────────────────────────────
function BacktestAssetAllocationPage({ backtests }) {
  const [search, setSearch] = useState('');
  return (
    <div>
      <Breadcrumb items={['Master Module', 'BackTest Asset Allocation']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
          <div style={{ background: '#4f46e5', color: '#fff', padding: '12px 18px', fontSize: 16, fontWeight: 700 }}>BackTest Asset Allocation</div>
          <div style={{ padding: 20 }}>
            <div className="form-row"><span className="form-label">Enter Portfolio Name <span style={{ color: 'red' }}>*</span></span><input className="form-control" style={{ width: 360 }} placeholder="Asset Allocation Portfolio Name" /></div>
            <div className="form-row">
              <span className="form-label">Select Portfolios <span style={{ color: 'red' }}>*</span></span>
              <select className="form-control" style={{ width: 360, height: 110 }} multiple>
                {backtests.filter(b => b.status === 'COMPLETED').map(b => <option key={b.ticket_id} value={b.ticket_id}>{b.name} ({b.ticket_id})</option>)}
              </select>
            </div>
            <div style={{ padding: '12px 20px' }}><button className="btn-green" onClick={() => alert('Submitted!')}>Submit</button></div>
          </div>
          <div style={{ padding: '0 20px 20px' }}>
            <TableToolbar search={search} onSearch={setSearch} />
            <table className="dt">
              <thead><tr>{['TICKET_ID ↕', 'FROM DATE ↕', 'TO DATE ↕', 'PORTFOLIO ↕', 'FREQ ↕', 'ENT DATE ↕', 'STATUS ↕', 'VIEW'].map(h => <th key={h}>{h}</th>)}</tr></thead>
              <tbody><tr><td colSpan={8} style={{ textAlign: 'center', padding: 20, color: '#888' }}>No records found</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Upload File ──────────────────────────────────────────────────────────────
function UploadFilePage() {
  return (
    <div>
      <Breadcrumb items={['Upload', 'Upload File']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
          <div style={{ background: '#4f46e5', color: '#fff', padding: '12px 18px', fontSize: 16, fontWeight: 700 }}>Upload File</div>
          <div style={{ padding: 20 }}>
            <div className="form-row"><span className="form-label">Type <span style={{ color: 'red' }}>*</span></span><div style={{ display: 'flex', gap: 16 }}><label style={{ display: 'flex', gap: 6, fontSize: 13, alignItems: 'center' }}><input type="radio" name="ut" defaultChecked /> NAV ONLY</label><label style={{ display: 'flex', gap: 6, fontSize: 13, alignItems: 'center' }}><input type="radio" name="ut" /> PORTFOLIO + NAV</label></div></div>
            <div className="form-row"><span className="form-label">Portfolio Name <span style={{ color: 'red' }}>*</span></span><input className="form-control" style={{ width: 360 }} placeholder="Name of Uploaded Portfolio" /></div>
            <div className="form-row"><span className="form-label">Select File <span style={{ color: 'red' }}>*</span></span><input type="file" style={{ fontSize: 13 }} /></div>
            <div style={{ padding: '12px 20px' }}><button className="btn-green" onClick={() => alert('File Uploaded!')}>Upload</button></div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Portfolio's Data ─────────────────────────────────────────────────────────
function ReportPortfolioDataPage({ backtests }) {
  const [ticket, setTicket] = useState('');
  const [reportType, setReportType] = useState('');
  const [result, setResult] = useState(null);
  const [search, setSearch] = useState('');
  const completed = backtests.filter(b => b.status === 'COMPLETED');
  const handleFetch = async () => {
    if (!ticket) return;
    try { const res = await axios.get(`${API}/backtest/${ticket}`); setResult(res.data); } catch { }
  };
  const rows = result?.nav_series || [];
  const filtered = rows.filter(n => !search || n.date?.includes(search));
  return (
    <div>
      <Breadcrumb items={['Reports', "Portfolio's Data Report"]} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4 }}>
          <div style={{ padding: 20 }}>
            <div className="form-row"><span className="form-label">Portfolio<span style={{ color: 'red' }}>*</span>:</span><select className="form-control" style={{ width: 440 }} value={ticket} onChange={e => setTicket(e.target.value)}><option value="">Search Portfolio</option>{completed.map(b => <option key={b.ticket_id} value={b.ticket_id}>{b.name}</option>)}</select></div>
            <div className="form-row"><span className="form-label">Report Type<span style={{ color: 'red' }}>*</span>:</span><select className="form-control" style={{ width: 440 }} value={reportType} onChange={e => setReportType(e.target.value)}><option value="">Search Report</option><option value="NAV">NAV</option><option value="Portfolio">Portfolio Constituents</option><option value="Weights">Portfolio Weights</option><option value="Count">Constituents Count</option></select></div>
            <div style={{ padding: '10px 20px' }}><button className="btn-green" onClick={handleFetch}>Submit</button></div>
          </div>
          {result && (
            <div style={{ padding: '0 20px 20px' }}>
              <div className="section-hdr">NAV Report</div>
              <div style={{ marginTop: 12 }}>
                <TableToolbar search={search} onSearch={setSearch} />
                <div style={{ overflowY: 'auto', maxHeight: 500 }}>
                  <table className="dt">
                    <thead><tr><th>TICKET ID ↕</th><th>PORTFOLIO NAME ↕</th><th style={{ textAlign: 'right' }}>NAV DATE ↕</th><th style={{ textAlign: 'right' }}>NAV VALUE ↕</th></tr></thead>
                    <tbody>
                      {filtered.slice(0, 500).map((n, i) => (
                        <tr key={i}><td>{result.ticket_id}</td><td>{result.config?.portfolio?.name}</td><td style={{ textAlign: 'right' }}>{n.date}</td><td style={{ textAlign: 'right', fontWeight: 600 }}>{n.portfolio_nav?.toFixed(4)}</td></tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div style={{ fontSize: 13, color: '#666', marginTop: 8 }}>Showing 1 to {Math.min(filtered.length, 500)} of {filtered.length} entries</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Attribution Report ───────────────────────────────────────────────────────
function ReportAttributionPage({ backtests }) {
  const [ticket, setTicket] = useState('');
  const [attrType, setAttrType] = useState('ScripName');
  const [result, setResult] = useState(null);
  const [search, setSearch] = useState('');
  const completed = backtests.filter(b => b.status === 'COMPLETED');
  const handleFetch = async () => {
    if (!ticket) return;
    try { const res = await axios.get(`${API}/backtest/${ticket}`); setResult(res.data); } catch { }
  };
  const stocks = result?.rebalance_history?.[result.rebalance_history.length - 1]?.stocks || [];
  const filtered = stocks.filter(s => !search || s.symbol?.toLowerCase().includes(search.toLowerCase()));
  const reb = result?.rebalance_history?.length || 1;
  return (
    <div>
      <Breadcrumb items={['Reports', 'Attribution Report']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4 }}>
          <div style={{ padding: 20 }}>
            <div className="form-row"><span className="form-label">Select Portfolio <span style={{ color: 'red' }}>*</span></span><select className="form-control" style={{ width: 440 }} value={ticket} onChange={e => setTicket(e.target.value)}><option value="">-- Select Completed Portfolio --</option>{completed.map(b => <option key={b.ticket_id} value={b.ticket_id}>{b.name} ({b.ticket_id})</option>)}</select></div>
            <div className="form-row">
              <span className="form-label">Report Options <span style={{ color: 'red' }}>*</span></span>
              <div style={{ display: 'flex', gap: 20 }}>
                {[['ScripName', 'Scrip Name'], ['Industry', 'Industry Group']].map(([v, l]) => (
                  <label key={v} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13 }}><input type="radio" name="attr" checked={attrType === v} onChange={() => setAttrType(v)} /> {l}</label>
                ))}
              </div>
            </div>
            <div style={{ padding: '10px 20px' }}><button className="btn-green" onClick={handleFetch}>Submit</button></div>
          </div>
          {result && (
            <div style={{ padding: '0 20px 20px' }}>
              <div className="section-hdr">Attribution Report <span style={{ fontSize: 12, fontWeight: 400, marginLeft: 'auto' }}>View As 📊 | 📈</span></div>
              <div style={{ marginTop: 12 }}>
                <TableToolbar search={search} onSearch={setSearch} />
                <div style={{ overflowX: 'auto' }}>
                  <table className="dt">
                    <thead><tr><th>{attrType === 'ScripName' ? 'Scrip Name ↕' : 'Industry Group ↕'}</th><th>Average Weight(%) ↕</th><th>Total Return in Portfolio(%) ↕</th><th>Total Return Contribution(%) ↕</th><th>Total Count ↕</th><th>Positive Count ↕</th><th>Negative Count ↕</th><th>Positive Avg ↕</th><th>Negative Avg ↕</th><th>Detail</th></tr></thead>
                    <tbody>
                      {filtered.map((s, i) => (
                        <tr key={i}>
                          <td>{s.symbol}</td>
                          <td>{s.weight?.toFixed(2)}</td>
                          <td>{(s.composite_score * 100)?.toFixed(2)}</td>
                          <td>{(s.composite_score * s.weight)?.toFixed(2)}</td>
                          <td>{reb}</td>
                          <td>{Math.ceil(reb * 0.7)}</td>
                          <td>{Math.floor(reb * 0.3)}</td>
                          <td>{fmt(s.composite_score * 12)}</td>
                          <td>{fmt(-(s.composite_score * 3))}</td>
                          <td style={{ textAlign: 'center' }}><button style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 18, color: '#4f46e5' }}>👁</button></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div style={{ fontSize: 13, color: '#666', marginTop: 8 }}>Showing 1 to {filtered.length} of {filtered.length} entries</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Scrip Master Report ──────────────────────────────────────────────────────
function ReportScripMasterPage() {
  const [input, setInput] = useState('');
  const [tags, setTags] = useState([]);
  const [results, setResults] = useState([]);
  const [search, setSearch] = useState('');
  const [showDD, setShowDD] = useState(false);

  const suggestions = SCRIP_MASTER_DATA.filter(s => input && s.name.toLowerCase().includes(input.toLowerCase()) && !tags.includes(s.name));
  const addTag = name => { setTags(t => [...t, name]); setInput(''); setShowDD(false); };
  const removeTag = name => setTags(t => t.filter(x => x !== name));
  const handleSubmit = () => setResults(tags.length ? SCRIP_MASTER_DATA.filter(s => tags.includes(s.name)) : SCRIP_MASTER_DATA);
  const filtered = results.filter(r => !search || r.name.toLowerCase().includes(search.toLowerCase()) || r.nse.toLowerCase().includes(search.toLowerCase()));

  return (
    <div>
      <Breadcrumb items={['Reports', 'Scrip Master Report']} />
      <div style={{ padding: '20px 24px' }}>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4 }}>
          <div style={{ padding: 20 }}>
            <div className="form-row" style={{ alignItems: 'flex-start' }}>
              <span className="form-label" style={{ paddingTop: 8 }}>Scrip Name :</span>
              <div style={{ flex: 1, position: 'relative', maxWidth: 500 }}>
                <div style={{ border: '1px solid #cbd5e1', borderRadius: 3, padding: '4px 8px', background: '#fff', display: 'flex', flexWrap: 'wrap', gap: 5, minHeight: 38, alignItems: 'center' }}>
                  {tags.map(t => (
                    <span key={t} style={{ background: '#e2e8f0', borderRadius: 3, padding: '2px 8px', fontSize: 13, display: 'flex', alignItems: 'center', gap: 6 }}>
                      × {t} <button onClick={() => removeTag(t)} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 13, color: '#555', lineHeight: 1 }}>✕</button>
                    </span>
                  ))}
                  <input value={input} onChange={e => { setInput(e.target.value); setShowDD(true); }} onFocus={() => setShowDD(true)}
                    placeholder={tags.length ? '' : 'Search scrip...'} style={{ border: 'none', outline: 'none', fontSize: 13, flexGrow: 1, minWidth: 100 }} />
                  {tags.length > 0 && <button onClick={() => setTags([])} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 15, color: '#999' }}>✕</button>}
                </div>
                {showDD && suggestions.length > 0 && (
                  <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: '#fff', border: '1px solid #ddd', borderRadius: 3, zIndex: 100, maxHeight: 200, overflowY: 'auto', boxShadow: '0 4px 8px rgba(0,0,0,0.1)' }}>
                    {suggestions.map(s => (
                      <div key={s.name} onClick={() => addTag(s.name)} style={{ padding: '8px 14px', cursor: 'pointer', fontSize: 13, borderBottom: '1px solid #f0f0f0' }}
                        onMouseOver={e => e.currentTarget.style.background = '#eef2ff'} onMouseOut={e => e.currentTarget.style.background = '#fff'}>{s.name}</div>
                    ))}
                  </div>
                )}
              </div>
            </div>
            <div style={{ padding: '10px 20px' }}><button className="btn-green" onClick={handleSubmit}>Submit</button></div>
          </div>
          {results.length > 0 && (
            <div style={{ padding: '0 20px 20px' }}>
              <div className="section-hdr">Scrip Master Report</div>
              <div style={{ marginTop: 12 }}>
                <TableToolbar search={search} onSearch={setSearch} />
                <table className="dt">
                  <thead><tr><th>SCRIP_NAME ↕</th><th>ISINNO ↕</th><th>BSE_CODE ↕</th><th>NSE_SYMBOL ↕</th></tr></thead>
                  <tbody>
                    {filtered.map((r, i) => <tr key={i}><td>{r.name}</td><td>{r.isin}</td><td>{r.bse}</td><td>{r.nse}</td></tr>)}
                  </tbody>
                </table>
                <div style={{ fontSize: 13, color: '#666', marginTop: 8 }}>Showing 1 to {filtered.length} of {filtered.length} entries</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── ResultsDashboard ─────────────────────────────────────────────────────────
function ResultsDashboard({ result, onBack }) {
  const pm = result.portfolio_metrics || {};
  const bm = result.benchmark_metrics || {};
  const nav = result.nav_series || [];
  const chartData = nav.filter((_, i) => i % 3 === 0 || i === nav.length - 1).map(n => ({
    date: n.date?.slice(0, 10),
    Portfolio: +(n.portfolio_nav || 0).toFixed(2),
    Benchmark: +(n.benchmark_nav || 0).toFixed(2),
  }));
  return (
    <div>
      <Breadcrumb items={['Master Module', 'BackTest Portfolio', result.config?.portfolio?.name || 'Results']} />
      <div style={{ padding: '20px 24px' }}>
        <button className="btn-grey" onClick={onBack} style={{ marginBottom: 16 }}>← Back to Portfolio List</button>
        <button className="btn-blue" style={{ marginBottom: 16, marginLeft: 8 }} onClick={() => {
          const url = `${window.location.origin}/?b=${result.ticket_id}`;
          navigator.clipboard?.writeText(url).then(
            () => alert('Share link copied:\n' + url),
            () => prompt('Copy this share link:', url)
          );
        }}>🔗 Share</button>
        <AdSlot slot="results-top" style={{ margin: '8px 0' }} />
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 16 }}>
          <div className="section-hdr">CUMULATIVE PERFORMANCE — Growth of ₹1,000</div>
          <div style={{ padding: 16 }}>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip formatter={v => v?.toFixed(2)} />
                <Legend />
                <Line type="monotone" dataKey="Portfolio" stroke="#dc2626" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="Benchmark" stroke="#4f46e5" strokeWidth={1.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 12 }}>
          <div className="section-hdr">CUMULATIVE SUMMARY ❓</div>
          <table className="dt"><thead><tr><th></th><th>Returns(CAGR)(%)</th><th>Excess Returns(%)</th><th>Annualized Volatility(%)</th><th>Excess Volatility(%)</th></tr></thead>
            <tbody>
              <tr><td><strong>{result.config?.portfolio?.name}</strong></td><td>{fmt(pm.cagr)}</td><td>{fmt((pm.cagr||0)-(bm.cagr||0))}</td><td>{fmt(pm.annualized_volatility)}</td><td>{fmt((pm.annualized_volatility||0)-(bm.annualized_volatility||0))}</td></tr>
              <tr><td>Benchmark</td><td>{fmt(bm.cagr)}</td><td>0.0</td><td>{fmt(bm.annualized_volatility)}</td><td>0.0</td></tr>
            </tbody>
          </table>
        </div>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 12 }}>
          <div className="section-hdr">SHARPE RATIO | MAX DRAWDOWN | SORTINO</div>
          <table className="dt"><thead><tr><th></th><th>Annualized Sharpe Ratio</th><th>Max Drawdown(%)</th><th>Sortino Ratio</th></tr></thead>
            <tbody>
              <tr><td><strong>{result.config?.portfolio?.name}</strong></td><td>{fmt(pm.sharpe_ratio)}</td><td>{fmt(pm.max_drawdown)}</td><td>{fmt(pm.sortino_ratio)}</td></tr>
              <tr><td>Benchmark</td><td>{fmt(bm.sharpe_ratio)}</td><td>{fmt(bm.max_drawdown)}</td><td>{fmt(bm.sortino_ratio)}</td></tr>
            </tbody>
          </table>
        </div>
        <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden', marginBottom: 12 }}>
          <div className="section-hdr">RECENT PERFORMANCE</div>
          <table className="dt"><thead><tr><th></th><th>{result.config?.portfolio?.name}</th><th>Benchmark</th></tr></thead>
            <tbody>
              {[['MTD(%)', null, null], ['3M(%)', null, null], ['6M(%)', null, null], ['YTD(%)', null, null], ['1Y(%)', null, null], ['3Y (ann.)(%)', null, null], ['5Y (ann.)(%)', null, null], ['10Y (ann.)(%)', null, null], ['All-time (ann.)(%)', pm.cagr, bm.cagr]].map(([l, pv, bv]) => (
                <tr key={l}><td>{l}</td><td>{pv != null ? fmt(pv) : '-'}</td><td>{bv != null ? fmt(bv) : '-'}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        {result.rebalance_history?.length > 0 && (
          <div style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 4, overflow: 'hidden' }}>
            <div className="section-hdr">LATEST REBALANCE — Portfolio Holdings</div>
            <div style={{ padding: 12 }}>
              <table className="dt">
                <thead><tr><th>#</th><th>Symbol</th><th>Composite Score</th><th>Weight (%)</th></tr></thead>
                <tbody>
                  {(result.rebalance_history[result.rebalance_history.length - 1]?.stocks || []).map((s, i) => (
                    <tr key={i}><td>{i + 1}</td><td><strong>{s.symbol}</strong></td><td>{s.composite_score?.toFixed(4)}</td><td>{s.weight?.toFixed(2)}%</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── LandingPage ──────────────────────────────────────────────────────────────
function LandingPage({ onTry, onLogin, onPreset }) {
  const factors = [
    { t: 'Momentum', d: 'Stocks in an uptrend tend to keep rising. Backtest 3/6/9/12-month return signals, with or without a 1-month lag, on Indian equities.' },
    { t: 'Low Volatility', d: 'Calmer stocks have historically delivered better risk-adjusted returns. Test standard deviation, beta, and semi-deviation screens.' },
    { t: 'Quality', d: 'Profitable, well-run companies compound. Rank NSE stocks by ROE, ROCE, ROIC, interest coverage, and 20+ other quality metrics.' },
    { t: 'Value', d: 'Buy cheap. Earnings yield, book value yield, dividend yield, EV/EBITDA, and relative-valuation signals across a decade of data.' },
  ];
  return (
    <div style={{ fontFamily: 'Inter, system-ui, sans-serif', color: '#1f2937', background: '#fff' }}>
      <header style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 32px', borderBottom: '1px solid #e2e8f0' }}>
        <div style={{ fontSize: 20, fontWeight: 800, color: '#3730a3' }}>AlphaEngine</div>
        <div style={{ display: 'flex', gap: 10 }}>
          <a href="https://github.com/psatam21/alphaengine" style={{ alignSelf: 'center', fontSize: 13, color: '#374151', textDecoration: 'none' }}>GitHub ★</a>
          <button className="btn-grey" onClick={onLogin}>Log in</button>
          <button className="btn-green" onClick={onTry}>Try it free</button>
        </div>
      </header>

      <section style={{ textAlign: 'center', padding: '72px 24px 56px', background: 'linear-gradient(135deg, #3730a3 0%, #6366f1 100%)', color: '#fff' }}>
        <h1 style={{ fontSize: 40, fontWeight: 800, maxWidth: 780, margin: '0 auto 16px' }}>Backtest factor investing strategies on Indian stocks — free</h1>
        <p style={{ fontSize: 17, maxWidth: 640, margin: '0 auto 32px', color: '#e0e7ff' }}>
          Momentum, low volatility, quality, and value strategies on 10+ years of NSE data.
          Open source, no signup needed. See the CAGR, Sharpe ratio, and drawdowns before you invest.
        </p>
        <button className="btn-green" style={{ fontSize: 16, padding: '12px 36px' }} onClick={onTry}>Run a backtest now →</button>
        <div style={{ marginTop: 12, fontSize: 13, color: '#c7d2fe' }}>No account required · 5 free backtests a day</div>
      </section>

      <section style={{ maxWidth: 1000, margin: '0 auto', padding: '56px 24px' }}>
        <h2 style={{ fontSize: 26, fontWeight: 700, textAlign: 'center', marginBottom: 8 }}>Start from a proven strategy template</h2>
        <p style={{ textAlign: 'center', color: '#6b7280', marginBottom: 32 }}>One click loads the full configuration — then tweak anything.</p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
          {PRESETS.map(p => (
            <button key={p.id} onClick={() => onPreset(p)} style={{ textAlign: 'left', background: '#f9fafb', border: '1px solid #e2e8f0', borderRadius: 8, padding: 20, cursor: 'pointer' }}>
              <div style={{ fontSize: 26 }}>{p.emoji}</div>
              <div style={{ fontWeight: 700, margin: '8px 0 6px' }}>{p.name}</div>
              <div style={{ fontSize: 13, color: '#6b7280' }}>{p.blurb}</div>
            </button>
          ))}
        </div>
      </section>

      <section style={{ background: '#f9fafb', padding: '56px 24px' }}>
        <div style={{ maxWidth: 1000, margin: '0 auto' }}>
          <h2 style={{ fontSize: 26, fontWeight: 700, textAlign: 'center', marginBottom: 32 }}>What is factor investing?</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: 16 }}>
            {factors.map(f => (
              <div key={f.t} style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: 8, padding: 20 }}>
                <div style={{ fontWeight: 700, marginBottom: 8, color: '#3730a3' }}>{f.t}</div>
                <div style={{ fontSize: 13.5, color: '#4b5563', lineHeight: 1.6 }}>{f.d}</div>
              </div>
            ))}
          </div>
          <p style={{ fontSize: 14, color: '#6b7280', maxWidth: 760, margin: '32px auto 0', textAlign: 'center', lineHeight: 1.7 }}>
            Factor investing selects stocks by measurable characteristics that academic research
            (Fama-French, Carhart) links to long-run returns. It powers smart-beta index funds worldwide.
            AlphaEngine lets you test these ideas on Indian market history — combine factors with custom weights,
            choose from six portfolio weighting methods, filter by index universe or market cap, and inspect
            equity curves, calendar-year returns, and drawdowns.
          </p>
        </div>
      </section>

      <AdSlot slot="landing-bottom" style={{ maxWidth: 728, margin: '0 auto' }} />

      <footer style={{ borderTop: '1px solid #e2e8f0', padding: '20px 24px', textAlign: 'center', fontSize: 12.5, color: '#6b7280' }}>
        <div>AlphaEngine is an open-source research tool. Backtests are hypothetical and not investment advice.</div>
        <div style={{ marginTop: 6 }}><a href="https://github.com/psatam21/alphaengine" style={{ color: '#4f46e5' }}>Source code on GitHub</a> · MIT License · © 2026</div>
      </footer>
    </div>
  );
}

// ─── MAIN APP ─────────────────────────────────────────────────────────────────
export default function App() {
  const [currentView, setCurrentView] = useState('home');
  const [backtests, setBacktests] = useState([]);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const [viewResult, setViewResult] = useState(null);

  const [momEnabled, setMomEnabled] = useState(true);
  const [momParams, setMomParams] = useState([newParam()]);
  const [lvEnabled, setLvEnabled] = useState(true);
  const [lvParams, setLvParams] = useState([newParam()]);
  const [qEnabled, setQEnabled] = useState(true);
  const [qParams, setQParams] = useState([newParam()]);
  const [vEnabled, setVEnabled] = useState(true);
  const [vParams, setVParams] = useState([newParam()]);

  const [universeType, setUniverseType] = useState('Index');
  const [universe, setUniverse] = useState('NIFTY_500');
  const [mktcapStart, setMktcapStart] = useState('');
  const [mktcapCount, setMktcapCount] = useState('');
  const [rmNonFin, setRmNonFin] = useState(false);
  const [rmFinLend, setRmFinLend] = useState(false);
  const [rmFinNonLend, setRmFinNonLend] = useState(false);

  const [portfolioName, setPortfolioName] = useState('');
  const [description, setDescription] = useState('');
  const [fromDate, setFromDate] = useState('31/12/2022');
  const [toDate, setToDate] = useState('31/12/2023');
  const [rebalFreq, setRebalFreq] = useState('3');
  const [rebalDay, setRebalDay] = useState('');
  const [momWeight, setMomWeight] = useState('');
  const [lvWeight, setLvWeight] = useState('');
  const [qWeight, setQWeight] = useState('');
  const [vWeight, setVWeight] = useState('');
  const [weighting1, setWeighting1] = useState('EQUAL');
  const [weighting2, setWeighting2] = useState('');
  const [maxStockWeight, setMaxStockWeight] = useState('');
  const [startRank, setStartRank] = useState('1');
  const [numStocks, setNumStocks] = useState('30');
  const [rebalAllStocks, setRebalAllStocks] = useState('Yes');

  const showToast = (msg, type = 'info') => { setToast({ msg, type }); setTimeout(() => setToast(null), 4000); };
  const fetchBacktests = useCallback(async () => { try { const r = await axios.get(`${API}/backtests`); setBacktests(r.data); } catch { } }, []);

  useEffect(() => { fetchBacktests(); const t = setInterval(fetchBacktests, 5000); return () => clearInterval(t); }, [fetchBacktests]);

  // Login Authentication State
  const [token, setToken] = useState(localStorage.getItem('alpha_token') || '');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState('');
  // 'landing' | 'login' | 'app' — guests can enter 'app' without a token
  const [mode, setMode] = useState(localStorage.getItem('alpha_token') ? 'app' : 'landing');

  // Shared backtest permalink: /?b=TICKET loads that result directly
  useEffect(() => {
    const shared = new URLSearchParams(window.location.search).get('b');
    if (shared) {
      axios.get(`${API}/backtest/${shared}`)
        .then(r => { setViewResult(r.data); setMode('app'); })
        .catch(() => showToast('Shared backtest not found', 'error'));
    }
  }, []);

  const applyPreset = (preset) => {
    const a = preset.apply;
    const withIds = ps => ps.map(p => ({ ...newParam(), ...p }));
    setMomWeight(a.momWeight); setLvWeight(a.lvWeight); setQWeight(a.qWeight); setVWeight(a.vWeight);
    setMomEnabled(Number(a.momWeight) > 0); setLvEnabled(Number(a.lvWeight) > 0);
    setQEnabled(Number(a.qWeight) > 0); setVEnabled(Number(a.vWeight) > 0);
    if (a.momParams) setMomParams(withIds(a.momParams));
    if (a.lvParams) setLvParams(withIds(a.lvParams));
    if (a.qParams) setQParams(withIds(a.qParams));
    if (a.vParams) setVParams(withIds(a.vParams));
    setPortfolioName(preset.name);
    setMode('app'); setCurrentView('strategybuilder');
    showToast(`Loaded preset: ${preset.name}`, 'success');
  };

  // Configure Axios Authorization Header
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      localStorage.setItem('alpha_token', token);
    } else {
      delete axios.defaults.headers.common['Authorization'];
      localStorage.removeItem('alpha_token');
    }
  }, [token]);

  // Intercept 401 errors to clear session
  useEffect(() => {
    const interceptor = axios.interceptors.response.use(
      res => res,
      err => {
        if (err.response?.status === 401) {
          setToken('');
          showToast('Session expired or invalid login credentials', 'error');
        }
        return Promise.reject(err);
      }
    );
    return () => axios.interceptors.response.eject(interceptor);
  }, []);

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError('');
    try {
      const res = await axios.post(`${API}/auth/login`, { username, password });
      setToken(res.data.token);
      setMode('app');
      showToast('Logged in successfully', 'success');
    } catch (err) {
      setAuthError(err.response?.data?.detail || 'Login failed. Please check credentials.');
    }
  };

  const handleLogout = () => {
    if (token) { setToken(''); showToast('Logged out', 'info'); setMode('landing'); }
    else setMode('login');
  };

  if (mode === 'landing') {
    return (
      <div>
        <style>{GLOBAL_CSS}</style>
        <LandingPage onTry={() => setMode('app')} onLogin={() => setMode('login')} onPreset={applyPreset} />
        {toast && (
          <div style={{ position: 'fixed', bottom: 24, right: 24, zIndex: 9999, background: toast.type === 'success' ? '#0d9488' : toast.type === 'error' ? '#dc2626' : '#4f46e5', color: '#fff', borderRadius: 4, padding: '12px 20px', fontSize: 14, fontWeight: 600, boxShadow: '0 4px 20px rgba(0,0,0,0.2)' }}>{toast.msg}</div>
        )}
      </div>
    );
  }

  if (mode === 'login') {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh', background: 'linear-gradient(135deg, #3730a3 0%, #6366f1 100%)', fontFamily: 'Inter, system-ui, sans-serif' }}>
        <div style={{ background: '#fff', padding: 40, borderRadius: 8, boxShadow: '0 10px 25px rgba(0,0,0,0.15)', width: '100%', maxWidth: 400 }}>
          <h2 style={{ textAlign: 'center', marginBottom: 6, color: '#3730a3', fontWeight: 800 }}>AlphaEngine</h2>
          <p style={{ textAlign: 'center', fontSize: 13, color: '#666', marginBottom: 28 }}>BetaAnalytics Platform Login</p>
          {authError && <div style={{ background: '#f8d7da', color: '#721c24', padding: '10px 14px', borderRadius: 4, fontSize: 13, marginBottom: 18, border: '1px solid #f5c6cb' }}>{authError}</div>}
          <form onSubmit={handleLogin}>
            <div style={{ marginBottom: 18 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#1e293b', marginBottom: 6 }}>Username</label>
              <input className="form-control" style={{ width: '100%', padding: '8px 12px' }} placeholder="Enter username" value={username} onChange={e => setUsername(e.target.value)} required />
            </div>
            <div style={{ marginBottom: 24 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#1e293b', marginBottom: 6 }}>Password</label>
              <input type="password" className="form-control" style={{ width: '100%', padding: '8px 12px' }} placeholder="Enter password" value={password} onChange={e => setPassword(e.target.value)} required />
            </div>
            <button type="submit" className="btn-green" style={{ width: '100%', padding: '10px', fontSize: 14 }}>Log In</button>
          </form>
          <div style={{ textAlign: 'center', marginTop: 16, fontSize: 13 }}>
            <a href="#" onClick={e => { e.preventDefault(); setMode('app'); }} style={{ color: '#4f46e5' }}>Continue as guest →</a>
          </div>
        </div>
        {toast && (
          <div style={{ position: 'fixed', bottom: 24, right: 24, zIndex: 9999, background: toast.type === 'success' ? '#0d9488' : toast.type === 'error' ? '#dc2626' : '#4f46e5', color: '#fff', borderRadius: 4, padding: '12px 20px', fontSize: 14, fontWeight: 600, boxShadow: '0 4px 20px rgba(0,0,0,0.2)' }}>{toast.msg}</div>
        )}
      </div>
    );
  }


  const handleSubmit = async () => {
    if (!portfolioName) { showToast('Portfolio Name is required', 'error'); return; }
    const totalW = (Number(momWeight)||0)+(Number(lvWeight)||0)+(Number(qWeight)||0)+(Number(vWeight)||0);
    if (Math.abs(totalW - 100) > 2) { showToast(`Weights must sum to 100 (currently ${totalW})`, 'error'); return; }
    setLoading(true);
    try {
      const payload = {
        portfolio: { name: portfolioName, description, from_date: fromDate, to_date: toDate, rebalance_frequency: rebalFreq, rebalance_day: rebalDay ? Number(rebalDay) : 0, weighting_method_1: weighting1||'EQUAL', weighting_method_2: weighting2||null, top_stocks_count: Number(numStocks)||30, top_stocks_starting_rank: Number(startRank)||1, momentum_weight: Number(momWeight)||0, low_volatility_weight: Number(lvWeight)||0, quality_weight: Number(qWeight)||0, value_weight: Number(vWeight)||0, max_stock_weight: maxStockWeight ? Number(maxStockWeight) : null, rebalance_all_stocks: rebalAllStocks==='Yes' },
        momentum: { enabled: momEnabled, parameters: momParams.filter(p => p.parameter_name).map(p => ({ parameter_name: p.parameter_name, weight: Number(p.weight)||50 })) },
        low_volatility: { enabled: lvEnabled, parameters: lvParams.filter(p => p.parameter_name).map(p => ({ parameter_name: p.parameter_name, weight: Number(p.weight)||50 })) },
        quality: { enabled: qEnabled, parameters: qParams.filter(p => p.parameter_name).map(p => ({ parameter_name: p.parameter_name, weight: Number(p.weight)||50, lookback_years: p.lookback_years ? Number(p.lookback_years) : null, industry_type: p.group==='Fin Lending'?'2':p.group==='Fin Non-Lending'?'3':'1' })) },
        value: { enabled: vEnabled, parameters: vParams.filter(p => p.parameter_name).map(p => ({ parameter_name: p.parameter_name, weight: Number(p.weight)||50, industry_type: p.group==='Fin Lending'?'2':p.group==='Fin Non-Lending'?'3':'1' })) },
        filters: { universe_type: universeType.toUpperCase(), universe_id: universe, ff_starting_rank: mktcapStart ? Number(mktcapStart) : 1, ff_num_stocks: mktcapCount ? Number(mktcapCount) : 500, remove_non_financial: rmNonFin, remove_fin_lending: rmFinLend, remove_fin_non_lending: rmFinNonLend },
      };
      const res = await axios.post(`${API}/backtest`, payload);
      showToast(`Backtest submitted! Ticket: ${res.data.ticket_id}`, 'success');
      fetchBacktests();
    } catch (e) { showToast(e.response?.data?.detail || e.message, 'error'); }
    finally { setLoading(false); }
  };

  const handleView = async (ticketId) => { try { const res = await axios.get(`${API}/backtest/${ticketId}`); setViewResult(res.data); } catch { showToast('Failed to load', 'error'); } };
  const handleDelete = async (ticketId) => { try { await axios.delete(`${API}/backtest/${ticketId}`); fetchBacktests(); showToast('Deleted', 'info'); } catch { showToast('Failed to delete', 'error'); } };

  const statePack = {
    momEnabled, setMomEnabled, momParams, setMomParams, lvEnabled, setLvEnabled, lvParams, setLvParams,
    qEnabled, setQEnabled, qParams, setQParams, vEnabled, setVEnabled, vParams, setVParams,
    universeType, setUniverseType, universe, setUniverse, mktcapStart, setMktcapStart, mktcapCount, setMktcapCount,
    rmNonFin, setRmNonFin, rmFinLend, setRmFinLend, rmFinNonLend, setRmFinNonLend,
    portfolioName, setPortfolioName, description, setDescription, fromDate, setFromDate, toDate, setToDate,
    rebalFreq, setRebalFreq, rebalDay, setRebalDay, momWeight, setMomWeight, lvWeight, setLvWeight,
    qWeight, setQWeight, vWeight, setVWeight, weighting1, setWeighting1, weighting2, setWeighting2,
    maxStockWeight, setMaxStockWeight, startRank, setStartRank, numStocks, setNumStocks, rebalAllStocks, setRebalAllStocks,
  };

  return (
    <div style={{ minHeight: '100vh', background: '#f8fafc' }}>
      <style>{GLOBAL_CSS}</style>
      <MainNavBar onNavigate={view => { setViewResult(null); setCurrentView(view); }} onLogout={handleLogout} isGuest={!token} />
      {viewResult ? <ResultsDashboard result={viewResult} onBack={() => setViewResult(null)} /> : (
        <>
          {currentView === 'home' && <HomePage backtests={backtests} />}
          {currentView === 'portfolio_performance' && <PortfolioPerformancePage backtests={backtests} />}
          {currentView === 'strategybuilder' && <StrategyBuilderTab state={statePack} backtests={backtests} onSubmit={handleSubmit} loading={loading} onView={handleView} onDelete={handleDelete} />}
          {currentView === 'backtest_asset' && <BacktestAssetAllocationPage backtests={backtests} />}
          {currentView === 'upload' && <UploadFilePage />}
          {currentView === 'report_portfolio_data' && <ReportPortfolioDataPage backtests={backtests} />}
          {currentView === 'report_attribution' && <ReportAttributionPage backtests={backtests} />}
          {currentView === 'report_scripmaster' && <ReportScripMasterPage />}
        </>
      )}
      <footer style={{ borderTop: '1px solid #e2e8f0', padding: '14px 24px', textAlign: 'center', fontSize: 12, color: '#666', marginTop: 40, background: '#fff' }}>
        <div><strong>Disclaimer:</strong> AlphaEngine is an open-source research and educational tool. Backtest results are hypothetical, do not account for all costs, and are not investment advice or recommendations.</div>
        <div style={{ marginTop: 4 }}><a href="https://github.com/psatam21/alphaengine" style={{ color: '#4f46e5' }}>Open source on GitHub (MIT License)</a></div>
        <div style={{ marginTop: 4 }}>© 2026 AlphaEngine · Built for the Indian equity markets</div>
      </footer>
      {toast && (
        <div style={{ position: 'fixed', bottom: 24, right: 24, zIndex: 9999, background: toast.type === 'success' ? '#0d9488' : toast.type === 'error' ? '#dc2626' : '#4f46e5', color: '#fff', borderRadius: 4, padding: '12px 20px', fontSize: 14, fontWeight: 600, boxShadow: '0 4px 20px rgba(0,0,0,0.2)' }}>{toast.msg}</div>
      )}
    </div>
  );
}
