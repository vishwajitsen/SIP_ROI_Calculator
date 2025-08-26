# sip_roi_app.py
# Streamlit: SIP / Annual SIP / Lumpsum ROI Calculator (Equity-oriented MF assumptions)
# Author: Vishu Sir Blogs
# Run: streamlit run sip_roi_app.py

import math
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

# -----------------------------
# Page setup & styling
# -----------------------------
st.set_page_config(
    page_title="SIP • Annual SIP • Lumpsum ROI Calculator (India)",
    page_icon="📈",
    layout="wide"
)

st.markdown("""
<style>
:root {
  --grad: linear-gradient(135deg,#00C6FF 0%, #0072FF 25%, #A100FF 50%, #FF5F6D 75%, #FFC371 100%);
}
html, body, [class^="css"]  { background: white; color: #111827; }
.block-container { padding-top: 1.5rem; }
.v-card {
  background: rgba(255,255,255,0.95);
  border: 1px solid rgba(0,0,0,0.1);
  border-radius: 18px; padding: 18px;
  box-shadow: 0 10px 30px rgba(0,0,0,.1);
}
.v-title { font-weight: 800; background: var(--grad); -webkit-background-clip: text; -webkit-text-fill-color: transparent; text-align:center; }
.v-chip { padding: 6px 10px; border-radius: 999px; background: #f3f4f6; border: 1px solid #d1d5db; font-size: .85rem; color:#374151; }
.v-hero {
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 22px; padding: 24px 22px; margin-bottom: 12px;
  text-align:center;
}
.dataframe td, .dataframe th { color: #111827 !important; }
</style>
""", unsafe_allow_html=True)

# -----------------------------
# Logo & Title
# -----------------------------
try:
    logo = Image.open("vishwajit.jpg")
    st.image(logo, width=120)
except:
    st.warning("Logo vishwajit.jpg not found in folder.")

st.markdown("""
<div class="v-hero">
  <h1 class="v-title">📈 SIP / Annual SIP / Lumpsum ROI Calculator</h1>
  <div class="v-chip">Equity MF tax model • India • Budget 2025 assumptions</div>
  <p style="color:#374151; margin-top:8px">
    Choose a scenario, set SIP or investment amount, tenure and CAGR. Get <b>final maturity value</b>, <b>total invested</b>, 
    <b>profits</b>, and an <b>approximate tax deduction</b> under STCG/LTCG.
  </p>
</div>
""", unsafe_allow_html=True)

# -----------------------------
# Finance math helpers
# -----------------------------
def yearly_to_periodic_rate(cagr: float, periods_per_year: int) -> float:
    return (1.0 + cagr) ** (1.0/periods_per_year) - 1.0

def fv_of_annuity(pmt: float, i: float, n: int, due_end: bool=True) -> float:
    if i == 0:
        return pmt * n
    fv = pmt * ((1 + i) ** n - 1) / i
    if not due_end:
        fv *= (1 + i)
    return fv

def fv_lumpsum(pv: float, i_annual: float, years: float) -> float:
    return pv * (1 + i_annual) ** years

# -----------------------------
# Tax model (Equity MF, India)
# -----------------------------
@dataclass
class TaxBreakdown:
    stcg_gain: float
    ltcg_gain: float
    ltcg_exemption_used: float
    stcg_tax: float
    ltcg_tax: float
    cess: float
    total_tax: float

def compute_tax_equity(lots: List[Tuple[float, float, float]], ltcg_exemption: float = 125000.0,
                       stcg_rate: float = 0.20, ltcg_rate: float = 0.125, cess_rate: float = 0.04) -> TaxBreakdown:
    stcg_gain = 0.0
    ltcg_gain = 0.0
    for principal, fv, age in lots:
        gain = max(0.0, fv - principal)
        if age > 1.0:
            ltcg_gain += gain
        else:
            stcg_gain += gain

    ltcg_taxable = max(0.0, ltcg_gain - ltcg_exemption)
    ltcg_exemption_used = max(0.0, min(ltcg_gain, ltcg_exemption))

    stcg_tax_core = stcg_gain * stcg_rate
    ltcg_tax_core = ltcg_taxable * ltcg_rate
    core = stcg_tax_core + ltcg_tax_core
    cess = core * cess_rate
    total = core + cess

    return TaxBreakdown(stcg_gain, ltcg_gain, ltcg_exemption_used, stcg_tax_core, ltcg_tax_core, cess, total)

# -----------------------------
# Scenario engines
# -----------------------------
def simulate_monthly_sip(pmt_month: float, months: int, cagr: float):
    i_m = yearly_to_periodic_rate(cagr, 12)
    lots = []
    for k in range(months):
        months_grow = months - k
        fv_lot = pmt_month * ((1 + i_m) ** months_grow)
        age_years = months_grow / 12.0
        lots.append((pmt_month, fv_lot, age_years))
    fv_total = sum(f for _, f, _ in lots)
    invested = pmt_month * months
    profit = fv_total - invested
    return fv_total, invested, profit, lots

def simulate_annual_sip(pmt_year: float, years: int, cagr: float):
    i_y = cagr
    lots = []
    for k in range(years):
        years_grow = years - k
        fv_lot = pmt_year * ((1 + i_y) ** years_grow)
        lots.append((pmt_year, fv_lot, years_grow))
    fv_total = sum(f for _, f, _ in lots)
    invested = pmt_year * years
    profit = fv_total - invested
    return fv_total, invested, profit, lots

def simulate_lumpsum(pv: float, years: int, cagr: float):
    fv = fv_lumpsum(pv, cagr, years)
    invested = pv
    profit = fv - invested
    lots = [(pv, fv, years)]
    return fv, invested, profit, lots

# -----------------------------
# UI Tabs
# -----------------------------
tabs = st.tabs(["💸 Monthly SIP", "📅 Annual SIP", "💼 Lumpsum"])

def show_results(fv, invested, profit, tax, scenario_name):
    take_home = fv - tax.total_tax
    net_profit = take_home - invested

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Final Value (Before Tax)", f"₹ {fv:,.0f}")
    m2.metric("Invested", f"₹ {invested:,.0f}")
    m3.metric("Profit (Before Tax)", f"₹ {profit:,.0f}")
    m4.metric("Tax to Pay", f"₹ {tax.total_tax:,.0f}")

    st.success(f"💡 {scenario_name}: You invested ₹{invested:,.0f}. "
               f"Your money grew to ₹{fv:,.0f}. After paying about ₹{tax.total_tax:,.0f} in taxes, "
               f"you will take home **₹{take_home:,.0f}**. That means your net profit (after tax) is **₹{net_profit:,.0f}**.")

with tabs[0]:
    st.markdown('<div class="v-card">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    sip_amt = c1.slider("Monthly SIP (₹)", 5000, 50000, 10000, step=500, key="sip_amt")
    months = c2.slider("Tenure (months)", 12, 360, 120, step=12, key="sip_months")
    cagr_pct = c3.slider("CAGR (%)", 2.0, 30.0, 12.0, step=0.5, key="sip_cagr")
    st.markdown('</div>', unsafe_allow_html=True)

    fv, invested, profit, lots = simulate_monthly_sip(sip_amt, months, cagr_pct/100.0)
    tax = compute_tax_equity(lots)
    show_results(fv, invested, profit, tax, "Monthly SIP")

with tabs[1]:
    st.markdown('<div class="v-card">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    annual_amt = c1.slider("Annual Investment (₹)", 60000, 500000, 120000, step=10000, key="annual_amt")
    years = c2.slider("Tenure (years)", 2, 30, 10, key="annual_years")
    cagr_pct2 = c3.slider("CAGR (%)", 2.0, 30.0, 12.0, step=0.5, key="annual_cagr")
    st.markdown('</div>', unsafe_allow_html=True)

    fv2, invested2, profit2, lots2 = simulate_annual_sip(annual_amt, years, cagr_pct2/100.0)
    tax2 = compute_tax_equity(lots2)
    show_results(fv2, invested2, profit2, tax2, "Annual SIP")

with tabs[2]:
    st.markdown('<div class="v-card">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    lump = c1.slider("Lumpsum (₹)", 100000, 500000, 200000, step=10000, key="lump_amt")
    years3 = c2.slider("Tenure (years)", 2, 30, 10, key="lump_years")
    cagr_pct3 = c3.slider("CAGR (%)", 2.0, 30.0, 12.0, step=0.5, key="lump_cagr")
    st.markdown('</div>', unsafe_allow_html=True)

    fv3, invested3, profit3, lots3 = simulate_lumpsum(lump, years3, cagr_pct3/100.0)
    tax3 = compute_tax_equity(lots3)
    show_results(fv3, invested3, profit3, tax3, "Lumpsum Investment")

# -----------------------------
# Disclaimers
# -----------------------------
st.markdown("""
---
**Disclaimers & Notes**  
• This is an educational calculator. Results are estimates based on constant CAGR and simplified tax logic.  
• Mutual funds returns are market-linked. CAGR is not guaranteed.  
• Actual taxation depends on fund category, holding period, realized sale, surcharges, set-offs, and your income regime.  
• Always consult a SEBI-registered advisor / tax professional before making investment decisions.
""")
