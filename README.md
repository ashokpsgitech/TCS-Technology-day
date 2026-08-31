# BankPulse AI — Evidence-Driven Customer Feedback to Product Action Engine
## Member 3: Business Decision Engine & Simulator

[![Tests](https://img.shields.io/badge/Tests-10%2F10%20Passing-brightgreen)](tests/test_member3.py)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App%20Live-FF4B4B)](app_decision.py)
[![AI](https://img.shields.io/badge/AI%20Reasoning-Google%20Gemini%203.6%20Flash-8E75B2)](shared/llm_client.py)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**BankPulse AI** transforms fragmented customer feedback into **evidence-backed root-cause hypotheses, quantified business impact, prioritized interventions, assigned actions, and measured outcomes**.

The central product question is:
> **“What should the business fix next — and why?”**

---

## 4-Member Team Architecture & Integration Flow

```text
                           BANKPULSE AI CLOSED-LOOP INTELLIGENCE
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         │                                    │                                    │
         ▼                                    ▼                                    ▼
    MEMBER 1                             MEMBER 2                             MEMBER 3
  Data & Issues                       RCA & Evidence                       Decision Engine
 ─────────────────                  ──────────────────                   ──────────────────
 • Multi-channel ingestion          • APM & Telemetry correlation        • Financial Value-at-Risk (VaR)
 • PII Sanitization                 • 5-minute time window matching      • 2D Prioritization Model
 • Semantic clustering              • Evidence Verification Index (EVI)  • Evidence-Aware Interventions
 • Journey & product mapping        • Structured RCA generation          • What-If Simulator & ROI
                                                                         • Outcome Calibration Loop
         │                                    │                                    │
         └────────────────────────────────────┼────────────────────────────────────┘
                                              │
                                              ▼
                                         MEMBER 4
                                  Product & Master UI
                               ──────────────────────────
                               • Executive Action Backlog
                               • What-If Scenario Modeler
                               • Incident Response Center
                               • Closed-Loop Verification
```

---

## Member 3 Core Capabilities & Modules

Member 3 implements the **Business Decision Engine**, providing deterministic mathematical models, financial calculations, intervention proposals, simulations, and closed-loop outcome calibration:

### 1. Recurrence Engine (`member3_decision/recurrence.py`)
- **Customer Deduplication**: Distinguishes single frustrated users from widespread systemic defects ($N_{\text{total}}$ vs $N_{\text{unique}}$).
- **Repeat Contact Rate**: $R_{\text{repeat}} = \frac{N_{\text{total}} - N_{\text{unique}}}{N_{\text{total}}}$.
- **Temporal Dynamics**: Calculates 7-day velocity ($V_{7d}$), 30-day baseline velocity ($V_{30d}$), and acceleration factor ($a = \frac{V_{7d}}{V_{30d}}$).
- **Cross-Channel Spread Multiplier**: Multi-channel amplification (Zendesk, Play Store, IVR).
- **Explicit Provenance**: Strictly marks output as `REAL` (derived from timestamped customer logs) or `ESTIMATED` (heuristics fallback).

### 2. Business Impact & Value-at-Risk (`member3_decision/impact.py`)
- **Multi-Dimensional Financial Model**:
  $$\text{Value-at-Risk (VaR)} = \text{Transaction Exposure} + \text{Revenue Abandonment Risk} + \text{Support Operational Cost} + \text{Downstream Churn Loss}$$
- **Constituent Calculations**:
  - *Direct Transaction Exposure*: Affected transaction volume $\times$ product ticket size.
  - *Revenue Abandonment Risk*: Exposed value $\times 1.5\%$ interchange fee margin $\times 40\%$ permanent abandonment factor.
  - *Support Contact Center Cost*: Complaint tickets $\times$ ₹350.00 blended support contact cost.
  - *Downstream Churn Exposure*: Affected customers $\times 3\%$ churn probability $\times$ ₹5,000 Customer LTV.
- **Transparency**: Every estimate carries a synthetic baseline notice and itemized financial breakdown.

### 3. Two-Dimensional Prioritization Engine (`member3_decision/prioritization.py`)
- **Canonical Deterministic Formula**:
  $$\text{Priority Score} = \frac{\text{Normalized VaR} \times \text{Severity} \times \text{Recurrence Multiplier} \times \text{Evidence Confidence} \times \text{Expected Effectiveness}}{\text{Engineering Effort (Story Points)}}$$
- **Two-Dimensional Separation**:
  - **🚨 Problem Priority Score**: $\frac{\text{Normalized VaR} \times \text{Severity} \times \text{Recurrence}}{\text{Engineering Effort}}$ *(measures inherent problem severity without evidence attenuation)*.
  - **🎯 Decision Confidence Score**: $\text{Evidence Confidence} \times \text{Expected Effectiveness}$ *(measures certainty that the fix will resolve the root cause)*.
- **Explainability**:
  - *"Why is this ranked here?"*: Executive justification generated via live LLM or rule-based fallback.
  - *"What could move it up/down?"*: Dynamic sensitivity triggers.
  - *"Why Not #1?"* **(P7 Comparative Gap Analysis)**: Explicitly explains the financial, recurrence, or effort gap separating non-top issues from the #1 ranked issue.
- **Human-in-the-Loop Governance**: Full override management with mandatory audit logging and reason tracking.

### 4. Evidence-Aware Interventions (`member3_decision/interventions.py`)
- Tailored BFSI remediation proposals (Idempotency handlers, asynchronous workers, multi-carrier telecom failovers, OCR document fallbacks).
- Incorporates full RCA context (`symptom`, `technical_anomaly`, `supporting_evidence`, `missing_evidence`).
- Story Point estimation and target KPI definition.

### 5. What-If Intervention Simulator (`member3_decision/simulation.py`)
- Evaluates projected outcomes before committing engineering resources.
- Calculates avoided VaR (₹), support contacts saved, new projected priority score, backlog rank shift, and financial ROI ($ROI = \frac{\text{Avoided VaR} + \text{Support Savings}}{\text{Story Points} \times ₹30,000}$).
- **Single Source of Truth**: Uses the identical canonical scoring formula from `prioritization.py`, guaranteeing zero formula drift.
- **Valid Severity Modeling**: Fixes reduce complaint volume and exposure while keeping severity constant unless explicitly altered.

### 6. Outcome-Based Intervention Calibration (`member3_decision/learning.py`)
- Historical precedent memory store.
- Matches incoming defects by Journey, Failure Domain, and Product.
- Calibrates expected future effectiveness using a **70% empirical historical outcome / 30% prior baseline blend**.

### 7. Closed-Loop Outcome Verification (`member3_decision/outcomes.py`)
- Tracks pre/post-intervention metric deltas.
- Classifies outcomes:
  - `VALIDATED` ($\ge 90\%$ of target KPI achieved)
  - `PARTIALLY EFFECTIVE` ($50\% - 89\%$ achieved)
  - `FAILED` ($< 50\%$ achieved $\to$ **triggers automated RCA reinvestigation flag**)

---

## AI Reasoning Layer (`shared/llm_client.py`)

BankPulse AI includes a unified LLM layer supporting:
- **Google Gemini** (`gemini-3.6-flash` / `gemini-3.7-flash`) via direct REST integration.
- **OpenAI** (`gpt-4o` / `gpt-4o-mini`).
- **Groq** (`llama-3.3-70b`).
- **Offline / Deterministic Rule-Based Fallback**: Ensures 100% functionality even with no API key or when offline.

---

## Master Enterprise Web Application (`app.py`)

Run the full 4-member integrated enterprise platform:
```bash
python -m streamlit run app.py
```

### Master Dashboard 7-Tab Overview

| Tab | Platform Module | Interactive Capabilities |
|---|---|---|
| 📥 **1. Customer Intelligence & PII Lab** | Member 1 | Live Raw vs Sanitized complaint inspection (`[REDACTED_PHONE]`, `[REDACTED_UPI]`), channel breakdown charts, and KMeans cluster discovery table. |
| 📡 **2. APM Telemetry & EVI Studio** | Member 2 | Operational telemetry timeline overlaying complaint surges on APM latency/error spikes, with real-time Evidence Verification Index (EVI %) gauge. |
| 🔬 **3. Root-Cause Analysis (RCA)** | Member 2 | Failure domain distribution and structured RCA cards with supporting vs missing evidence and validation actions. |
| 🎯 **4. 2D Prioritized Action Backlog** | Member 3 | 2D Scatter Matrix (`Problem Priority` vs `Decision Confidence`), VaR transparency cards, "Why Not #1?" gap analysis, and sensitivity triggers. |
| 🔮 **5. What-If Scenario Simulator** | Member 3 | Interactive sliders for Defect Reduction %, Story Points, and Implementation Days with real-time ROI waterfall charts. |
| 🔴 **6. Live Incidents & Governance** | Members 2 & 3 | Inject synthetic outages (🔴 SMS OTP Outage, 🔴 NPCI Switch Failure) to observe real-time re-ranking, plus human override audit logging. |
| 🔄 **7. Closed-Loop Outcomes & Calibration** | Member 3 | Record pre/post metrics, validate against target KPIs, and feed empirical outcomes into the Historical Calibration Memory Store. |


---

## Directory Structure

```text
.
├── .gitignore
├── requirements.txt
├── README.md
├── app_decision.py                  # Full interactive Streamlit application
├── demo_member3.py                  # Standalone interactive CLI pipeline demo
│
├── shared/                          # Shared cross-member contracts
│   ├── __init__.py
│   ├── constants.py                 # Enums, failure domains, default costs
│   ├── schemas.py                   # Pydantic schemas (v2.0 Hardened)
│   └── llm_client.py                # Gemini/OpenAI/Groq unified LLM client
│
├── member3_decision/                # Member 3 Core Decision Engine
│   ├── __init__.py
│   ├── recurrence.py                # Multi-channel deduplication & velocity
│   ├── impact.py                    # Multi-component financial VaR engine
│   ├── prioritization.py            # 2D priority scoring & explainability
│   ├── interventions.py             # Evidence-aware remediation proposals
│   ├── simulation.py                # What-If simulator & ROI calculator
│   ├── learning.py                  # Outcome-based calibration memory engine
│   ├── outcomes.py                  # Closed-loop outcome measurement
│   └── deliverables.py              # Export 5 JSON deliverables for Member 4
│
├── data/
│   ├── synthetic/
│   │   └── mock_member3_inputs.json # Mock input fixture (5 Banking Issues)
│   └── deliverables/                # Member 4 Export Deliverables
│       ├── impact_results.json
│       ├── prioritized_backlog.json
│       ├── interventions.json
│       ├── simulation_results.json
│       └── outcomes.json
│
└── tests/
    ├── __init__.py
    └── test_member3.py              # Comprehensive pytest suite (10/10 passing)
```

---

## Quickstart & Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment (Optional for Live Gemini AI)
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
*(If omitted, BankPulse AI runs automatically in high-fidelity deterministic rule-based mode).*

### 3. Run Full Test Suite (25 Tests)
```bash
python -m pytest tests/ -v
```

### 4. Launch Master Enterprise Dashboard (All 4 Members)
```bash
python -m streamlit run app.py
```

### 5. Execute Full Intelligence Pipeline
```bash
python run_pipeline.py
```

### 6. Run Decision Engine Standalone Tool (Member 3)
```bash
python -m streamlit run app_decision.py
```

---

## Integration Contracts (Schemas v2.0)

| Upstream / Downstream | Interface Contract | Key Fields |
|---|---|---|
| **Member 1 $\to$ Member 3** | `CustomerIssue` | `issue_id`, `issue_name`, `journey`, `product`, `feature`, `feedback_count`, `channels` |
| **Member 2 $\to$ Member 3** | `EvidenceResult` & `RCAResult` | `matching_events`, `evi`, `error_codes`, `confidence`, `root_cause_hypothesis`, `failure_domain`, `supporting_evidence` |
| **Member 3 $\to$ Member 4** | `ImpactAssessment` | `value_at_risk_inr`, `severity`, `customer_impact_score`, `data_provenance` |
| **Member 3 $\to$ Member 4** | `PrioritizedIssue` | `rank`, `priority_score`, `problem_priority_score`, `decision_confidence_score`, `why_ranked_here`, `why_not_ranked_higher` |
| **Member 3 $\to$ Member 4** | `Intervention` | `intervention_id`, `title`, `recommended_fix`, `owner`, `target_kpi`, `expected_effectiveness` |
| **Member 3 $\to$ Member 4** | `SimulationResult` | `projected_rank`, `potential_exposure_avoided_inr`, `estimated_roi_multiplier` |
| **Member 3 $\to$ Member 4** | `Outcome` | `improvement_pct`, `target_achievement_pct`, `status`, `requires_rca_reinvestigation` |

