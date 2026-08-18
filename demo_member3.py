"""
BankPulse AI - Member 3 (Business Decision Engine) Interactive CLI Demo
Demonstrates the full end-to-end decision lifecycle:
Impact Assessment -> Prioritization -> Explainability -> What-If Simulation -> Dynamic Incident Re-ranking -> Outcome Measurement -> AI Learning Loop.
"""

import sys
import os
import json
import time
from typing import Dict, Any, List

# Ensure root directory is on pythonpath
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

# Ensure UTF-8 encoding on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from shared.schemas import ImpactAssessment, PrioritizedIssue, Intervention, SimulationResult, Outcome
from shared.constants import DISCLAIMER_SYNTHETIC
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
from member3_decision.deliverables import generate_all_deliverables


def print_banner(title: str, character: str = "="):
    line = character * 78
    print(f"\n{line}")
    print(f"  {title.upper()}")
    print(f"{line}")


def print_table(headers: List[str], rows: List[List[Any]]):
    """Simple terminal table formatter."""
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val)))
            
    header_str = " | ".join(f"{h:<{col_widths[i]}}" for i, h in enumerate(headers))
    sep_str = "-+-".join("-" * col_widths[i] for i in range(len(headers)))
    print(f"\n{header_str}")
    print(sep_str)
    for row in rows:
        row_str = " | ".join(f"{str(val):<{col_widths[i]}}" for i, val in enumerate(row))
        print(row_str)
    print()


def run_demo():
    print_banner("BankPulse AI — Business Decision Engine (Member 3 Demo)", "=")
    print("Core Mission: Transform fragmented customer feedback and operational evidence")
    print("into quantified financial impact, mathematical priority rankings, actionable proposals,")
    print("what-if simulations, dynamic re-ranking, and closed-loop outcome learning.\n")

    input_file = "data/synthetic/mock_member3_inputs.json"
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    issues = data["issues"]
    evidence_list = data["evidence"]
    rca_list = data["rca"]
    incidents = data["incidents"]

    # =========================================================================
    # STEP 1: QUANTIFIED BUSINESS IMPACT & VALUE-AT-RISK
    # =========================================================================
    print_banner("Step 1: Quantifying Business Impact & Value-at-Risk (VaR)", "-")
    print(f"Ingested {len(issues)} customer issues from Member 1 & correlated telemetry from Member 2.")
    print(f"Notice: All estimates include explicit disclaimer: '{DISCLAIMER_SYNTHETIC}'\n")

    ev_map = {e["issue_id"]: e for e in evidence_list}
    impact_results: List[ImpactAssessment] = []
    impact_map: Dict[str, ImpactAssessment] = {}

    impact_table_rows = []
    for iss in issues:
        iid = iss["issue_id"]
        ev = ev_map.get(iid)
        impact = calculate_business_impact(issue=iss, evidence=ev)
        impact_results.append(impact)
        impact_map[iid] = impact

        impact_table_rows.append([
            iid,
            iss["issue_name"][:35] + "..." if len(iss["issue_name"]) > 35 else iss["issue_name"],
            f"{impact.affected_customers} cust",
            f"{impact.recurrence_multiplier:.1f}x",
            format_inr(impact.transaction_value_inr),
            format_inr(impact.support_cost_inr),
            format_inr(impact.value_at_risk_inr),
            f"{impact.severity}/5",
        ])

    print_table(
        ["Issue ID", "Issue Name", "Customers", "Recurrence", "Txn Exposure", "Support Cost", "Total VaR", "Severity"],
        impact_table_rows,
    )

    # =========================================================================
    # STEP 2: DETERMINISTIC MATHEMATICAL PRIORITIZATION & EXPLAINABILITY
    # =========================================================================
    print_banner("Step 2: Prioritization Engine & Human-Readable Explainability", "-")
    print("Formula:")
    print("  Priority Score = (Normalized VaR × Severity × Recurrence Multiplier × Confidence × Effectiveness) / Effort SP\n")

    backlog = generate_priority_backlog(
        issues=issues,
        evidence_list=evidence_list,
        rca_list=rca_list,
        impact_list=impact_results,
    )

    backlog_table_rows = []
    for item in backlog:
        backlog_table_rows.append([
            f"#{item.rank}",
            item.issue_id,
            item.product,
            item.failure_domain,
            f"{item.evi:.1f}%",
            f"{int(item.evidence_confidence * 100)}%",
            format_inr(item.value_at_risk_inr),
            f"{item.engineering_effort_sp} SP",
            f"{item.priority_score:.2f}",
            item.owner,
        ])

    print_table(
        ["Rank", "Issue ID", "Product", "Domain", "EVI", "Confidence", "Value-at-Risk", "Effort", "Score", "Assigned Owner"],
        backlog_table_rows,
    )

    top_issue = backlog[0]
    print(f"🔍 [EXPLAINABILITY AUDIT FOR RANK #{top_issue.rank} - {top_issue.issue_id} ({top_issue.issue_name})]:")
    print(f"  » Why is this #{top_issue.rank}?:")
    print(f"    {top_issue.why_ranked_here}\n")
    print(f"  » What could move it UP?:")
    for up_reason in top_issue.what_could_move_it_up[:2]:
        print(f"    [▲] {up_reason}")
    print(f"  » What could move it DOWN?:")
    for down_reason in top_issue.what_could_move_it_down[:2]:
        print(f"    [▼] {down_reason}")

    # =========================================================================
    # STEP 3: ACTIONABLE INTERVENTION PROPOSALS
    # =========================================================================
    print_banner("Step 3: Actionable Intervention Proposal Generation", "-")
    interventions = generate_all_interventions(backlog=backlog, rca_list=rca_list)
    top_inv = interventions[0]
    
    print(f"Generated Intervention Card for #{top_issue.rank} [{top_inv.intervention_id}]:")
    print(f"  • Title:                  {top_inv.title}")
    print(f"  • Inferred Owner:         {top_inv.owner} ({top_inv.failure_domain})")
    print(f"  • Story Points:           {top_inv.effort_story_points} SP")
    print(f"  • Target KPI:             {top_inv.target_kpi}")
    print(f"  • Expected Effectiveness: {int(top_inv.expected_effectiveness * 100)}%")
    print(f"  • Expected VaR Avoided:   {format_inr(top_inv.expected_var_avoided_inr)}")
    print(f"  • Recommended Fix:        {top_inv.recommended_fix}")
    print(f"  • Validation Method:      {top_inv.validation_method}")

    # =========================================================================
    # STEP 4: WHAT-IF INTERVENTION SIMULATOR
    # =========================================================================
    print_banner("Step 4: What-If Intervention Simulator ('What Happens If We Fix This?')", "-")
    print("Simulating 60% issue reduction on Rank #1 (UPI Timeout) with 5 SP effort in 7 days...")

    sim_res = simulate_intervention(
        issue_id=top_issue.issue_id,
        backlog=backlog,
        expected_reduction_pct=60.0,
        effort_story_points=5,
        implementation_days=7,
    )

    print(f"\nSimulation Results for {sim_res.issue_id}:")
    print(f"  • Current VaR:                 {format_inr(sim_res.current_var_inr)}")
    print(f"  • Projected VaR After Fix:     {format_inr(sim_res.projected_var_inr)}")
    print(f"  • Potential Exposure Avoided:  {format_inr(sim_res.potential_exposure_avoided_inr)} (60% reduction)")
    print(f"  • Support Contacts Saved:      {sim_res.support_contacts_avoided} contacts ({format_inr(sim_res.support_cost_saved_inr)})")
    print(f"  • Current Rank:                #{sim_res.current_rank}  -->  Projected Post-Fix Rank: #{sim_res.projected_rank}")
    print(f"  • Priority Score Shift:        {sim_res.current_priority_score:.2f}  -->  {sim_res.projected_priority_score:.2f}")
    print(f"  • Estimated Return on Dev (ROI): {sim_res.estimated_roi_multiplier:.1f}x (Benefit / Dev Cost)")

    # =========================================================================
    # STEP 5: DYNAMIC INCIDENT INJECTION & BACKLOG RE-RANKING
    # =========================================================================
    print_banner("Step 5: Dynamic Incident Injection & Live Backlog Reprioritization", "-")
    print("🔴 INJECTING INCIDENT: SMS OTP Gateway Outage (500 errors, 85 new complaints, 94% confidence)...")

    # Simulate OTP spike
    incident_data = incidents["OTP_GATEWAY_FAILURE"]
    target_id = incident_data["target_issue_id"]

    # Mutate OTP issue to reflect active outage
    spiked_issues = []
    spiked_evidence = []
    spiked_rca = []
    spiked_impacts = []

    for iss in issues:
        iss_copy = dict(iss)
        if iss_copy["issue_id"] == target_id:
            iss_copy["feedback_count"] += incident_data["injected_feedback_count"]
        spiked_issues.append(iss_copy)

    for ev in evidence_list:
        ev_copy = dict(ev)
        if ev_copy["issue_id"] == target_id:
            ev_copy["matching_events"] += incident_data["injected_matching_events"]
            ev_copy["evi"] = 92.5
        spiked_evidence.append(ev_copy)

    for rca in rca_list:
        rca_copy = dict(rca)
        if rca_copy["issue_id"] == target_id:
            rca_copy["confidence"] = incident_data["injected_confidence"]
        spiked_rca.append(rca_copy)

    # Re-calculate impacts
    spiked_ev_map = {e["issue_id"]: e for e in spiked_evidence}
    for iss in spiked_issues:
        iid = iss["issue_id"]
        ev = spiked_ev_map.get(iid)
        imp = calculate_business_impact(issue=iss, evidence=ev)
        spiked_impacts.append(imp)

    # Reprioritize
    reprioritized_backlog = generate_priority_backlog(
        issues=spiked_issues,
        evidence_list=spiked_evidence,
        rca_list=spiked_rca,
        impact_list=spiked_impacts,
    )

    rerank_rows = []
    for item in reprioritized_backlog:
        rerank_rows.append([
            f"#{item.rank}",
            item.issue_id,
            item.product,
            f"{item.evi:.1f}%",
            f"{int(item.evidence_confidence * 100)}%",
            format_inr(item.value_at_risk_inr),
            f"{item.priority_score:.2f}",
            "🚨 SURGED TO #1" if item.issue_id == target_id else "Normal",
        ])

    print_table(
        ["New Rank", "Issue ID", "Product", "EVI", "Confidence", "Value-at-Risk", "Score", "Surge Status"],
        rerank_rows,
    )
    print(f"⚡ [DYNAMIC REPRIORITIZATION EXPLANATION]:")
    print(f"  {incident_data['explanation']}\n")

    # =========================================================================
    # STEP 6: CLOSED-LOOP OUTCOME MEASUREMENT & AI LEARNING LOOP
    # =========================================================================
    print_banner("Step 6: Closed-Loop Outcome Measurement & AI Learning Loop", "-")
    print("Measuring empirical outcome after implementing UPI Async Idempotency Fix:")
    print("  • Pre-Intervention Baseline:  1,284 complaints/month")
    print("  • Target KPI:                 ≤642 complaints/month (≥50% reduction)")
    print("  • Post-Intervention Actual:   472 complaints/month\n")

    measured_outcome = measure_outcome(
        intervention=top_inv,
        pre_metric=1284.0,
        post_metric=472.0,
        target_metric=642.0,
        kpi_name="Monthly UPI Timeout Complaints",
    )

    print(f"Outcome Measurement Result:")
    print(f"  • Actual Improvement:        {measured_outcome.improvement_pct}% reduction")
    print(f"  • Target Achievement Ratio:  {measured_outcome.target_achievement_pct}% of goal")
    print(f"  • Validation Status:         [{measured_outcome.status}]")
    print(f"  • Learning Insight:          {measured_outcome.learning_insight}\n")

    # Feed into AI Learning loop
    learning_engine = HistoricalLearningEngine()
    print("Feeding verified outcome into Historical Memory Store...")
    new_hist_record = learning_engine.record_outcome(
        outcome=measured_outcome,
        intervention=top_inv,
        issue=PrioritizedIssue(
            rank=1,
            issue_id=top_issue.issue_id,
            issue_name=top_issue.issue_name,
            journey=top_issue.journey,
            product=top_issue.product,
            feature=top_issue.feature,
            failure_domain=top_issue.failure_domain,
            affected_customers=top_issue.affected_customers,
            recurrence_multiplier=top_issue.recurrence_multiplier,
            evi=top_issue.evi,
            evidence_confidence=top_issue.evidence_confidence,
            value_at_risk_inr=top_issue.value_at_risk_inr,
            severity=top_issue.severity,
            engineering_effort_sp=top_issue.engineering_effort_sp,
            priority_score=top_issue.priority_score,
            owner=top_issue.owner,
            score_breakdown=top_issue.score_breakdown,
            why_ranked_here="Demo",
        )
    )

    print(f"  ✓ Saved to Historical Precedents: ID={new_hist_record.history_id} | Total in Memory={len(learning_engine.history)}")

    # Calibrate future proposal
    calib = learning_engine.calibrate_effectiveness(
        journey="Fund Transfer & Payments",
        failure_domain="External Dependency",
        product="UPI",
    )
    print(f"  ✓ Calibrated Future Model Confidence: {calib['confidence_in_estimate']}")
    print(f"  ✓ Calibrated Effectiveness:         {int(calib['calibrated_effectiveness'] * 100)}%")
    print(f"  ✓ AI System Insight:                \"{calib['learning_insight']}\"")

    # =========================================================================
    # STEP 7: EXPORT DELIVERABLES
    # =========================================================================
    print_banner("Step 7: Exporting Deliverables for Member 4 Dashboard", "-")
    generate_all_deliverables(input_file, "data/deliverables")
    print("✅ All deliverables successfully exported to data/deliverables/ directory.")

    print_banner("DEMO COMPLETED SUCCESSFULLY", "=")


if __name__ == "__main__":
    run_demo()
