"""
BankPulse AI - Prioritization Engine & Explainability Generator (Member 3C)
Implements deterministic multi-factor prioritization scoring in Python,
dynamic backlog ranking, human-readable explainability ("Why is this #1?"),
sensitivity triggers ("What moves it up/down?"), and human-in-the-loop overrides.
"""

from typing import List, Dict, Any, Optional
import math
from datetime import datetime, timezone
from shared.schemas import (
    CustomerIssue,
    EvidenceResult,
    RCAResult,
    ImpactAssessment,
    PriorityScoreBreakdown,
    PrioritizedIssue,
    HumanOverride,
)
from shared.constants import FailureDomain, DOMAIN_OWNER_MAP, SPECIALIZED_OWNER_MAP


def format_inr(amount: float) -> str:
    """Formats an INR number into Indian numbering format (Lakhs, Crores, or Thousands)."""
    if amount >= 10000000:
        return f"₹{amount / 10000000:.2f} Cr"
    elif amount >= 100000:
        return f"₹{amount / 100000:.2f}L"
    elif amount >= 1000:
        return f"₹{amount / 1000:.1f}k"
    else:
        return f"₹{amount:.0f}"


def calculate_priority_score_breakdown(
    issue_id: str,
    impact: ImpactAssessment,
    confidence: float,
    engineering_effort_sp: int = 5,
    expected_effectiveness: float = 0.70,
) -> PriorityScoreBreakdown:
    """
    Calculates the deterministic priority score with TWO DIMENSIONS (P2):

    Combined Priority Score (for ranking):
        (NormalizedVaR × Severity × Recurrence × EvidenceConf × Effectiveness) / Effort

    Problem Priority Score ("how bad is the problem?"):
        (NormalizedVaR × Severity × Recurrence) / Effort
        — No evidence modifier. A catastrophic issue stays high-priority even with incomplete RCA.

    Decision Confidence Score ("how confident is the proposed fix?"):
        Evidence Confidence × Expected Effectiveness  (0.0 to 1.0)
    """
    raw_var = impact.value_at_risk_inr

    # Normalize VaR to 0-100 scale using logarithmic calibration
    # ₹10k → ~10 pts, ₹1L → ~30 pts, ₹10L → ~60 pts, ₹1Cr+ → ~95-100 pts
    if raw_var <= 0:
        normalized_var = 1.0
    else:
        normalized_var = min(100.0, max(1.0, 15.0 * math.log10(1.0 + (raw_var / 1000.0))))

    severity = max(1, min(5, impact.severity))
    recurrence = max(1.0, min(3.0, impact.recurrence_multiplier))
    conf = max(0.1, min(1.0, confidence))
    eff = max(0.1, min(1.0, expected_effectiveness))
    effort = max(1, engineering_effort_sp)

    # P1: Single canonical formula — used by BOTH prioritization and simulation
    numerator = normalized_var * severity * recurrence * conf * eff
    priority_score = round(numerator / effort, 2)

    # P2: Problem Priority — severity of the issue regardless of evidence strength
    problem_priority_score = round((normalized_var * severity * recurrence) / effort, 2)

    # P2: Decision Confidence — how reliable is our ability to fix this?
    decision_confidence_score = round(conf * eff, 3)

    return PriorityScoreBreakdown(
        issue_id=issue_id,
        raw_var_inr=raw_var,
        normalized_var=round(normalized_var, 2),
        severity=severity,
        recurrence_multiplier=recurrence,
        evidence_confidence=conf,
        expected_effectiveness=eff,
        engineering_effort_sp=effort,
        priority_score=priority_score,
        problem_priority_score=problem_priority_score,
        decision_confidence_score=decision_confidence_score,
    )


def generate_explainability(
    rank: int,
    issue_name: str,
    journey: str,
    product: str,
    breakdown: PriorityScoreBreakdown,
    evi: float,
    owner: str,
    llm_client: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Generates human-readable explainability for executive decision making.
    Explains: 'Why is this ranked here?', 'What could move it up?', and 'What could move it down?'.
    Uses live LLM (Gemini/OpenAI) if available, with deterministic rule fallback.
    """
    var_str = format_inr(breakdown.raw_var_inr)
    conf_pct = f"{int(breakdown.evidence_confidence * 100)}%"
    eff_pct = f"{int(breakdown.expected_effectiveness * 100)}%"
    sp = breakdown.engineering_effort_sp

    fallback_why = (
        f"This issue is ranked #{rank} because it affects a high-criticality journey ({journey} / {product}), "
        f"has an elevated recurrence multiplier of {breakdown.recurrence_multiplier:.1f}x across customer channels, "
        f"is corroborated by {conf_pct} operational evidence confidence (EVI: {evi:.1f}%), "
        f"exposes approximately {var_str} in Value-at-Risk, "
        f"and delivers an estimated {eff_pct} remediation effectiveness for a modest engineering effort of {sp} SP."
    )

    fallback_up = [
        "Spike in customer feedback across channels (>20 new complaints/day)",
        "New telemetry anomalies or gateway timeout spikes",
        "Higher exposed transaction values in settlement logs",
        "Increasing repeat-contact rate",
        "Lower engineering effort estimate or quick mitigation availability",
    ]

    fallback_down = [
        "Operational evidence disproven or root-cause confidence drops below 50%",
        "Active incident auto-resolves at gateway/NPCI level",
        "Customer complaint velocity declines over 7 consecutive days",
        "Estimated financial exposure reduced upon reconciliation",
        "Higher technical complexity discovered (>8 Story Points required)",
    ]

    fallback_dict = {
        "why_ranked_here": fallback_why,
        "what_could_move_it_up": fallback_up,
        "what_could_move_it_down": fallback_down,
    }

    if llm_client:
        try:
            return llm_client.generate_explainability(
                rank=rank,
                issue_name=issue_name,
                journey=journey,
                product=product,
                var_str=var_str,
                conf_pct=conf_pct,
                eff_pct=eff_pct,
                effort_sp=sp,
                evi=evi,
                recurrence_multiplier=breakdown.recurrence_multiplier,
                fallback=fallback_dict,
            )
        except Exception:
            pass

    return fallback_dict


def generate_comparative_explainability(
    target_issue_name: str,
    target_rank: int,
    target_var: float,
    target_recurrence: float,
    top_issue_name: str,
    top_var: float,
    top_recurrence: float,
    top_score: float,
    target_score: float,
) -> str:
    """
    P7: Generates 'Why not #1?' sentence for non-top-ranked issues.
    Explains the specific factor gap between this issue and the #1 ranked issue.
    """
    var_diff = top_var - target_var
    recurrence_diff = target_recurrence - top_recurrence
    score_gap = round(top_score - target_score, 2)

    # Determine the dominant differentiating factor
    if var_diff > target_var * 0.3:
        factor = f"{format_inr(top_var)} VaR versus {format_inr(target_var)}"
        reason = f"higher financial exposure ({factor})"
    elif top_recurrence > target_recurrence * 1.2:
        factor = f"{top_recurrence:.1f}x recurrence versus {target_recurrence:.1f}x"
        reason = f"higher recurrence acceleration ({factor})"
    else:
        reason = f"a combined priority score of {top_score:.2f} versus {target_score:.2f}"

    return (
        f"{top_issue_name} ranks above {target_issue_name} (Rank #{target_rank}) due to {reason}. "
        f"Reducing {target_issue_name}'s engineering effort or discovering higher-severity evidence "
        f"could close the {score_gap:.2f}-point gap."
    )


def assign_owner(product: str, failure_domain: str) -> str:
    """Assigns appropriate engineering/ops team based on product and failure domain."""
    prod_upper = (product or "").upper()
    for key, specialized_team in SPECIALIZED_OWNER_MAP.items():
        if key in prod_upper:
            return specialized_team
            
    for domain_enum, team_name in DOMAIN_OWNER_MAP.items():
        if domain_enum.value.lower() == (failure_domain or "").lower():
            return team_name
            
    return "Platform Engineering"


def calculate_priority(
    issues: List[Dict[str, Any]],
    evidence_map: Dict[str, Dict[str, Any]],
    rca_map: Dict[str, Dict[str, Any]],
    impact_map: Dict[str, ImpactAssessment],
    effort_estimates: Optional[Dict[str, int]] = None,
    overrides: Optional[List[HumanOverride]] = None,
    llm_client: Optional[Any] = None,
) -> List[PrioritizedIssue]:
    """
    Computes priority scores for all issues, sorts them into a ranked backlog,
    applies explainability (with optional live LLM), and handles human overrides.
    """
    if effort_estimates is None:
        effort_estimates = {}

    preliminary_list = []

    for issue in issues:
        issue_id = issue.get("issue_id")
        impact = impact_map.get(issue_id)
        if not impact:
            # Fallback impact assessment
            from member3_decision.impact import calculate_business_impact
            impact = calculate_business_impact(issue)

        ev_data = evidence_map.get(issue_id, {})
        rca_data = rca_map.get(issue_id, {})
        
        confidence = float(rca_data.get("confidence", 0.75))
        evi = float(ev_data.get("evi", 75.0))
        failure_domain = rca_data.get("failure_domain") or ev_data.get("failure_domain") or FailureDomain.INTERNAL_PLATFORM.value
        
        # Default effort based on product/domain
        effort_sp = effort_estimates.get(issue_id, 5)
        if "TIMEOUT" in issue.get("issue_name", "").upper() or "RECONCILIATION" in issue.get("issue_name", "").upper():
            effort_sp = 5
        elif "CRASH" in issue.get("issue_name", "").upper():
            effort_sp = 3
        elif "OTP" in issue.get("product", "").upper():
            effort_sp = 2
            
        breakdown = calculate_priority_score_breakdown(
            issue_id=issue_id,
            impact=impact,
            confidence=confidence,
            engineering_effort_sp=effort_sp,
            expected_effectiveness=0.70,
        )

        owner = assign_owner(issue.get("product", ""), failure_domain)

        preliminary_list.append({
            "issue": issue,
            "impact": impact,
            "evidence": ev_data,
            "rca": rca_data,
            "confidence": confidence,
            "evi": evi,
            "failure_domain": failure_domain,
            "effort_sp": effort_sp,
            "breakdown": breakdown,
            "owner": owner,
        })

    # Sort descending by priority score
    preliminary_list.sort(key=lambda x: x["breakdown"].priority_score, reverse=True)

    # Assign ranks and generate explainability
    ranked_issues: List[PrioritizedIssue] = []
    override_dict = {o.issue_id: o for o in overrides} if overrides else {}

    for idx, item in enumerate(preliminary_list, start=1):
        issue_dict = item["issue"]
        breakdown = item["breakdown"]
        issue_id = issue_dict.get("issue_id")
        
        expl = generate_explainability(
            rank=idx,
            issue_name=issue_dict.get("issue_name", ""),
            journey=issue_dict.get("journey", ""),
            product=issue_dict.get("product", ""),
            breakdown=breakdown,
            evi=item["evi"],
            owner=item["owner"],
            llm_client=llm_client,
        )

        override_obj = override_dict.get(issue_id)
        effective_rank = override_obj.override_rank if override_obj else idx
        is_overridden = override_obj is not None

        ranked_issues.append(
            PrioritizedIssue(
                rank=effective_rank,
                issue_id=issue_id,
                issue_name=issue_dict.get("issue_name", "Issue"),
                journey=issue_dict.get("journey", "Fund Transfer"),
                product=issue_dict.get("product", "UPI"),
                feature=issue_dict.get("feature", "Timeout"),
                failure_domain=item["failure_domain"],
                affected_customers=item["impact"].affected_customers,
                recurrence_multiplier=item["impact"].recurrence_multiplier,
                evi=item["evi"],
                evidence_confidence=item["confidence"],
                value_at_risk_inr=item["impact"].value_at_risk_inr,
                severity=item["impact"].severity,
                engineering_effort_sp=item["effort_sp"],
                priority_score=breakdown.priority_score,
                owner=item["owner"],
                status="OPEN",
                score_breakdown=breakdown,
                why_ranked_here=expl["why_ranked_here"],
                what_could_move_it_up=expl["what_could_move_it_up"],
                what_could_move_it_down=expl["what_could_move_it_down"],
                is_overridden=is_overridden,
                override_details=override_obj,
                # P3: Propagate data provenance from impact calculation
                data_provenance=getattr(item["impact"], "data_provenance", "ESTIMATED"),
            )
        )

    # Re-sort if overrides modified ranks
    ranked_issues.sort(key=lambda x: x.rank)

    # P7: Add "Why not #1?" comparative explainability for all non-top issues
    if len(ranked_issues) > 1:
        top = ranked_issues[0]
        for item in ranked_issues[1:]:
            item.why_not_ranked_higher = generate_comparative_explainability(
                target_issue_name=item.issue_name,
                target_rank=item.rank,
                target_var=item.value_at_risk_inr,
                target_recurrence=item.recurrence_multiplier,
                top_issue_name=top.issue_name,
                top_var=top.value_at_risk_inr,
                top_recurrence=top.recurrence_multiplier,
                top_score=top.priority_score,
                target_score=item.priority_score,
            )

    return ranked_issues


def generate_priority_backlog(
    issues: List[Dict[str, Any]],
    evidence_list: List[Dict[str, Any]],
    rca_list: List[Dict[str, Any]],
    impact_list: List[ImpactAssessment],
    effort_estimates: Optional[Dict[str, int]] = None,
    overrides: Optional[List[HumanOverride]] = None,
    llm_client: Optional[Any] = None,
) -> List[PrioritizedIssue]:
    """Convenience mapper converting list structures into maps before calculating priority."""
    ev_map = {e.get("issue_id"): e for e in evidence_list}
    rca_map = {r.get("issue_id"): r for r in rca_list}
    impact_map = {i.issue_id: i for i in impact_list}

    return calculate_priority(
        issues=issues,
        evidence_map=ev_map,
        rca_map=rca_map,
        impact_map=impact_map,
        effort_estimates=effort_estimates,
        overrides=overrides,
        llm_client=llm_client,
    )


def apply_human_override(
    backlog: List[PrioritizedIssue],
    issue_id: str,
    new_rank: int,
    reason: str,
    author: str = "Lead Product Manager",
) -> List[PrioritizedIssue]:
    """
    Applies a human-in-the-loop priority override to an issue in the backlog,
    shifting other issues accordingly and recording an audit trail.
    """
    target = None
    original_rank = 0
    
    for item in backlog:
        if item.issue_id == issue_id:
            target = item
            original_rank = item.rank
            break
            
    if not target:
        return backlog

    override = HumanOverride(
        override_id=f"OVR-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        issue_id=issue_id,
        original_rank=original_rank,
        override_rank=new_rank,
        original_priority_score=target.priority_score,
        reason=reason,
        author=author,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )

    target.is_overridden = True
    target.override_details = override
    target.rank = new_rank

    # Re-order and normalize ranks
    other_items = [i for i in backlog if i.issue_id != issue_id]
    other_items.sort(key=lambda x: x.rank)
    
    # Insert target at new position
    insert_idx = max(0, min(len(other_items), new_rank - 1))
    other_items.insert(insert_idx, target)

    # Re-number ranks 1 to N
    for idx, item in enumerate(other_items, start=1):
        item.rank = idx

    return other_items
