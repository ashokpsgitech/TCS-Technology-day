"""
BankPulse AI - Business Impact & Value-at-Risk Engine (Member 3B)
Calculates multi-dimensional financial impact, customer severity impact, operational workload impact,
and composite Value-at-Risk (VaR) in INR (₹) with transparent synthetic assumption disclaimers.
"""

from typing import Dict, Any, List, Optional
from shared.schemas import ImpactAssessment, CustomerIssue, EvidenceResult
from shared.constants import (
    CustomerJourney,
    DEFAULT_COST_PER_SUPPORT_CONTACT_INR,
    DEFAULT_FEE_MARGIN_RATE,
    DEFAULT_CUSTOMER_LTV_INR,
    DISCLAIMER_SYNTHETIC,
)
from member3_decision.recurrence import calculate_recurrence


# Product baseline average transaction ticket sizes (INR ₹)
AVG_TICKET_SIZES = {
    "UPI": 3500.0,
    "QR": 1200.0,
    "IMPS": 15000.0,
    "NEFT": 45000.0,
    "CARDS": 8500.0,
    "BILL_PAYMENT": 1800.0,
    "FASTAG": 1000.0,
    "STATEMENTS": 0.0,
    "ONBOARDING": 500.0,
    "AUTH": 0.0,
}

# Journey criticality weights (1.0 to 1.5)
JOURNEY_CRITICALITY = {
    CustomerJourney.FUND_TRANSFER.value: 1.5,
    CustomerJourney.AUTHENTICATION.value: 1.4,
    CustomerJourney.ONBOARDING.value: 1.3,
    CustomerJourney.CARDS_ACCOUNTS.value: 1.2,
    CustomerJourney.BILL_PAYMENTS.value: 1.1,
    CustomerJourney.SETTLEMENT.value: 1.3,
    CustomerJourney.CUSTOMER_SUPPORT.value: 1.0,
}


def calculate_business_impact(
    issue: Dict[str, Any],
    evidence: Optional[Dict[str, Any]] = None,
    feedback_records: Optional[List[Dict[str, Any]]] = None,
    transactions: Optional[List[Dict[str, Any]]] = None,
    cost_per_support_contact: float = DEFAULT_COST_PER_SUPPORT_CONTACT_INR,
    reference_timestamp: Optional[str] = None,
) -> ImpactAssessment:
    """
    Computes financial impact, customer impact, operational workload, and composite Value-at-Risk (VaR).

    Value-at-Risk = Affected Transaction Value + Revenue Exposure + Support Cost + Downstream Loss

    Note: All estimated values are explicitly marked with disclaimer.
    """
    issue_id = issue.get("issue_id", "ISS-000")
    product_str = (issue.get("product") or "").upper()
    journey_str = issue.get("journey") or CustomerJourney.FUND_TRANSFER.value
    feedback_count = issue.get("feedback_count", len(feedback_records) if feedback_records else 20)

    # 1. Recurrence metrics
    rec_metrics = calculate_recurrence(
        issue_id=issue_id,
        feedback_records=feedback_records,
        reference_timestamp=reference_timestamp,
        default_total=feedback_count,
        default_unique=max(1, int(feedback_count * 0.9)),
        channels=issue.get("channels", ["zendesk", "play_store", "ivr"]),
    )
    affected_customers = rec_metrics["unique_customers"]
    recurrence_multiplier = rec_metrics["recurrence_multiplier"]

    # 2. Transaction Value Exposure Calculation
    transaction_value_inr = 0.0
    affected_transactions_count = 0

    if transactions:
        # Sum actual affected transactions from ingested data
        for txn in transactions:
            if txn.get("status", "").upper() in ["FAILED", "TIMEOUT", "PENDING", "DEBITED_UNCERTAIN"]:
                transaction_value_inr += float(txn.get("amount_inr", 0.0))
                affected_transactions_count += 1
    
    # If no explicit transaction list provided or zero, use product ticket size * scaled multiplier
    if transaction_value_inr == 0.0:
        # Determine average ticket size
        ticket_size = 3500.0  # default
        for prod_key, size in AVG_TICKET_SIZES.items():
            if prod_key in product_str:
                ticket_size = size
                break
        
        # Correlate matching operational events or scale by feedback volume
        matching_events = evidence.get("matching_events", 0) if evidence else 0
        tx_multiplier = max(matching_events * 8, feedback_count * 12) if matching_events > 0 else (feedback_count * 10)
        affected_transactions_count = max(1, tx_multiplier)
        transaction_value_inr = round(affected_transactions_count * ticket_size, 2)

    # 3. Support & Contact Center Operational Cost
    # Each feedback/complaint in Zendesk/IVR/Play Store represents contact center workload
    support_cost_inr = round(feedback_count * cost_per_support_contact, 2)

    # 4. Revenue Exposure / Abandonment Loss
    # Fee margin at risk from abandoned or failed transactions (e.g. 1.5% merchant discount/interchange fee)
    abandonment_factor = 0.40  # 40% of failed high-friction payments abandon permanently
    revenue_exposure_inr = round(transaction_value_inr * DEFAULT_FEE_MARGIN_RATE * abandonment_factor, 2)

    # 5. Downstream Loss (Churn Risk / Reversal overhead)
    # 3% of severely affected customers churn; customer LTV ~ ₹5,000
    churn_probability = 0.03
    downstream_loss_inr = round(affected_customers * churn_probability * DEFAULT_CUSTOMER_LTV_INR, 2)

    # 6. Composite Value-at-Risk (VaR)
    # VaR is total business capital and exposure at risk
    value_at_risk_inr = round(
        transaction_value_inr + revenue_exposure_inr + support_cost_inr + downstream_loss_inr,
        2
    )

    # 7. Customer Severity (1 to 5)
    # Higher for payment debited without receipt, security/auth issues, and high customer volume
    if "DEBIT" in issue.get("issue_name", "").upper() or "TIMEOUT" in issue.get("issue_name", "").upper():
        severity = 5
    elif "OTP" in product_str or "AUTH" in journey_str.upper() or "SECURITY" in journey_str.upper():
        severity = 4 if affected_customers > 50 else 3
    elif "STATEMENT" in product_str or "DISPLAY" in issue.get("feature", "").upper():
        severity = 2
    else:
        severity = 3

    # Apply journey criticality
    crit_weight = JOURNEY_CRITICALITY.get(journey_str, 1.0)
    customer_impact_score = round(min(100.0, (severity * 16.0 * crit_weight) + min(20.0, affected_customers * 0.2)), 1)
    operational_impact_score = round(min(100.0, (feedback_count * 1.5) + (rec_metrics["repeat_contact_rate"] * 40.0)), 1)

    return ImpactAssessment(
        issue_id=issue_id,
        affected_transactions=affected_transactions_count,
        affected_customers=affected_customers,
        transaction_value_inr=transaction_value_inr,
        support_cost_inr=support_cost_inr,
        revenue_exposure_inr=revenue_exposure_inr,
        downstream_loss_inr=downstream_loss_inr,
        value_at_risk_inr=value_at_risk_inr,
        severity=severity,
        customer_impact_score=customer_impact_score,
        operational_impact_score=operational_impact_score,
        recurrence_multiplier=recurrence_multiplier,
        repeat_contact_rate=rec_metrics["repeat_contact_rate"],
        trend_7d_velocity=rec_metrics["trend_7d_velocity"],
        acceleration=rec_metrics["acceleration"],
        is_synthetic_estimate=True,
        disclaimer=DISCLAIMER_SYNTHETIC,
        # P3: Propagate data provenance from recurrence calculation
        # "REAL" if actual feedback records were processed; "ESTIMATED" if using fallback heuristics
        data_provenance=rec_metrics.get("data_provenance", "ESTIMATED"),
    )
