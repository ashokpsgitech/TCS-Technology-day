# BankPulse AI — Evidence-Driven Customer Feedback to Product Action Engine
## Member 3: Business Decision Engine

**BankPulse AI** transforms fragmented customer feedback into **evidence-backed root-cause hypotheses, quantified business impact, prioritized interventions, assigned actions, and measured outcomes**.

The central product question is:
> **“What should the business fix next — and why?”**

---

## 4-Member Team Architecture

```text
                           BANKPULSE AI
                                 │
                ┌────────────────┼────────────────┐
                │                │                │
                ▼                ▼                ▼
         MEMBER 1            MEMBER 2          MEMBER 3
      Data & Issues       RCA & Evidence     Decision Engine
                │                │                │
                └────────────────┼────────────────┘
                                 │
                                 ▼
                            MEMBER 4
                      Product & Integration
                                 │
                                 ▼
                       Streamlit Application
```

---

## Member 3 Responsibilities & Components

Member 3 owns the **Business Decision Engine**, providing the mathematical logic, financial models, intervention proposals, simulations, and closed-loop learning:

1. **Recurrence Engine (`member3_decision/recurrence.py`)**:
   - Deduplicates unique customers ($N_{total}$ vs $N_{unique}$).
   - Repeat contact rate: $R_{repeat} = \frac{N_{total} - N_{unique}}{N_{total}}$.
   - 7-day velocity, 30-day baseline velocity, and acceleration factor ($a = \frac{V_{7d}}{V_{30d}}$).
   - Cross-channel spread multiplier.
   - Composite bounded recurrence multiplier (1.0x to 3.0x).

2. **Business Impact & Value-at-Risk (`member3_decision/impact.py`)**:
   - Financial Impact: Transaction Exposure (₹) + Revenue Abandonment Exposure (₹) + Support Operational Cost (₹) + Downstream Churn Loss (₹).
   - Total **Value-at-Risk (VaR)** in ₹ INR.
   - Customer Impact Score (0 to 100) & Severity (1 to 5).
   - Operational Workload Score (0 to 100).
   - Transparent synthetic disclaimer tags on all estimates.

3. **Prioritization & Explainability Engine (`member3_decision/prioritization.py`)**:
   - Mathematical formula:
     $$\text{Priority Score} = \frac{\text{Normalized VaR} \times \text{Severity} \times \text{Recurrence Multiplier} \times \text{Evidence Confidence} \times \text{Expected Effectiveness}}{\text{Engineering Effort (Story Points)}}$$
   - Deterministic execution in Python (zero LLM calculation hallucinations).
   - Natural language explainability generator (*"Why is this #1?"*, *"What moves it up/down?"*).
   - Human-in-the-loop priority override support with audit logging.

4. **Intervention Recommendation Engine (`member3_decision/interventions.py`)**:
   - Domain-to-owner assignment (Mobile Product, Core Payments, Platform Eng, DevOps/SRE, CX Ops).
   - Story point effort estimation and KPI target definitions.
   - Status lifecycle management (`NOT STARTED` $\to$ `VALIDATED` / `FAILED`).

5. **What-If Intervention Simulator (`member3_decision/simulation.py`)**:
   - Simulates hypothetical fix scenarios (reduction %, effort, time).
   - Calculates avoided VaR (₹), support contacts saved, projected new priority score, backlog ranking shift, and ROI.

6. **AI Learning Loop (`member3_decision/learning.py`)**:
   - Maintains memory store of historical interventions.
   - Matches incoming issues against past precedents and calibrates future effectiveness.

7. **Closed-Loop Outcome Measurement (`member3_decision/outcomes.py`)**:
   - Pre/post KPI delta tracking.
   - Automatic classification: `VALIDATED` ($\ge 90\%$), `PARTIALLY EFFECTIVE` ($50-89\%$), `FAILED` ($< 50\%$).
   - Triggers RCA reinvestigation flags when fixes underperform.

---

## Directory Structure

```text
.
├── .gitignore
├── requirements.txt
├── README.md
├── demo_member3.py                  # Standalone CLI interactive demo
│
├── shared/                          # Shared contracts across all 4 members
│   ├── __init__.py
│   ├── constants.py                 # Enums, failure domains, default costs
│   └── schemas.py                   # Pydantic data schemas
│
├── member3_decision/                # Member 3 Core Modules
│   ├── __init__.py
│   ├── recurrence.py                # Recurrence & velocity engine
│   ├── impact.py                    # Financial impact & VaR engine
│   ├── prioritization.py            # Prioritization & explainability
│   ├── interventions.py             # Actionable proposal generator
│   ├── simulation.py                # What-If simulator
│   ├── learning.py                  # AI learning loop & memory store
│   ├── outcomes.py                  # Closed-loop outcome measurement
│   └── deliverables.py              # Export JSONs for Member 4
│
├── data/
│   ├── synthetic/
│   │   └── mock_member3_inputs.json # Test input fixture (Issues, Evidence, RCA)
│   └── deliverables/                # Generated output JSONs for Member 4
│       ├── impact_results.json
│       ├── prioritized_backlog.json
│       ├── interventions.json
│       ├── simulation_results.json
│       └── outcomes.json
│
└── tests/
    ├── __init__.py
    └── test_member3.py              # Unit tests for Member 3
```

---

## Setup & Running Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Test Suite
```bash
pytest tests/test_member3.py -v
```

### 3. Run Standalone Member 3 Interactive Demo
```bash
python demo_member3.py
```

### 4. Generate Output Deliverables for Member 4
```bash
python member3_decision/deliverables.py
```

---

## Integration Contracts with Other Members

- **Input from Member 1 (Data & Clustering)**: List of `CustomerIssue` objects containing `issue_id`, `issue_name`, `journey`, `product`, `feedback_count`, `channels`.
- **Input from Member 2 (Evidence & RCA)**: `EvidenceResult` (matching events, EVI, error codes) and `RCAResult` (confidence, root-cause hypothesis, failure domain).
- **Output to Member 4 (Product & Integration)**:
  - `impact_results.json` / `ImpactAssessment`
  - `prioritized_backlog.json` / `PrioritizedIssue`
  - `interventions.json` / `Intervention`
  - `simulation_results.json` / `SimulationResult`
  - `outcomes.json` / `Outcome`
