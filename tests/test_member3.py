"""
BankPulse AI - Comprehensive Test Suite for Member 3 (Business Decision Engine)
Tests recurrence modeling, financial impact & VaR, mathematical prioritization,
explainability generation, human overrides, what-if simulations, learning loop, and outcome validation.
"""

import pytest
import math
from shared.schemas import (
    CustomerIssue,
    EvidenceResult,
    RCAResult,
    ImpactAssessment,
    PrioritizedIssue,
    PriorityScoreBreakdown,
    Intervention,
    SimulationInput,
    SimulationResult,
    Outcome,
)
from shared.constants import (
    CustomerJourney,
    FailureDomain,
    InterventionStatus,
    DISCLAIMER_SYNTHETIC,
    DEFAULT_COST_PER_SUPPORT_CONTACT_INR,
)
from member3_decision.recurrence import calculate_recurrence
from member3_decision.impact import calculate_business_impact
from member3_decision.prioritization import (
    calculate_priority_score_breakdown,
    calculate_priority,
    generate_priority_backlog,
    generate_explainability,
    apply_human_override,
    format_inr,
)
from member3_decision.interventions import generate_intervention, generate_all_interventions
from member3_decision.simulation import simulate_intervention
from member3_decision.learning import HistoricalLearningEngine
from member3_decision.outcomes import measure_outcome


# ==========================================
# 1. RECURRENCE ENGINE TESTS
# ==========================================

def test_recurrence_deduplication_and_repeat_rate():
    """Verify that multiple complaints from 1 customer are not treated as independent customers."""
    records = [
        {"id": "FB-1", "customer_id": "CUST-001", "channel": "zendesk", "timestamp": "2026-08-18T10:00:00Z"},
        {"id": "FB-2", "customer_id": "CUST-001", "channel": "ivr", "timestamp": "2026-08-18T10:05:00Z"},
        {"id": "FB-3", "customer_id": "CUST-001", "channel": "play_store", "timestamp": "2026-08-18T10:10:00Z"},
        {"id": "FB-4", "customer_id": "CUST-002", "channel": "zendesk", "timestamp": "2026-08-18T10:15:00Z"},
    ]
    res = calculate_recurrence(issue_id="ISS-001", feedback_records=records)
    
    assert res["total_occurrences"] == 4
    assert res["unique_customers"] == 2
    assert res["repeat_contact_rate"] == 0.5  # (4 - 2) / 4
    assert res["channel_spread"] == 3
    assert res["recurrence_multiplier"] > 1.0


def test_recurrence_multiplier_bounds():
    """Verify recurrence multiplier is bounded between 1.0 and 3.0."""
    res_empty = calculate_recurrence(issue_id="ISS-000", feedback_records=[])
    assert res_empty["recurrence_multiplier"] == 1.0

    # Simulate extreme spike with 100 complaints across multiple channels
    spike_records = [
        {"id": f"FB-{i}", "customer_id": f"CUST-{i%10}", "channel": ["zendesk", "play_store", "ivr"][i%3], "timestamp": "2026-08-18T10:00:00Z"}
        for i in range(100)
    ]
    res_spike = calculate_recurrence(issue_id="ISS-SPIKE", feedback_records=spike_records)
    assert 1.0 <= res_spike["recurrence_multiplier"] <= 3.0


# ==========================================
# 2. FINANCIAL IMPACT & VaR TESTS
# ==========================================

def test_financial_impact_and_var_components():
    """Verify VaR adds transaction value, support costs, revenue exposure, and downstream loss."""
    issue = {
        "issue_id": "ISS-001",
        "issue_name": "UPI Timeout",
        "product": "UPI",
        "journey": CustomerJourney.FUND_TRANSFER.value,
        "feedback_count": 50,
    }
    evidence = {"matching_events": 40}
    
    impact = calculate_business_impact(issue=issue, evidence=evidence)
    
    assert impact.transaction_value_inr > 0
    assert impact.support_cost_inr == 50 * DEFAULT_COST_PER_SUPPORT_CONTACT_INR
    assert impact.revenue_exposure_inr > 0
    assert impact.value_at_risk_inr == (
        impact.transaction_value_inr
        + impact.revenue_exposure_inr
        + impact.support_cost_inr
        + impact.downstream_loss_inr
    )
    assert impact.is_synthetic_estimate is True
    assert impact.disclaimer == DISCLAIMER_SYNTHETIC


# ==========================================
# 3. PRIORITIZATION ENGINE TESTS
# ==========================================

def test_priority_score_monotonicity():
    """Test that higher VaR, higher severity, and lower effort mathematically produce higher priority."""
    impact_high = ImpactAssessment(
        issue_id="ISS-HIGH",
        value_at_risk_inr=4260000.0,
        severity=5,
        recurrence_multiplier=2.0,
    )
    impact_low = ImpactAssessment(
        issue_id="ISS-LOW",
        value_at_risk_inr=50000.0,
        severity=2,
        recurrence_multiplier=1.1,
    )

    bd_high = calculate_priority_score_breakdown(
        issue_id="ISS-HIGH",
        impact=impact_high,
        confidence=0.85,
        engineering_effort_sp=5,
    )

    bd_low = calculate_priority_score_breakdown(
        issue_id="ISS-LOW",
        impact=impact_low,
        confidence=0.70,
        engineering_effort_sp=5,
    )

    assert bd_high.priority_score > bd_low.priority_score

    # Test effort impact: Lower effort SP should increase priority score
    bd_low_effort = calculate_priority_score_breakdown(
        issue_id="ISS-HIGH",
        impact=impact_high,
        confidence=0.85,
        engineering_effort_sp=2,  # 2 SP instead of 5 SP
    )
    assert bd_low_effort.priority_score > bd_high.priority_score


def test_priority_backlog_ranking_and_explainability():
    """Test multi-issue backlog generation and explainability generation."""
    issues = [
        {"issue_id": "ISS-001", "issue_name": "UPI Timeout", "journey": "Fund Transfer", "product": "UPI", "feature": "Timeout", "feedback_count": 70},
        {"issue_id": "ISS-002", "issue_name": "PDF Download", "journey": "Cards", "product": "Cards", "feature": "Statement", "feedback_count": 20},
    ]
    ev_list = [
        {"issue_id": "ISS-001", "matching_events": 60, "evi": 85.0, "failure_domain": FailureDomain.EXTERNAL_DEPENDENCY.value},
        {"issue_id": "ISS-002", "matching_events": 15, "evi": 75.0, "failure_domain": FailureDomain.INTERNAL_PLATFORM.value},
    ]
    rca_list = [
        {"issue_id": "ISS-001", "confidence": 0.84, "root_cause_hypothesis": "NPCI switch timeout", "failure_domain": FailureDomain.EXTERNAL_DEPENDENCY.value},
        {"issue_id": "ISS-002", "confidence": 0.75, "root_cause_hypothesis": "Memory starvation", "failure_domain": FailureDomain.INTERNAL_PLATFORM.value},
    ]
    impact_list = [
        ImpactAssessment(issue_id="ISS-001", value_at_risk_inr=4260000.0, severity=5, recurrence_multiplier=1.8, affected_customers=65),
        ImpactAssessment(issue_id="ISS-002", value_at_risk_inr=150000.0, severity=2, recurrence_multiplier=1.1, affected_customers=18),
    ]

    backlog = generate_priority_backlog(issues, ev_list, rca_list, impact_list)

    assert len(backlog) == 2
    assert backlog[0].rank == 1
    assert backlog[0].issue_id == "ISS-001"
    assert "ranked #1" in backlog[0].why_ranked_here.lower()
    assert len(backlog[0].what_could_move_it_up) > 0
    assert len(backlog[0].what_could_move_it_down) > 0


def test_human_override():
    """Test human-in-the-loop priority override and audit trail tracking."""
    issues = [
        {"issue_id": "ISS-001", "issue_name": "UPI Timeout", "journey": "Fund Transfer", "product": "UPI", "feature": "Timeout", "feedback_count": 70},
        {"issue_id": "ISS-002", "issue_name": "PDF Download", "journey": "Cards", "product": "Cards", "feature": "Statement", "feedback_count": 20},
    ]
    ev_list = [
        {"issue_id": "ISS-001", "matching_events": 60, "evi": 85.0},
        {"issue_id": "ISS-002", "matching_events": 15, "evi": 75.0},
    ]
    rca_list = [
        {"issue_id": "ISS-001", "confidence": 0.84},
        {"issue_id": "ISS-002", "confidence": 0.75},
    ]
    impact_list = [
        ImpactAssessment(issue_id="ISS-001", value_at_risk_inr=4260000.0, severity=5, recurrence_multiplier=1.8, affected_customers=65),
        ImpactAssessment(issue_id="ISS-002", value_at_risk_inr=150000.0, severity=2, recurrence_multiplier=1.1, affected_customers=18),
    ]

    backlog = generate_priority_backlog(issues, ev_list, rca_list, impact_list)
    assert backlog[0].issue_id == "ISS-001"

    # Human overrides ISS-002 to Rank #1 due to regulatory audit compliance
    overridden_backlog = apply_human_override(
        backlog=backlog,
        issue_id="ISS-002",
        new_rank=1,
        reason="RBI Regulatory Audit compliance mandate",
        author="Compliance Officer",
    )

    assert overridden_backlog[0].issue_id == "ISS-002"
    assert overridden_backlog[0].rank == 1
    assert overridden_backlog[0].is_overridden is True
    assert overridden_backlog[0].override_details.reason == "RBI Regulatory Audit compliance mandate"
    assert overridden_backlog[1].issue_id == "ISS-001"
    assert overridden_backlog[1].rank == 2


# ==========================================
# 4. WHAT-IF SIMULATOR TESTS
# ==========================================

def test_what_if_simulation():
    """Test What-If intervention simulator calculations."""
    issue = PrioritizedIssue(
        rank=1,
        issue_id="ISS-001",
        issue_name="UPI Timeout",
        journey="Fund Transfer",
        product="UPI",
        feature="Timeout",
        failure_domain="External Dependency",
        affected_customers=100,
        recurrence_multiplier=2.0,
        evi=84.0,
        evidence_confidence=0.84,
        value_at_risk_inr=4260000.0,
        severity=5,
        engineering_effort_sp=5,
        priority_score=15.5,
        owner="Core Payments Engineering",
        score_breakdown=PriorityScoreBreakdown(
            issue_id="ISS-001",
            raw_var_inr=4260000.0,
            normalized_var=80.0,
            severity=5,
            recurrence_multiplier=2.0,
            evidence_confidence=0.84,
            expected_effectiveness=0.70,
            engineering_effort_sp=5,
            priority_score=15.5,
        ),
        why_ranked_here="Test",
    )
    
    other_issue = PrioritizedIssue(
        rank=2,
        issue_id="ISS-002",
        issue_name="Other",
        journey="Cards",
        product="Cards",
        feature="Feature",
        failure_domain="Internal Platform",
        affected_customers=20,
        recurrence_multiplier=1.2,
        evi=70.0,
        evidence_confidence=0.70,
        value_at_risk_inr=200000.0,
        severity=3,
        engineering_effort_sp=3,
        priority_score=8.2,
        owner="Platform Engineering",
        score_breakdown=PriorityScoreBreakdown(
            issue_id="ISS-002",
            raw_var_inr=200000.0,
            normalized_var=40.0,
            severity=3,
            recurrence_multiplier=1.2,
            evidence_confidence=0.70,
            expected_effectiveness=0.70,
            engineering_effort_sp=3,
            priority_score=8.2,
        ),
        why_ranked_here="Test",
    )

    sim = simulate_intervention(
        issue_id="ISS-001",
        backlog=[issue, other_issue],
        expected_reduction_pct=60.0,
        effort_story_points=5,
    )

    assert sim.current_var_inr == 4260000.0
    assert sim.potential_exposure_avoided_inr == 2556000.0  # 60% of ₹42.6L
    assert sim.projected_var_inr == 1704000.0
    assert sim.support_contacts_avoided > 0
    assert sim.estimated_roi_multiplier > 1.0
    assert sim.simulation_label == "SIMULATED"


# ==========================================
# 5. AI LEARNING LOOP TESTS
# ==========================================

def test_learning_loop_calibration():
    """Test that historical memory calibrates future effectiveness."""
    engine = HistoricalLearningEngine()
    
    calib = engine.calibrate_effectiveness(
        journey="Fund Transfer & Payments",
        failure_domain="External Dependency",
        product="UPI",
        baseline_effectiveness=0.70,
    )

    assert calib["precedent_count"] > 0
    assert 0.50 <= calib["calibrated_effectiveness"] <= 0.90
    assert "Historical precedent" in calib["learning_insight"]


# ==========================================
# 6. CLOSED-LOOP OUTCOME TESTS
# ==========================================

def test_outcome_measurement_validated():
    """Test outcome measuring >=90% target achievement transitions to VALIDATED."""
    inv = Intervention(
        intervention_id="INT-001",
        issue_id="ISS-001",
        title="Async Idempotency Fix",
        problem_statement="Timeout complaints",
        root_cause_hypothesis="NPCI timeout",
        recommended_fix="Async polling",
        owner="Core Payments Engineering",
        failure_domain="External Dependency",
        effort_story_points=5,
        target_kpi="Reduce complaints by 50%",
        expected_effectiveness=0.50,
        expected_var_avoided_inr=2500000.0,
        validation_method="Pre/post complaint count",
        created_at="2026-08-18T10:00:00Z",
    )

    # 1284 complaints down to 472 (63.2% reduction, surpassing 50% target)
    outcome = measure_outcome(
        intervention=inv,
        pre_metric=1284.0,
        post_metric=472.0,
        target_metric=642.0,
    )

    assert outcome.improvement_pct == 63.2
    assert outcome.status == InterventionStatus.VALIDATED.value
    assert outcome.requires_rca_reinvestigation is False


def test_outcome_measurement_failed():
    """Test outcome underperforming target transitions to FAILED and flags for RCA reinvestigation."""
    inv = Intervention(
        intervention_id="INT-002",
        issue_id="ISS-002",
        title="Cache statement fix",
        problem_statement="Download fails",
        root_cause_hypothesis="Thread starvation",
        recommended_fix="Cache",
        owner="Platform Engineering",
        failure_domain="Internal Platform",
        effort_story_points=3,
        target_kpi="Reduce download failures by 60%",
        expected_effectiveness=0.60,
        expected_var_avoided_inr=100000.0,
        validation_method="Pre/post errors",
        created_at="2026-08-18T10:00:00Z",
    )

    # 500 errors down to 450 (only 10% reduction vs 60% target)
    outcome = measure_outcome(
        intervention=inv,
        pre_metric=500.0,
        post_metric=450.0,
        target_metric=200.0,
    )

    assert outcome.improvement_pct == 10.0
    assert outcome.status == InterventionStatus.FAILED.value
    assert outcome.requires_rca_reinvestigation is True
    assert "reinvestigation" in outcome.learning_insight.lower()
