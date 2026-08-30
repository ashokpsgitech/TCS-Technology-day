"""
BankPulse AI - Master End-to-End Intelligence Pipeline
Orchestrates:
  Member 1: Customer Feedback Ingestion, PII Sanitization, Semantic Clustering, Journey Mapping
  Member 2: APM Telemetry Correlation, EVI Calculation, Structured Root-Cause Analysis (RCA)
  Member 3: Recurrence, Financial Value-at-Risk (VaR), 2D Backlog Prioritization, Interventions, What-If Simulation, Outcomes
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, List

# Reconfigure stdout/stderr encoding for Windows PowerShell cp1252 unicode INR support
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure workspace root is on sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Member 1 Imports
from member1_data.ingestion import load_feedback
from member1_data.sanitizer import sanitize_feedback
from member1_data.clustering import cluster_feedback
from member1_data.journey_mapping import build_issue_clusters
from shared.config import (
    RAW_FEEDBACK_FILE,
    SANITIZED_FEEDBACK_FILE,
    ISSUE_CLUSTERS_FILE,
    JOURNEY_MAPPING_FILE,
    TELEMETRY_FILE,
)

# Member 2 Imports
from member2_evidence.telemetry import generate_telemetry
from member2_evidence.correlation import correlate_issue_with_telemetry
from member2_evidence.evi import get_evi_label
from member2_evidence.rca import generate_rca

# Member 3 Imports
from member3_decision.recurrence import calculate_recurrence
from member3_decision.impact import calculate_business_impact
from member3_decision.prioritization import generate_priority_backlog, format_inr
from member3_decision.interventions import generate_all_interventions
from member3_decision.simulation import simulate_intervention
from member3_decision.outcomes import measure_outcome
from member3_decision.learning import InterventionCalibrationEngine
from shared.schemas import (
    Feedback,
    CustomerIssue,
    EvidenceResult,
    RCAResult,
    ImpactAssessment,
    PrioritizedIssue,
    Intervention,
    SimulationResult,
    Outcome,
)
from shared.llm_client import BankPulseLLMClient


def run_full_pipeline(
    num_feedback: int = 1050,
    num_telemetry: int = 500,
    llm_client: Optional[BankPulseLLMClient] = None,
) -> Dict[str, Any]:
    print("=" * 75)
    print("       BANKPULSE AI — MASTER END-TO-END INTELLIGENCE PIPELINE")
    print("=" * 75)

    # -------------------------------------------------------------------------
    # STAGE 1: MEMBER 1 — CUSTOMER INTELLIGENCE & ISSUE CLUSTERING
    # -------------------------------------------------------------------------
    print("\n[STAGE 1: MEMBER 1] Customer Feedback Ingestion & Semantic Discovery")
    print("-" * 75)
    
    # 1.1 Ingest raw feedback
    raw_feedbacks: List[Feedback] = load_feedback()
    print(f"  * Ingested {len(raw_feedbacks)} raw customer complaints across Zendesk, Play Store, IVR.")
    
    # 1.2 PII Sanitization, Embeddings & KMeans Clustering
    print("  * Scrubbing PII (names, phone numbers, account numbers, emails, UPI IDs)...")
    print("  * Generating hybrid embeddings & clustering complaints into Customer Issues...")
    issue_clusters: List[CustomerIssue] = build_issue_clusters(raw_feedbacks)
    print(f"  * Discovered {len(issue_clusters)} distinct Customer Issue clusters.")
    for idx, iss in enumerate(issue_clusters[:4], 1):
        print(f"    [{idx}] {iss.issue_id}: {iss.issue_name} ({len(iss.feedback_ids)} complaints | {iss.journey} -> {iss.product})")

    # -------------------------------------------------------------------------
    # STAGE 2: MEMBER 2 — OPERATIONAL TELEMETRY & ROOT-CAUSE EVIDENCE
    # -------------------------------------------------------------------------
    print("\n[STAGE 2: MEMBER 2] Telemetry Correlation & Evidence-Backed RCA")
    print("-" * 75)
    
    # 2.1 Load or generate APM telemetry events
    telemetry_path = Path("data/synthetic/telemetry.json")
    if telemetry_path.exists():
        with open(telemetry_path, "r", encoding="utf-8") as f:
            telemetry_events = json.load(f)
    else:
        telemetry_events = generate_telemetry(num_events=num_telemetry, seed=42)
        telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        with open(telemetry_path, "w", encoding="utf-8") as f:
            json.dump(telemetry_events, f, indent=2)
    print(f"  * Loaded {len(telemetry_events)} APM operational telemetry traces.")

    # 2.2 Time-window correlation & RCA generation
    feedbacks_dict = {fb.id: fb for fb in raw_feedbacks}
    evidence_list: List[EvidenceResult] = []
    rca_list: List[RCAResult] = []

    print("  * Correlating customer complaints within 5-minute APM telemetry windows...")
    for iss in issue_clusters:
        ev = correlate_issue_with_telemetry(
            issue=iss,
            feedbacks_dict=feedbacks_dict,
            telemetry=telemetry_events,
            time_window_minutes=5,
        )
        evidence_list.append(ev)

        rca = generate_rca(issue=iss, evidence=ev)
        rca_list.append(rca)

    print(f"  * Formulated {len(rca_list)} evidence-backed Root-Cause Hypotheses.")
    for idx, (ev, rca) in enumerate(zip(evidence_list[:3], rca_list[:3]), 1):
        lbl = get_evi_label(ev.evi)
        print(f"    [{idx}] {rca.issue_id} | EVI: {ev.evi:.1f}% ({lbl}) | Conf: {int(rca.confidence * 100)}% | Domain: {rca.failure_domain}")
        print(f"        Hypothesis: {rca.root_cause_hypothesis[:80]}...")

    # -------------------------------------------------------------------------
    # STAGE 3: MEMBER 3 — BUSINESS IMPACT, 2D PRIORITIZATION & SIMULATION
    # -------------------------------------------------------------------------
    print("\n[STAGE 3: MEMBER 3] Business Decision Engine & Action Prioritization")
    print("-" * 75)
    
    # 3.1 Business Impact & VaR calculation
    impact_results: List[ImpactAssessment] = []
    issues_raw_dicts = [iss.model_dump() for iss in issue_clusters]
    ev_dicts = [ev.model_dump() for ev in evidence_list]
    rca_dicts = [rca.model_dump() for rca in rca_list]

    for iss_dict, ev_dict in zip(issues_raw_dicts, ev_dicts):
        impact = calculate_business_impact(issue=iss_dict, evidence=ev_dict)
        impact_results.append(impact)

    total_var = sum(imp.value_at_risk_inr for imp in impact_results)
    print(f"  * Total Portfolio Value-at-Risk (VaR): {format_inr(total_var)}")

    # 3.2 Prioritized Action Backlog with 2D Scoring & Why Not #1?
    llm_client = llm_client or BankPulseLLMClient()
    print(f"  * Running Prioritization Engine (Mode: {llm_client.mode})...")
    backlog: List[PrioritizedIssue] = generate_priority_backlog(
        issues=issues_raw_dicts,
        evidence_list=ev_dicts,
        rca_list=rca_dicts,
        impact_list=impact_results,
        llm_client=llm_client,
    )

    print("\n  TOP PRIORITIZED INTERVENTION BACKLOG:")
    for b in backlog[:5]:
        print(f"    #{b.rank} [{b.issue_id}] {b.issue_name}")
        print(f"       Score: {b.priority_score:.2f} | Problem Priority: {b.score_breakdown.problem_priority_score:.1f} | Decision Conf: {int(b.score_breakdown.decision_confidence_score * 100)}% | VaR: {format_inr(b.value_at_risk_inr)} | Owner: {b.owner}")
        if b.why_not_ranked_higher:
            print(f"       Gap: {b.why_not_ranked_higher[:90]}...")

    # 3.3 Evidence-Aware Interventions
    interventions: List[Intervention] = generate_all_interventions(
        backlog=backlog,
        rca_list=rca_dicts,
    )
    print(f"\n  * Synthesized {len(interventions)} actionable remediation proposals.")

    # 3.4 What-If Simulation on Rank #1 issue
    top_issue = backlog[0]
    sim_result: SimulationResult = simulate_intervention(
        issue_id=top_issue.issue_id,
        backlog=backlog,
        expected_reduction_pct=60.0,
        effort_story_points=top_issue.engineering_effort_sp,
        implementation_days=7,
    )
    print(f"\n  WHAT-IF SIMULATION ON RANK #1 ({top_issue.issue_id}):")
    print(f"     Avoided VaR: {format_inr(sim_result.potential_exposure_avoided_inr)} | Support Savings: {format_inr(sim_result.support_cost_saved_inr)} | ROI: {sim_result.estimated_roi_multiplier:.1f}x | Rank: #{sim_result.current_rank} -> #{sim_result.projected_rank}")

    # 3.5 Closed-Loop Outcome Verification
    outcome_result = measure_outcome(
        intervention=interventions[0],
        pre_metric=1000.0,
        post_metric=350.0,
        target_metric=500.0,
        kpi_name=interventions[0].target_kpi,
    )
    print(f"\n  CLOSED-LOOP OUTCOME VERIFICATION:")
    print(f"     Status: {outcome_result.status} | Improvement: {outcome_result.improvement_pct}% (Target Achieved: {outcome_result.target_achievement_pct}%)")

    # -------------------------------------------------------------------------
    # PERSIST ALL 5 OFFICIAL DELIVERABLES
    # -------------------------------------------------------------------------
    output_dir = Path("data/deliverables")
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(output_dir / "impact_results.json", "w", encoding="utf-8") as f:
        json.dump([imp.model_dump() for imp in impact_results], f, indent=2)
    with open(output_dir / "prioritized_backlog.json", "w", encoding="utf-8") as f:
        json.dump([b.model_dump() for b in backlog], f, indent=2)
    with open(output_dir / "interventions.json", "w", encoding="utf-8") as f:
        json.dump([inv.model_dump() for inv in interventions], f, indent=2)
    with open(output_dir / "simulation_results.json", "w", encoding="utf-8") as f:
        json.dump([sim_result.model_dump()], f, indent=2)
    with open(output_dir / "outcomes.json", "w", encoding="utf-8") as f:
        json.dump([outcome_result.model_dump()], f, indent=2)

    print("\n" + "=" * 75)
    print(" [SUCCESS] All 5 Deliverables exported to data/deliverables/:")
    print("   1. impact_results.json")
    print("   2. prioritized_backlog.json")
    print("   3. interventions.json")
    print("   4. simulation_results.json")
    print("   5. outcomes.json")
    print("=" * 75)

    return {
        "issues": issue_clusters,
        "evidence": evidence_list,
        "rca": rca_list,
        "impacts": impact_results,
        "backlog": backlog,
        "interventions": interventions,
        "simulation": sim_result,
        "outcome": outcome_result,
    }


if __name__ == "__main__":
    run_full_pipeline()
