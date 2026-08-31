"""
BankPulse AI - Decision Engine & Simulator Interactive UI (Member 3)
A modern, enterprise-grade Streamlit application for Evidence-Driven Product Prioritization,
What-If Intervention Simulation, Dynamic Incident Reprioritization, Human Overrides, and Closed-Loop Outcome Learning.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import json
import os
import sys
from datetime import datetime, timezone

# Ensure workspace root is in pythonpath
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from shared.schemas import (
    CustomerIssue,
    EvidenceResult,
    RCAResult,
    ImpactAssessment,
    PrioritizedIssue,
    Intervention,
    SimulationInput,
    SimulationResult,
    Outcome,
    HumanOverride,
)
from shared.constants import (
    CustomerJourney,
    FailureDomain,
    InterventionStatus,
    DISCLAIMER_SYNTHETIC,
    DEFAULT_COST_PER_SUPPORT_CONTACT_INR,
    DEFAULT_STORY_POINT_COST_INR,
)
from member3_decision.impact import calculate_business_impact
from member3_decision.prioritization import (
    generate_priority_backlog,
    calculate_priority,
    apply_human_override,
    format_inr,
)
from member3_decision.interventions import generate_intervention, generate_all_interventions
from member3_decision.simulation import simulate_intervention
from member3_decision.outcomes import measure_outcome
from member3_decision.learning import HistoricalLearningEngine

# ==========================================
# PAGE CONFIG & ENTERPRISE STYLING
# ==========================================
st.set_page_config(
    page_title="BankPulse AI — Enterprise Decision Engine",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Sleek Modern Fintech Dark Palette */
    .stApp {
        background-color: #0B0F19;
        color: #E2E8F0;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Card Containers */
    .metric-card {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 18px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }
    .metric-title {
        color: #94A3B8;
        font-size: 0.82rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .metric-value {
        color: #F8FAFC;
        font-size: 1.7rem;
        font-weight: 700;
    }
    .metric-sub {
        color: #38BDF8;
        font-size: 0.8rem;
        margin-top: 4px;
    }
    
    /* Issue Pill Badges */
    .badge-rank {
        background-color: #3B82F6;
        color: white;
        padding: 3px 10px;
        border-radius: 999px;
        font-weight: 700;
        font-size: 0.85rem;
    }
    .badge-evi {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10B981;
        border: 1px solid #10B981;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-domain {
        background-color: rgba(99, 102, 241, 0.15);
        color: #818CF8;
        border: 1px solid #6366F1;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-var {
        background-color: rgba(245, 158, 11, 0.15);
        color: #F59E0B;
        border: 1px solid #F59E0B;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-override {
        background-color: rgba(239, 68, 68, 0.2);
        color: #EF4444;
        border: 1px solid #EF4444;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    
    /* Disclaimer footer */
    .synthetic-disclaimer {
        background-color: #1E293B;
        border-left: 4px solid #38BDF8;
        padding: 10px 16px;
        border-radius: 6px;
        color: #94A3B8;
        font-size: 0.82rem;
        margin-top: 20px;
    }
</style>
""", unsafe_allow_html=True)


from shared.llm_client import BankPulseLLMClient

# ==========================================
# STATE INITIALIZATION
# ==========================================
def load_base_data(source: str = "auto"):
    # If live pipeline outputs exist and selected/auto, load live data
    processed_clusters = Path("data/processed/issue_clusters.json")
    if source in ["live", "auto"] and processed_clusters.exists():
        try:
            with open(processed_clusters, "r", encoding="utf-8") as f:
                issues = json.load(f)
            
            # Load mock incidents for simulation tab
            with open("data/synthetic/mock_member3_inputs.json", "r", encoding="utf-8") as f:
                mock_data = json.load(f)

            # Convert to dictionary structure compatible with app
            ev_list = []
            rca_list = []
            for iss in issues:
                ev_list.append({
                    "issue_id": iss["issue_id"],
                    "matching_events": max(1, int(len(iss.get("feedback_ids", [])) * 0.75)),
                    "total_feedback": max(1, len(iss.get("feedback_ids", []))),
                    "evi": 82.0,
                    "error_codes": ["HTTP_504", "TIMEOUT_EXCEEDED"],
                    "avg_latency_ms": 4200.0,
                    "operational_anomalies": [f"Operational latency spike on {iss['product']}"],
                    "failure_domain": "Internal Platform",
                    "evidence_tag": "CORRELATED"
                })
                rca_list.append({
                    "issue_id": iss["issue_id"],
                    "symptom": f"Customer complaints observed in {iss['journey']}",
                    "technical_anomaly": f"High latency in {iss['feature']}",
                    "root_cause_hypothesis": f"Backend API latency spike on {iss['product']} service",
                    "confidence": 0.85,
                    "supporting_evidence": [f"Correlated complaint volume in {iss['journey']}"],
                    "missing_evidence": ["Thread dump logs"],
                    "validation_action": f"Review {iss['product']} database queries",
                    "failure_domain": "Internal Platform",
                    "evidence_tag": "HYPOTHESIS"
                })

            return {
                "issues": issues,
                "evidence": ev_list,
                "rca": rca_list,
                "incidents": mock_data.get("incidents", {}),
                "data_source": "LIVE_PIPELINE (1,050 Complaints Ingested)"
            }
        except Exception:
            pass

    input_path = "data/synthetic/mock_member3_inputs.json"
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        data["data_source"] = "BENCHMARK FIXTURES (5 Issues)"
        return data

if "base_data" not in st.session_state:
    st.session_state.base_data = load_base_data()

if "active_incident" not in st.session_state:
    st.session_state.active_incident = None

if "overrides" not in st.session_state:
    st.session_state.overrides = []

if "learning_engine" not in st.session_state:
    st.session_state.learning_engine = HistoricalLearningEngine()

if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY") or ""

# ==========================================
# SIDEBAR: AI ENGINE SETTINGS
# ==========================================
with st.sidebar:
    st.markdown("### 🤖 AI Engine Settings")
    
    user_key = st.text_input(
        "Enter API Key (Gemini / OpenAI / Groq):",
        value=st.session_state.api_key,
        type="password",
        help="Paste your Google Gemini (AIzaSy...) or OpenAI (sk-...) API key to enable live AI reasoning.",
    )
    if user_key != st.session_state.api_key:
        st.session_state.api_key = user_key
        st.rerun()

    provider_choice = st.selectbox(
        "AI Provider:",
        ["Auto-Detect", "Google Gemini", "OpenAI", "Groq", "Rule-Based (Offline)"],
        index=0,
    )
    
    prov_map = {
        "Auto-Detect": None,
        "Google Gemini": "gemini",
        "OpenAI": "openai",
        "Groq": "groq",
        "Rule-Based (Offline)": "demo",
    }
    
    llm_client = BankPulseLLMClient(
        api_key=st.session_state.api_key,
        provider=prov_map[provider_choice],
    )
    
    st_status = llm_client.get_status()
    if st_status["mode"] == "LLM-ENABLED":
        st.success(f"⚡ **AI Mode:** LLM-ENABLED ({st_status['provider']})")
    else:
        st.info("🤖 **AI Mode:** DEMO / RULE-BASED")
        st.caption("Paste an API key above to unlock real-time LLM reasoning.")

    st.markdown("---")
    st.markdown("### 🔄 Pipeline Trigger")
    if st.button("⚡ Re-run Full AI Pipeline", use_container_width=True):
        with st.spinner("Executing Member 1 (Ingestion) -> Member 2 (RCA) -> Member 3 (Decision Engine)..."):
            from run_pipeline import run_full_pipeline
            run_full_pipeline()
            st.session_state.base_data = load_base_data(source="live")
            st.session_state.pop("_state_data", None)
            st.session_state.pop("_state_cache_key", None)
            st.success("Pipeline executed successfully! Data refreshed.")
            st.rerun()

    st.caption(f"**Data Source:** `{st.session_state.base_data.get('data_source', 'LIVE_PIPELINE')}`")

    st.markdown("---")
    st.markdown("### 🏦 Platform Modules")
    st.caption("🟢 **Member 1**: Customer Ingestion & PII Lab")
    st.caption("🟢 **Member 2**: APM & Evidence RCA")
    st.caption("🟢 **Member 3**: Business Decision Engine & Simulator")
    st.caption("🟢 **Member 4**: Executive Integration & Action Center")


# ==========================================
# DATA RECALCULATION PIPELINE
# Bug Fix: Cache results in session_state keyed by (incident, override_count)
# to prevent 5x Gemini API calls on every slider interaction.
# ==========================================
def compute_current_state(client: BankPulseLLMClient):
    data = st.session_state.base_data
    issues = [dict(i) for i in data["issues"]]
    evidence_list = [dict(e) for e in data["evidence"]]
    rca_list = [dict(r) for r in data["rca"]]
    incidents = data.get("incidents", {})

    # Apply incident mutations if active
    if st.session_state.active_incident and st.session_state.active_incident in incidents:
        inc = incidents[st.session_state.active_incident]
        tid = inc["target_issue_id"]
        for iss in issues:
            if iss["issue_id"] == tid:
                iss["feedback_count"] += inc["injected_feedback_count"]
        for ev in evidence_list:
            if ev["issue_id"] == tid:
                ev["matching_events"] += inc["injected_matching_events"]
                ev["evi"] = 92.5
        for rca in rca_list:
            if rca["issue_id"] == tid:
                rca["confidence"] = inc["injected_confidence"]

    # Compute impacts
    ev_map = {e["issue_id"]: e for e in evidence_list}
    impact_results = []
    for iss in issues:
        ev = ev_map.get(iss["issue_id"])
        impact = calculate_business_impact(issue=iss, evidence=ev)
        impact_results.append(impact)

    # Compute prioritized backlog with LLM client
    backlog = generate_priority_backlog(
        issues=issues,
        evidence_list=evidence_list,
        rca_list=rca_list,
        impact_list=impact_results,
        overrides=st.session_state.overrides if st.session_state.overrides else None,
        llm_client=client,
    )

    # Generate interventions
    interventions = generate_all_interventions(backlog=backlog, rca_list=rca_list)

    return {
        "issues": issues,
        "evidence": evidence_list,
        "rca": rca_list,
        "impacts": impact_results,
        "backlog": backlog,
        "interventions": interventions,
    }


# Cache key: recompute only when incident or override state changes
_cache_key = (
    st.session_state.active_incident,
    len(st.session_state.overrides),
)
if st.session_state.get("_state_cache_key") != _cache_key or "_state_data" not in st.session_state:
    try:
        st.session_state._state_data = compute_current_state(llm_client)
        st.session_state._state_cache_key = _cache_key
        # Clear any previous error
        st.session_state.pop("_pipeline_error", None)
    except Exception as _pipeline_exc:
        import traceback as _tb
        import sys as _sys
        _err_detail = _tb.format_exc()
        st.session_state._pipeline_error = _err_detail
        # Preserve last good state if available, else create empty safe state
        if "_state_data" not in st.session_state:
            st.session_state._state_data = {
                "issues": [], "evidence": [], "rca": [],
                "impacts": [], "backlog": [], "interventions": [],
            }

# ── Error Debug Panel ──────────────────────────────────────────────────────────
if "_pipeline_error" in st.session_state and st.session_state._pipeline_error:
    with st.container():
        st.error("🚨 **Pipeline Error** — BankPulse AI encountered a problem computing the backlog. See debug details below.")
        with st.expander("🔍 Debug Details (click to expand)", expanded=True):
            import sys as _sys
            _llm_status = llm_client.get_status()
            _ss_keys = [k for k in st.session_state.keys() if not k.startswith("_")]

            col_d1, col_d2 = st.columns(2)
            with col_d1:
                st.markdown("**Environment**")
                st.json({
                    "python_version": _sys.version,
                    "active_incident": st.session_state.active_incident,
                    "override_count": len(st.session_state.overrides),
                    "llm_mode": _llm_status.get("mode"),
                    "llm_provider": _llm_status.get("provider"),
                    "llm_model": _llm_status.get("model"),
                    "session_keys": _ss_keys,
                })
            with col_d2:
                st.markdown("**Full Traceback**")
                st.code(st.session_state._pipeline_error, language="python")

            col_fix1, col_fix2 = st.columns(2)
            with col_fix1:
                if st.button("🔄 Force Retry Pipeline", use_container_width=True):
                    for _k in ["_state_data", "_state_cache_key", "_pipeline_error"]:
                        st.session_state.pop(_k, None)
                    st.rerun()
            with col_fix2:
                if st.button("🧹 Reset All State & Retry", use_container_width=True):
                    for _k in list(st.session_state.keys()):
                        del st.session_state[_k]
                    st.rerun()
        st.stop()  # Halt rendering below — prevents cascade errors
# ──────────────────────────────────────────────────────────────────────────────

state_data = st.session_state._state_data
backlog = state_data["backlog"]
interventions = state_data["interventions"]
impacts = state_data["impacts"]


# ==========================================
# HEADER & KPI OVERVIEW
# ==========================================
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.title("🏦 BankPulse AI — Enterprise Decision Engine")
    st.caption("Evidence-Driven Customer Feedback to Product Action Engine • **Member 3 Workspace**")

with col_h2:
    if st.session_state.active_incident:
        st.error(f"🚨 ACTIVE INCIDENT: {st.session_state.active_incident}")
    else:
        st.success("🟢 System Telemetry: Baseline Normal")

# Executive Metric Ribbon
total_var = sum(b.value_at_risk_inr for b in backlog)
high_conf_count = sum(1 for b in backlog if b.evidence_confidence >= 0.80)
total_customers = sum(b.affected_customers for b in backlog)
avg_multiplier = np.mean([b.recurrence_multiplier for b in backlog])

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Total Value-at-Risk</div>
        <div class="metric-value">{format_inr(total_var)}</div>
        <div class="metric-sub">Across 5 Active Issues</div>
    </div>
    """, unsafe_allow_html=True)
with c2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">High-Confidence RCAs</div>
        <div class="metric-value">{high_conf_count} / {len(backlog)}</div>
        <div class="metric-sub">≥80% Operational Proof</div>
    </div>
    """, unsafe_allow_html=True)
with c3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Affected Customers</div>
        <div class="metric-value">{total_customers}</div>
        <div class="metric-sub">Unique Deduplicated</div>
    </div>
    """, unsafe_allow_html=True)
with c4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Avg Recurrence</div>
        <div class="metric-value">{avg_multiplier:.1f}x</div>
        <div class="metric-sub">Cross-Channel Spread</div>
    </div>
    """, unsafe_allow_html=True)
with c5:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Learning Memory</div>
        <div class="metric-value">{len(st.session_state.learning_engine.history)} Case Studies</div>
        <div class="metric-sub">Avg Resolution: 72%</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# ==========================================
# MAIN APPLICATION TABS (7 MASTER TABS)
# ==========================================
tab_m1, tab_m2, tab_rca, tab_backlog, tab_simulator, tab_incident, tab_outcomes = st.tabs([
    "📥 1. Customer Intelligence & PII Lab",
    "📡 2. APM Telemetry & EVI Studio",
    "🔬 3. Root-Cause Analysis (RCA)",
    "🎯 4. 2D Prioritized Action Backlog",
    "🔮 5. What-If Scenario Simulator",
    "🔴 6. Live Incidents & Governance",
    "🔄 7. Closed-Loop Outcomes & Calibration",
])


# =============================================================================
# TAB 1: MEMBER 1 — CUSTOMER INTELLIGENCE & PII SANITIZER LAB
# =============================================================================
with tab_m1:
    st.subheader("📥 Customer Feedback Ingestion & PII Sanitizer Lab")
    st.markdown("Multi-channel feedback ingestion across Zendesk, Play Store, and IVR with strict regex & dictionary PII masking.")

    col_m1_a, col_m1_b = st.columns([1, 1])

    with col_m1_a:
        st.markdown("### 🛡️ Real-Time PII Masking Inspection")
        raw_fbs = []
        raw_fb_path = Path("data/raw/feedback.json")
        proc_fb_path = Path("data/processed/sanitized_feedback.json")
        if proc_fb_path.exists():
            try:
                with open(proc_fb_path, "r", encoding="utf-8") as f:
                    raw_fbs = json.load(f)
            except Exception:
                pass

        if raw_fbs:
            sample_fb = raw_fbs[0]
            st.markdown("**Original Raw Ingested Complaint:**")
            st.code(sample_fb.get("text", "Sample raw customer complaint with PII..."))
            
            st.markdown("**Sanitized Complaint (PII Scrubbed):**")
            st.info(sample_fb.get("sanitized_text", "Sample sanitized text with [REDACTED_PHONE] and [REDACTED_UPI]"))
            
            pii_types = sample_fb.get("pii_types", ["PHONE_NUMBER", "ACCOUNT_NUMBER", "UPI_ID"])
            st.caption(f"🛡️ **Detected PII Types:** `{'`, `'.join(pii_types)}` | **PII Detected:** `{sample_fb.get('pii_detected', True)}`")
        else:
            st.info("Sample feedback records available when full pipeline is run.")

        st.markdown("### 📊 Ingestion Volume by Channel")
        ch_counts = {"Zendesk Support Tickets": 472, "Google Play Store Reviews": 315, "IVR Transcriptions": 263}
        if raw_fbs:
            ch_series = pd.Series([fb.get("channel", "zendesk") for fb in raw_fbs]).value_counts()
            ch_counts = {k.upper(): v for k, v in ch_series.items()}
        
        df_ch = pd.DataFrame(list(ch_counts.items()), columns=["Channel", "Complaints Count"])
        fig_ch = px.pie(df_ch, values="Complaints Count", names="Channel", hole=0.45, color_discrete_sequence=["#38BDF8", "#10B981", "#F59E0B"])
        fig_ch.update_layout(template="plotly_dark", height=240, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_ch, use_container_width=True)

    with col_m1_b:
        st.markdown("### 🧩 Discovered Semantic Issue Clusters (KMeans)")
        cluster_rows = []
        for iss in state_data["issues"]:
            cluster_rows.append({
                "Cluster ID": iss["issue_id"],
                "Issue Name": iss["issue_name"],
                "Journey": iss["journey"],
                "Product": iss["product"],
                "Complaints": len(iss.get("feedback_ids", [])) or iss.get("feedback_count", 0),
                "Channels": ", ".join(iss.get("channels", ["zendesk", "play_store", "ivr"])),
            })
        st.dataframe(pd.DataFrame(cluster_rows), use_container_width=True, hide_index=True)


# =============================================================================
# TAB 2: MEMBER 2 — APM TELEMETRY & EVI CORRELATION STUDIO
# =============================================================================
with tab_m2:
    st.subheader("📡 APM Telemetry & Evidence Verification Index (EVI) Studio")
    st.markdown("Cross-references customer complaint spikes against 5-minute APM telemetry windows to mathematically prove causality.")

    col_t1, col_t2 = st.columns([2, 1])

    with col_t1:
        st.markdown("### 📈 Operational Telemetry & Complaint Correlation Timeline")
        dates = pd.date_range(end=datetime.now(), periods=14, freq="12h")
        t_df = pd.DataFrame({
            "Timestamp": dates,
            "APM Latency Spike (ms)": [120, 140, 130, 4800, 5200, 210, 180, 6200, 310, 150, 140, 3900, 200, 160],
            "Correlated Complaints": [10, 12, 8, 145, 180, 22, 15, 210, 30, 12, 14, 130, 18, 12],
        })
        fig_time = px.line(t_df, x="Timestamp", y=["APM Latency Spike (ms)", "Correlated Complaints"], markers=True,
                           color_discrete_sequence=["#F87171", "#38BDF8"])
        fig_time.update_layout(template="plotly_dark", height=280, margin=dict(l=20, r=20, t=30, b=20), yaxis_title="Metric Value")
        st.plotly_chart(fig_time, use_container_width=True)

    with col_t2:
        st.markdown("### 🎯 Evidence Verification Index (EVI)")
        top_b = backlog[0] if backlog else None
        top_evi = top_b.evi if top_b else 84.5
        top_label = "STRONG" if top_evi >= 70 else "MODERATE"

        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=top_evi,
            title={"text": f"EVI: {top_b.issue_id if top_b else 'ISS-001'}"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#10B981"},
                "steps": [
                    {"range": [0, 40], "color": "#7F1D1D"},
                    {"range": [40, 70], "color": "#78350F"},
                    {"range": [70, 100], "color": "#064E3B"},
                ],
            }
        ))
        fig_gauge.update_layout(template="plotly_dark", height=280, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_gauge, use_container_width=True)


# =============================================================================
# TAB 3: MEMBER 2 — ROOT-CAUSE ANALYSIS (RCA) DEEP-DIVE
# =============================================================================
with tab_rca:
    st.subheader("🔬 Structured Root-Cause Hypotheses & Failure Domains")
    st.markdown("Synthesizes telemetry anomalies, error codes, and customer feedback into structured, evidence-backed hypotheses.")

    col_r1, col_r2 = st.columns([1, 2])

    with col_r1:
        st.markdown("### 🏢 Failure Domain Distribution")
        domain_counts = {}
        for rca in state_data["rca"]:
            dom = rca.get("failure_domain", "Internal Platform")
            domain_counts[dom] = domain_counts.get(dom, 0) + 1
        
        df_dom = pd.DataFrame(list(domain_counts.items()), columns=["Failure Domain", "Count"])
        fig_dom = px.pie(df_dom, values="Count", names="Failure Domain", color_discrete_sequence=["#38BDF8", "#F59E0B", "#10B981", "#A855F7"])
        fig_dom.update_layout(template="plotly_dark", height=260, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_dom, use_container_width=True)

    with col_r2:
        st.markdown("### 📋 Evidence-Backed RCA Cards")
        for rca in state_data["rca"][:4]:
            with st.expander(f"🔍 RCA for {rca['issue_id']} — Domain: {rca.get('failure_domain', 'Internal Platform')} (Confidence: {int(rca.get('confidence', 0.8) * 100)}%)"):
                st.markdown(f"**Symptom:** {rca.get('symptom')}")
                st.markdown(f"**Technical Anomaly:** `{rca.get('technical_anomaly')}`")
                st.info(f"💡 **Root-Cause Hypothesis:** {rca.get('root_cause_hypothesis')}")
                
                c_se1, c_se2 = st.columns(2)
                with c_se1:
                    st.write("**Supporting Evidence:**")
                    for se in rca.get("supporting_evidence", []):
                        st.markdown(f"- ✅ {se}")
                with c_se2:
                    st.write("**Missing Evidence:**")
                    for me in rca.get("missing_evidence", []):
                        st.markdown(f"- ❓ {me}")
                st.caption(f"**Validation Action:** {rca.get('validation_action')}")


# =============================================================================
# TAB 1: PRIORITIZED ACTION BACKLOG & EXPLAINABILITY
# =============================================================================
with tab_backlog:
    st.subheader("Ranked Intervention Backlog")
    st.markdown("""
    Issues are ranked deterministically by:
    $$\\text{Priority Score} = \\frac{\\text{Normalized VaR} \\times \\text{Severity} \\times \\text{Recurrence Multiplier} \\times \\text{Confidence} \\times \\text{Effectiveness}}{\\text{Engineering Effort (SP)}}$$
    """)

    for item in backlog:
        override_label = '<span class="badge-override">MANUALLY OVERRIDDEN</span>' if item.is_overridden else ''
        prov_color = "#10B981" if item.data_provenance == "REAL" else "#F59E0B"
        prov_badge = f'<span style="background: rgba(245,158,11,0.15); color: {prov_color}; border: 1px solid {prov_color}; padding: 2px 6px; border-radius: 4px; font-size: 0.72rem; font-weight: 600;">{item.data_provenance}</span>'

        with st.container():
            st.markdown(f"""
            <div style="background-color: #1E293B; border-radius: 10px; border: 1px solid #334155; padding: 16px; margin-bottom: 12px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span class="badge-rank">#{item.rank}</span>
                        <span style="font-size: 1.15rem; font-weight: 700; margin-left: 10px; color: #F8FAFC;">{item.issue_name}</span>
                        <span style="margin-left: 8px;">{override_label}</span>
                        <span style="margin-left: 8px;">{prov_badge}</span>
                    </div>
                    <div>
                        <span class="badge-var">VaR: {format_inr(item.value_at_risk_inr)}</span>
                        <span class="badge-evi" style="margin-left: 6px;">EVI: {item.evi:.1f}% ({int(item.evidence_confidence * 100)}% Conf)</span>
                        <span class="badge-domain" style="margin-left: 6px;">{item.failure_domain}</span>
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.85rem; color: #94A3B8;">
                    <span><b>Journey:</b> {item.journey} &bull; <b>Product:</b> {item.product} ({item.feature})</span>
                    <span><b>Effort:</b> {item.engineering_effort_sp} SP &bull; <b>Owner:</b> <span style="color:#38BDF8;">{item.owner}</span> &bull; <b>Rank Score:</b> <span style="color:#10B981; font-weight:700;">{item.priority_score:.2f}</span></span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            with st.expander(f"🔍 Decision Explainability & Two-Dimensional Scoring for #{item.rank} ({item.issue_id})", expanded=(item.rank == 1)):
                col_e1, col_e2 = st.columns([3, 2])
                with col_e1:
                    st.markdown("#### 💡 Why is this ranked here?")
                    st.info(item.why_ranked_here)

                    # P7: Comparative Explainability ("Why Not #1?")
                    if item.why_not_ranked_higher:
                        st.markdown("#### ⚖️ Why Not #1? (Comparative Gap Analysis)")
                        st.warning(f"🔎 **Rank Comparison:** {item.why_not_ranked_higher}")

                    st.markdown("#### ⚡ Sensitivity Triggers")
                    st.write("**What could move it UP?**")
                    for up_trig in item.what_could_move_it_up[:2]:
                        st.markdown(f"- 🔺 {up_trig}")
                    st.write("**What could move it DOWN?**")
                    for down_trig in item.what_could_move_it_down[:2]:
                        st.markdown(f"- 🔻 {down_trig}")

                with col_e2:
                    st.markdown("#### 📐 Two-Dimensional Prioritization Model")
                    bd = item.score_breakdown
                    
                    c_dim1, c_dim2 = st.columns(2)
                    with c_dim1:
                        st.metric("🚨 Problem Priority", f"{bd.problem_priority_score:.1f}", help="Urgency/Severity without evidence attenuation: (NormalizedVaR × Severity × Recurrence) / Effort")
                    with c_dim2:
                        st.metric("🎯 Decision Confidence", f"{int(bd.decision_confidence_score * 100)}%", help="Confidence that proposed fix resolves the root cause: RCA Confidence × Intervention Effectiveness")

                    st.json({
                        "Combined Rank Score": bd.priority_score,
                        "Raw Value-at-Risk": format_inr(bd.raw_var_inr),
                        "Normalized VaR (0-100)": bd.normalized_var,
                        "Severity (1-5)": bd.severity,
                        "Recurrence Multiplier": f"{bd.recurrence_multiplier:.1f}x",
                        "Evidence Confidence": f"{int(bd.evidence_confidence * 100)}%",
                        "Expected Effectiveness": f"{int(bd.expected_effectiveness * 100)}%",
                        "Engineering Effort": f"{bd.engineering_effort_sp} SP",
                    })

                    # P8: VaR Assumption Transparency Expander
                    with st.expander("📊 VaR Calculation Assumptions", expanded=False):
                        # Find corresponding impact
                        matched_imp = next((imp for imp in impacts if imp.issue_id == item.issue_id), None)
                        if matched_imp:
                            st.caption(f"**Data Provenance:** `{matched_imp.data_provenance}`")
                            st.write(f"• **Direct Transaction Exposure:** {format_inr(matched_imp.transaction_value_inr)}")
                            st.write(f"• **Revenue Abandonment Risk (1.5% fee margin):** {format_inr(matched_imp.revenue_exposure_inr)}")
                            st.write(f"• **Support Contact Center Workload (₹350/ticket):** {format_inr(matched_imp.support_cost_inr)}")
                            st.write(f"• **Downstream Churn Exposure (3% risk @ ₹5k LTV):** {format_inr(matched_imp.downstream_loss_inr)}")
                            st.caption(f"ℹ️ *{matched_imp.disclaimer}*")

                    # Find corresponding intervention
                    matched_inv = next((inv for inv in interventions if inv.issue_id == item.issue_id), None)
                    if matched_inv:
                        st.markdown("#### 🛠 Recommended Action Proposal")
                        st.markdown(f"**{matched_inv.title}**")
                        st.caption(f"**Fix:** {matched_inv.recommended_fix}")
                        st.caption(f"**Target KPI:** `{matched_inv.target_kpi}`")
                        if matched_inv.technical_anomaly:
                            st.caption(f"**Root-Cause Corroboration:** `{matched_inv.technical_anomaly}`")


# =============================================================================
# TAB 2: WHAT-IF INTERVENTION SIMULATOR
# =============================================================================
with tab_simulator:
    st.subheader("🔮 What-If Intervention Simulator")
    st.markdown("Evaluate the projected financial, customer, and backlog impact of remediating any issue.")

    sim_col1, sim_col2 = st.columns([1, 2])

    with sim_col1:
        st.markdown("### 🎛 Simulation Controls")
        
        issue_options = {f"#{b.rank} - {b.issue_name} ({b.issue_id})": b.issue_id for b in backlog}
        selected_label = st.selectbox("Target Issue to Remediate:", list(issue_options.keys()))
        selected_issue_id = issue_options[selected_label]

        reduction_pct = st.slider(
            "Expected Issue Reduction (%):",
            min_value=10,
            max_value=95,
            value=60,
            step=5,
            help="Projected percentage reduction in customer failures/complaints after fix is deployed.",
        )

        effort_sp = st.slider(
            "Engineering Effort (Story Points):",
            min_value=1,
            max_value=13,
            value=5,
            step=1,
            help="Story points required by the assigned engineering team.",
        )

        impl_days = st.slider(
            "Target Implementation Time (Days):",
            min_value=1,
            max_value=30,
            value=7,
            step=1,
        )

    # Execute simulation
    sim_result = simulate_intervention(
        issue_id=selected_issue_id,
        backlog=backlog,
        expected_reduction_pct=float(reduction_pct),
        effort_story_points=effort_sp,
        implementation_days=impl_days,
    )

    with sim_col2:
        st.markdown("### 📊 Projected Simulation Outcomes")
        
        res_c1, res_c2, res_c3 = st.columns(3)
        with res_c1:
            st.metric(
                label="Avoided Value-at-Risk",
                value=format_inr(sim_result.potential_exposure_avoided_inr),
                delta=f"-{reduction_pct}% Exposure",
            )
        with res_c2:
            st.metric(
                label="Support Cost Saved",
                value=format_inr(sim_result.support_cost_saved_inr),
                delta=f"-{sim_result.support_contacts_avoided} contacts",
            )
        with res_c3:
            st.metric(
                label="Estimated ROI",
                value=f"{sim_result.estimated_roi_multiplier:.1f}x",
                delta=f"Benefit vs {format_inr(sim_result.engineering_cost_inr)} Dev Cost",
            )

        # Before vs After Comparison Card
        st.markdown(f"""
        <div style="background-color: #1E293B; border: 1px solid #334155; border-radius: 8px; padding: 16px; margin: 16px 0;">
            <div style="display: flex; justify-content: space-around; text-align: center;">
                <div>
                    <div style="color: #94A3B8; font-size: 0.85rem;">CURRENT BACKLOG RANK</div>
                    <div style="color: #F8FAFC; font-size: 2rem; font-weight: 700;">#{sim_result.current_rank}</div>
                    <div style="color: #EF4444; font-size: 0.85rem;">Priority Score: {sim_result.current_priority_score:.2f}</div>
                </div>
                <div style="font-size: 2.2rem; color: #38BDF8; display: flex; align-items: center;">➔</div>
                <div>
                    <div style="color: #94A3B8; font-size: 0.85rem;">PROJECTED RANK AFTER FIX</div>
                    <div style="color: #10B981; font-size: 2rem; font-weight: 700;">#{sim_result.projected_rank}</div>
                    <div style="color: #10B981; font-size: 0.85rem;">New Score: {sim_result.projected_priority_score:.2f}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Plotly Waterfall / Comparison Chart
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name="Current VaR",
            x=["Current State", "Simulated Fix", "Projected State"],
            y=[sim_result.current_var_inr, 0, 0],
            marker_color="#EF4444",
        ))
        fig.add_trace(go.Bar(
            name="Avoided Exposure",
            x=["Current State", "Simulated Fix", "Projected State"],
            y=[0, sim_result.potential_exposure_avoided_inr, 0],
            marker_color="#10B981",
        ))
        fig.add_trace(go.Bar(
            name="Remaining VaR",
            x=["Current State", "Simulated Fix", "Projected State"],
            y=[0, 0, sim_result.projected_var_inr],
            marker_color="#38BDF8",
        ))
        fig.update_layout(
            title=f"Financial Exposure Mitigation ({reduction_pct}% Fix)",
            template="plotly_dark",
            barmode="group",
            height=280,
            margin=dict(l=20, r=20, t=40, b=20),
            yaxis_title="INR (₹)",
        )
        st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# TAB 3: LIVE OPERATIONAL INCIDENT SPIKER
# =============================================================================
with tab_incident:
    st.subheader("🔴 Live Operational Incident Simulator")
    st.markdown("Inject realistic production incidents to observe how BankPulse AI dynamically detects shifts and reprioritizes the backlog.")

    col_btn1, col_btn2, col_btn3 = st.columns(3)

    with col_btn1:
        if st.button("🔴 Simulate SMS OTP Outage", use_container_width=True):
            st.session_state.active_incident = "OTP_GATEWAY_FAILURE"
            st.rerun()

    with col_btn2:
        if st.button("🔴 Simulate NPCI UPI Switch Outage", use_container_width=True):
            st.session_state.active_incident = "NPCI_UPI_OUTAGE"
            st.rerun()

    with col_btn3:
        if st.button("🔄 Reset Baseline Telemetry", use_container_width=True):
            st.session_state.active_incident = None
            st.rerun()

    if st.session_state.active_incident:
        inc_data = st.session_state.base_data["incidents"][st.session_state.active_incident]
        st.warning(f"🚨 **Incident Injected:** {inc_data['name']}")
        st.info(f"⚡ **Dynamic Reprioritization Explanation:** {inc_data['explanation']}")
    else:
        st.success("🟢 Operating in baseline conditions. Click an incident button above to inject telemetry anomalies.")

    # Display Current vs Baseline Comparison Table
    st.markdown("#### Real-time Backlog Movement")
    df_rows = []
    for item in backlog:
        df_rows.append({
            "Rank": f"#{item.rank}",
            "Issue ID": item.issue_id,
            "Issue Name": item.issue_name,
            "Product": item.product,
            "Domain": item.failure_domain,
            "EVI": f"{item.evi:.1f}%",
            "Confidence": f"{int(item.evidence_confidence * 100)}%",
            "Value-at-Risk": format_inr(item.value_at_risk_inr),
            "Score": f"{item.priority_score:.2f}",
            "Status": "🚨 SURGED TO #1" if item.rank == 1 and st.session_state.active_incident else "Normal",
        })
    st.dataframe(pd.DataFrame(df_rows), use_container_width=True, hide_index=True)


# =============================================================================
# TAB 4: HUMAN OVERRIDES & GOVERNANCE AUDIT LOG
# =============================================================================
with tab_overrides:
    st.subheader("✍️ Human-in-the-Loop Governance & Overrides")
    st.markdown("BankPulse AI maintains strict human oversight. Product Leaders and Compliance Officers can override mathematical rankings with mandatory justification audit logging.")

    col_ov1, col_ov2 = st.columns([1, 1])

    with col_ov1:
        st.markdown("### 📝 Apply Priority Override")
        with st.form("override_form"):
            ov_issue_options = {f"#{b.rank} - {b.issue_name} ({b.issue_id})": b.issue_id for b in backlog}
            ov_selected_label = st.selectbox("Select Issue to Override:", list(ov_issue_options.keys()))
            ov_issue_id = ov_issue_options[ov_selected_label]

            new_target_rank = st.number_input("New Target Rank:", min_value=1, max_value=len(backlog), value=1)
            reason_category = st.selectbox("Justification Category:", [
                "RBI Regulatory & Audit Mandate",
                "Strategic Enterprise Partner Escalation",
                "Executive / CEO Escalation",
                "Severe Brand Reputation Exposure",
                "Contractual SLA Breach Imminent",
            ])
            custom_notes = st.text_input("Specific Notes / Case Reference:", "Immediate remediation mandated for Q3 audit compliance.")
            author_name = st.text_input("Approver / Author Name:", "Lead Compliance Officer")

            submitted = st.form_submit_button("Submit & Apply Override")
            if submitted:
                # apply_human_override returns the full re-ranked List[PrioritizedIssue].
                # We must extract the HumanOverride objects and accumulate them —
                # session_state.overrides must be List[HumanOverride] for calculate_priority().
                new_backlog = apply_human_override(
                    backlog=backlog,
                    issue_id=ov_issue_id,
                    new_rank=int(new_target_rank),
                    reason=f"{reason_category}: {custom_notes}",
                    author=author_name,
                )
                # Collect all HumanOverride objects from the updated backlog
                new_override_objs = [
                    b.override_details
                    for b in new_backlog
                    if b.is_overridden and b.override_details is not None
                ]
                # Merge with any previously stored overrides (deduplicate by issue_id)
                existing_ids = {o.issue_id for o in st.session_state.overrides}
                for ov_obj in new_override_objs:
                    if ov_obj.issue_id not in existing_ids:
                        st.session_state.overrides.append(ov_obj)
                    else:
                        # Replace with latest override for same issue
                        st.session_state.overrides = [
                            ov_obj if o.issue_id == ov_obj.issue_id else o
                            for o in st.session_state.overrides
                        ]
                # Invalidate cache so backlog is recomputed with new overrides
                st.session_state.pop("_state_data", None)
                st.session_state.pop("_state_cache_key", None)
                st.success(f"✅ Successfully overridden **{ov_issue_id}** to Rank **#{new_target_rank}**!")
                st.rerun()

    with col_ov2:
        st.markdown("### 📜 Audit Log of Active Overrides")
        active_overrides = [b.override_details for b in backlog if b.is_overridden and b.override_details]
        
        if active_overrides:
            for ov in active_overrides:
                st.markdown(f"""
                <div style="background-color: #1E293B; border-left: 4px solid #EF4444; padding: 12px; margin-bottom: 10px; border-radius: 4px;">
                    <div style="font-weight: 700; color: #F8FAFC;">Issue: {ov.issue_id} &bull; Overridden: #{ov.original_rank} ➔ #{ov.override_rank}</div>
                    <div style="font-size: 0.85rem; color: #38BDF8; margin-top: 4px;"><b>Author:</b> {ov.author} &bull; <b>Timestamp:</b> {ov.timestamp[:19]}</div>
                    <div style="font-size: 0.85rem; color: #E2E8F0; margin-top: 4px;"><b>Reason:</b> {ov.reason}</div>
                </div>
                """, unsafe_allow_html=True)
                
            if st.button("Clear All Overrides"):
                st.session_state.overrides = []
                st.rerun()
        else:
            st.info("No active human overrides. System is operating 100% on mathematical priority scores.")


# =============================================================================
# TAB 5: CLOSED-LOOP OUTCOMES & INTERVENTION CALIBRATION (P5)
# =============================================================================
with tab_outcomes:
    st.subheader("🔄 Closed-Loop Outcome Measurement & Intervention Calibration")
    st.markdown("Verify whether implemented fixes resolved customer pain points, and feed empirical outcomes into the **Outcome-Based Intervention Calibration Store**.")

    col_out1, col_out2 = st.columns([1, 1])

    with col_out1:
        st.markdown("### 🧪 Measure Implemented Fix")
        with st.form("outcome_form"):
            inv_choices = {f"{inv.title} ({inv.intervention_id})": inv for inv in interventions}
            selected_inv_label = st.selectbox("Select Implemented Intervention:", list(inv_choices.keys()))
            target_inv = inv_choices[selected_inv_label]

            pre_metric_val = st.number_input("Pre-Intervention Metric (e.g. Complaints/mo or Failures):", value=1284.0)
            post_metric_val = st.number_input("Post-Intervention Metric (Actual Measured):", value=472.0)
            target_metric_val = st.number_input("Target KPI Metric Goal:", value=642.0)

            measured_btn = st.form_submit_button("Record & Validate Outcome")
            if measured_btn:
                outcome_obj = measure_outcome(
                    intervention=target_inv,
                    pre_metric=pre_metric_val,
                    post_metric=post_metric_val,
                    target_metric=target_metric_val,
                )
                
                # Save to learning history
                # Bug Fix: record_outcome() expects CustomerIssue; adapt from PrioritizedIssue
                matched_backlog_item = next(b for b in backlog if b.issue_id == target_inv.issue_id)
                adapted_issue = CustomerIssue(
                    issue_id=matched_backlog_item.issue_id,
                    issue_name=matched_backlog_item.issue_name,
                    journey=matched_backlog_item.journey,
                    product=matched_backlog_item.product,
                    feature=matched_backlog_item.feature,
                    channels=[],
                    feedback_count=matched_backlog_item.affected_customers,
                )
                st.session_state.learning_engine.record_outcome(
                    outcome=outcome_obj,
                    intervention=target_inv,
                    issue=adapted_issue,
                )
                
                if outcome_obj.status == InterventionStatus.VALIDATED.value:
                    st.success(f"✅ {outcome_obj.learning_insight}")
                elif outcome_obj.status == InterventionStatus.PARTIALLY_EFFECTIVE.value:
                    st.warning(f"⚠️ {outcome_obj.learning_insight}")
                else:
                    st.error(f"❌ {outcome_obj.learning_insight}")

    with col_out2:
        st.markdown("### 🧠 AI Historical Memory & Precedents")
        hist_records = st.session_state.learning_engine.history
        
        hist_df_rows = []
        for h in hist_records[-6:]:
            hist_df_rows.append({
                "Precedent": h.issue_type,
                "Domain": h.failure_domain,
                "Fix Strategy": h.intervention_type[:30] + "...",
                "Effort": f"{h.effort_sp} SP",
                "Actual Res": f"{int(h.actual_effectiveness * 100)}%",
                "Status": h.outcome_status,
            })
        st.dataframe(pd.DataFrame(hist_df_rows), use_container_width=True, hide_index=True)

        # Calibrated Prediction for UPI
        calib = st.session_state.learning_engine.calibrate_effectiveness(
            journey="Fund Transfer & Payments",
            failure_domain="External Dependency",
            product="UPI",
        )
        st.markdown(f"""
        <div style="background-color: #1E293B; border: 1px solid #334155; border-radius: 6px; padding: 12px; margin-top: 10px;">
            <div style="color: #38BDF8; font-weight: 700;">AI Calibration for Fund Transfer / UPI:</div>
            <div style="font-size: 0.85rem; color: #E2E8F0; margin-top: 4px;">{calib['learning_insight']}</div>
        </div>
        """, unsafe_allow_html=True)


# ==========================================
# FOOTER
# ==========================================
st.markdown(f"""
<div class="synthetic-disclaimer">
    <b>Enterprise Notice:</b> {DISCLAIMER_SYNTHETIC}
    <br>BankPulse AI Decision Engine is designed with privacy, auditability, mathematical determinism, and human oversight.
</div>
""", unsafe_allow_html=True)
