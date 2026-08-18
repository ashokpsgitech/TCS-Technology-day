"""
BankPulse AI - Closed-Loop Outcome Measurement Engine (Member 3F)
Tracks pre/post-intervention metrics, calculates improvement % against target KPIs,
evaluates intervention effectiveness (VALIDATED, PARTIALLY EFFECTIVE, FAILED),
and triggers RCA re-investigation flags when an intervention underperforms.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from shared.schemas import Outcome, Intervention
from shared.constants import InterventionStatus


def measure_outcome(
    intervention: Intervention,
    pre_metric: float,
    post_metric: float,
    target_metric: Optional[float] = None,
    kpi_name: Optional[str] = None,
) -> Outcome:
    """
    Measures and validates the empirical outcome of an implemented intervention.

    Calculates:
    1. Improvement percentage: (Pre - Post) / Pre * 100%
    2. Target achievement ratio
    3. Status: VALIDATED (>=90% target), PARTIALLY EFFECTIVE (50-89%), or FAILED (<50%)
    4. Auto-flag for RCA reconsideration if failed
    """
    name = kpi_name or intervention.target_kpi

    # If target not explicitly given, default to intervention expected reduction
    if target_metric is None:
        target_reduction = intervention.expected_effectiveness
        target_metric = round(pre_metric * (1.0 - target_reduction), 2)

    # Calculate actual percentage reduction/improvement
    if pre_metric > 0:
        improvement_pct = round(((pre_metric - post_metric) / pre_metric) * 100.0, 1)
    else:
        improvement_pct = 0.0

    # Calculate expected target improvement %
    if pre_metric > 0:
        target_improvement_pct = max(0.1, ((pre_metric - target_metric) / pre_metric) * 100.0)
    else:
        target_improvement_pct = 50.0

    target_achievement_pct = round((improvement_pct / target_improvement_pct) * 100.0, 1)

    # Determine validation status
    requires_rca_reinvestigation = False
    if target_achievement_pct >= 90.0:
        status = InterventionStatus.VALIDATED.value
        learning_insight = (
            f"Intervention successfully validated: {improvement_pct}% reduction in '{name}' "
            f"exceeded the target threshold ({target_improvement_pct:.1f}% target)."
        )
    elif target_achievement_pct >= 50.0:
        status = InterventionStatus.PARTIALLY_EFFECTIVE.value
        learning_insight = (
            f"Partially effective: {improvement_pct}% reduction in '{name}' achieved "
            f"({target_achievement_pct}% of target). Recommend tuning timeouts or secondary retries."
        )
    else:
        status = InterventionStatus.FAILED.value
        requires_rca_reinvestigation = True
        learning_insight = (
            f"Intervention underperformed ({improvement_pct}% achieved vs {target_improvement_pct:.1f}% target). "
            f"Root-cause hypothesis requires immediate reinvestigation."
        )

    return Outcome(
        outcome_id=f"OUT-{intervention.intervention_id.replace('INT-', '')}",
        intervention_id=intervention.intervention_id,
        issue_id=intervention.issue_id,
        kpi_name=name,
        pre_metric=pre_metric,
        post_metric=post_metric,
        target_metric=target_metric,
        improvement_pct=improvement_pct,
        target_achievement_pct=target_achievement_pct,
        status=status,
        requires_rca_reinvestigation=requires_rca_reinvestigation,
        measured_at=datetime.now(timezone.utc).isoformat(),
        learning_insight=learning_insight,
    )
