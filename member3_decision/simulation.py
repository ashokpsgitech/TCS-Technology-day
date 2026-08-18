"""
BankPulse AI - What-If Intervention Simulator (Member 3E)
Simulates the business, financial, and backlog impact of implementing a proposed intervention.
Answers: "What happens to Value-at-Risk, complaint volumes, support costs, and backlog rankings if we fix this?"
"""

from typing import List, Dict, Any, Optional
import math
import copy
from shared.schemas import (
    PrioritizedIssue,
    SimulationInput,
    SimulationResult,
    PriorityScoreBreakdown,
)
from shared.constants import (
    EvidenceTag,
    DISCLAIMER_SYNTHETIC,
    DEFAULT_COST_PER_SUPPORT_CONTACT_INR,
    DEFAULT_STORY_POINT_COST_INR,
)
from member3_decision.prioritization import calculate_priority_score_breakdown, format_inr


def simulate_intervention(
    issue_id: str,
    backlog: List[PrioritizedIssue],
    simulation_input: Optional[SimulationInput] = None,
    expected_reduction_pct: float = 60.0,
    effort_story_points: int = 5,
    implementation_days: int = 7,
) -> SimulationResult:
    """
    Simulates the outcome of fixing an issue with a given reduction rate and engineering effort.

    Calculates:
    1. Avoided Value-at-Risk (INR)
    2. Support contact reduction and monetary savings
    3. New simulated priority score
    4. New projected rank in the backlog
    5. Estimated Return on Investment (ROI) multiplier
    """
    if simulation_input:
        expected_reduction_pct = simulation_input.expected_reduction_pct
        effort_story_points = simulation_input.effort_story_points
        implementation_days = simulation_input.implementation_days

    # Find the target issue in the current backlog
    target_issue: Optional[PrioritizedIssue] = None
    current_rank = 1
    for idx, item in enumerate(backlog, start=1):
        if item.issue_id == issue_id:
            target_issue = item
            current_rank = item.rank or idx
            break

    if not target_issue:
        raise ValueError(f"Issue {issue_id} not found in the current prioritized backlog.")

    reduction_factor = max(0.0, min(1.0, expected_reduction_pct / 100.0))
    current_var = target_issue.value_at_risk_inr
    
    # Financial impact after fix
    potential_exposure_avoided = round(current_var * reduction_factor, 2)
    projected_var = round(current_var - potential_exposure_avoided, 2)

    # Support contacts and operational savings
    current_customers = target_issue.affected_customers
    support_reduction_pct = expected_reduction_pct * 0.9  # ~54% if 60% overall reduction
    support_contacts_avoided = int(current_customers * (support_reduction_pct / 100.0))
    support_cost_saved = round(support_contacts_avoided * DEFAULT_COST_PER_SUPPORT_CONTACT_INR, 2)

    # Post-fix recurrence multiplier is reduced towards baseline 1.0
    simulated_recurrence = max(1.0, 1.0 + (target_issue.recurrence_multiplier - 1.0) * (1.0 - reduction_factor))

    # P1: Use canonical score function — same formula as prioritization.py, no drift
    # P4: Severity is a characteristic of the remaining harm, NOT complaint volume.
    #     A 60% reduction in complaints does NOT mean the remaining 40% is less severe.
    #     Only VaR and recurrence change; severity stays fixed.
    #
    # Build a lightweight synthetic ImpactAssessment for the post-fix state:
    from shared.schemas import ImpactAssessment as _IA
    simulated_impact = _IA(
        issue_id=issue_id,
        value_at_risk_inr=projected_var,
        severity=target_issue.severity,                # P4: severity unchanged
        recurrence_multiplier=simulated_recurrence,
        affected_customers=current_customers,
        is_synthetic_estimate=True,
        data_provenance="SIMULATED",
    )
    sim_breakdown = calculate_priority_score_breakdown(
        issue_id=issue_id,
        impact=simulated_impact,
        confidence=target_issue.evidence_confidence,
        engineering_effort_sp=effort_story_points,
        expected_effectiveness=0.70,
    )
    projected_priority_score = sim_breakdown.priority_score

    # Determine new projected rank in the backlog
    # Clone other backlog issues and compare scores
    other_scores = [
        (item.issue_id, item.priority_score)
        for item in backlog
        if item.issue_id != issue_id
    ]
    # Insert simulated issue with new score
    other_scores.append((issue_id, projected_priority_score))
    other_scores.sort(key=lambda x: x[1], reverse=True)

    projected_rank = 1
    for rank_idx, (iid, score) in enumerate(other_scores, start=1):
        if iid == issue_id:
            projected_rank = rank_idx
            break

    # ROI Calculation: (Avoided VaR + Support Savings) / Engineering Cost of Story Points
    engineering_cost = round(effort_story_points * DEFAULT_STORY_POINT_COST_INR, 2)
    total_financial_benefit = potential_exposure_avoided + support_cost_saved
    estimated_roi_multiplier = (
        round(total_financial_benefit / max(engineering_cost, 1.0), 2)
    )

    return SimulationResult(
        simulation_id=f"SIM-{issue_id.replace('ISS-', '')}-{int(expected_reduction_pct)}PCT",
        issue_id=issue_id,
        current_rank=current_rank,
        projected_rank=projected_rank,
        current_var_inr=current_var,
        projected_var_inr=projected_var,
        potential_exposure_avoided_inr=potential_exposure_avoided,
        current_priority_score=target_issue.priority_score,
        projected_priority_score=projected_priority_score,
        complaint_reduction_pct=round(expected_reduction_pct, 1),
        support_contacts_avoided=support_contacts_avoided,
        support_cost_saved_inr=support_cost_saved,
        engineering_cost_inr=engineering_cost,
        estimated_roi_multiplier=estimated_roi_multiplier,
        simulation_label=EvidenceTag.SIMULATED.value,
        disclaimer=DISCLAIMER_SYNTHETIC,
    )
