"""
BankPulse AI - Intervention Recommendation Engine (Member 3D)
Generates actionable engineering/product remediation proposals, assigns owners
based on failure domains, defines target KPIs, estimates story points,
and manages the intervention lifecycle.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from shared.schemas import Intervention, PrioritizedIssue, RCAResult, ImpactAssessment
from shared.constants import (
    InterventionStatus,
    FailureDomain,
    DOMAIN_OWNER_MAP,
    SPECIALIZED_OWNER_MAP,
)


INTERVENTION_TEMPLATES = {
    "UPI": {
        "title": "UPI Async Idempotency & Auto-Reversal Polling",
        "fix": "Implement asynchronous status polling with NPCI U30 timeout handler, configure client-side pending-state UI, and add auto-reversal reconciliation job within 15 minutes of debit.",
        "target_kpi": "Reduce UPI timeout complaints by ≥50% and decrease debit-uncertainty support contacts by 60%",
        "effort_sp": 5,
        "default_effectiveness": 0.70,
        "validation_method": "Compare 7-day pre/post NPCI U30 timeout rates and customer-reported debit uncertainty tickets in Zendesk/IVR.",
    },
    "OTP": {
        "title": "Multi-Carrier SMS Fallback & WhatsApp OTP Routing",
        "fix": "Configure dynamic SMS gateway routing with automated failover from primary vendor to secondary telecom provider, and enable WhatsApp OTP fallback when latency exceeds 15 seconds.",
        "target_kpi": "Reduce OTP failure rate from 18% to <1.5% and eliminate auth drop-offs",
        "effort_sp": 3,
        "default_effectiveness": 0.85,
        "validation_method": "Monitor SMS gateway delivery latency and authentication completion rate across a 7-day telemetry window.",
    },
    "STATEMENT": {
        "title": "Async PDF Rendering & Memory Cache Optimization",
        "fix": "Migrate credit card statement PDF generation to an asynchronous background worker pool with Redis cache layer for high-concurrency billing cycle requests.",
        "target_kpi": "Reduce PDF statement download timeouts to <0.5% during month-end spike",
        "effort_sp": 3,
        "default_effectiveness": 0.80,
        "validation_method": "Monitor HTTP 504 errors on /api/v1/cards/statements during the next month-end billing peak.",
    },
    "QR": {
        "title": "Merchant Dynamic QR Validation & Soundbox Sync",
        "fix": "Introduce offline payload caching and real-time WebSocket confirmation for merchant QR scanning to prevent double debit.",
        "target_kpi": "Reduce merchant QR transaction failures by 65%",
        "effort_sp": 4,
        "default_effectiveness": 0.65,
        "validation_method": "Review QR payment completion telemetry and merchant contact rate.",
    },
    "KYC": {
        "title": "UIDAI e-KYC Timeout Resiliency & OCR Fallback",
        "fix": "Add intelligent retry with exponential backoff on UIDAI Aadhaar OTP verification and allow immediate DigiLocker / offline document upload fallback.",
        "target_kpi": "Increase onboarding completion rate by 25% and reduce KYC support tickets",
        "effort_sp": 5,
        "default_effectiveness": 0.75,
        "validation_method": "Track e-KYC funnel drop-off rate and customer onboarding SLA breaches.",
    },
}


def generate_intervention(
    issue: PrioritizedIssue,
    rca: Optional[Dict[str, Any]] = None,
    custom_effectiveness: Optional[float] = None,
) -> Intervention:
    """
    Generates a high-leverage intervention proposal for a prioritized issue.
    """
    prod_upper = issue.product.upper()
    issue_name_upper = issue.issue_name.upper()

    template = None
    for key, tmpl in INTERVENTION_TEMPLATES.items():
        if key in prod_upper or key in issue_name_upper:
            template = tmpl
            break

    if not template:
        # Generic high-quality engineering proposal
        template = {
            "title": f"Resilience & UX Remediation for {issue.product} {issue.feature}",
            "fix": f"Deploy circuit breakers, add telemetry monitoring, and optimize client error handling for {issue.feature}.",
            "target_kpi": f"Reduce customer complaints related to {issue.product} by ≥50%",
            "effort_sp": issue.engineering_effort_sp,
            "default_effectiveness": 0.65,
            "validation_method": "Evaluate 14-day pre/post telemetry error logs and customer issue recurrence.",
        }

    effectiveness = custom_effectiveness if custom_effectiveness is not None else template["default_effectiveness"]
    expected_var_avoided = round(issue.value_at_risk_inr * effectiveness, 2)

    # P6: Extract evidence-rich fields from RCA for Member 4 transparency
    root_cause_str = (
        rca.get("root_cause_hypothesis")
        if rca
        else f"Operational telemetry and customer complaints indicate failure in {issue.feature}."
    )
    technical_anomaly_str = rca.get("technical_anomaly") if rca else None
    supporting_evidence = rca.get("supporting_evidence", []) if rca else []
    missing_evidence = rca.get("missing_evidence", []) if rca else []

    # Build a richer problem statement using the symptom if available
    symptom = rca.get("symptom", "") if rca else ""
    if symptom:
        problem_stmt = (
            f"Symptom: {symptom} "
            f"Customers experience recurring friction in {issue.journey} ({issue.product} — {issue.feature})."
        )
    else:
        problem_stmt = f"Customers experience recurring friction in {issue.journey} ({issue.product} — {issue.feature})."

    return Intervention(
        intervention_id=f"INT-{issue.issue_id.replace('ISS-', '')}",
        issue_id=issue.issue_id,
        title=template["title"],
        problem_statement=problem_stmt,
        root_cause_hypothesis=root_cause_str,
        recommended_fix=template["fix"],
        owner=issue.owner,
        failure_domain=issue.failure_domain,
        effort_story_points=template["effort_sp"],
        target_kpi=template["target_kpi"],
        expected_effectiveness=effectiveness,
        expected_var_avoided_inr=expected_var_avoided,
        validation_method=template["validation_method"],
        status=InterventionStatus.NOT_STARTED.value,
        created_at=datetime.now(timezone.utc).isoformat(),
        notes=None,
        # P6: Evidence fields passed through to Member 4 contract
        supporting_evidence=supporting_evidence,
        missing_evidence=missing_evidence,
        technical_anomaly=technical_anomaly_str,
    )


def generate_all_interventions(
    backlog: List[PrioritizedIssue],
    rca_list: Optional[List[Dict[str, Any]]] = None,
) -> List[Intervention]:
    """Generates complete intervention proposals for all backlog issues."""
    rca_map = {r.get("issue_id"): r for r in rca_list} if rca_list else {}
    interventions = []
    for issue in backlog:
        interventions.append(
            generate_intervention(
                issue=issue,
                rca=rca_map.get(issue.issue_id),
            )
        )
    return interventions
