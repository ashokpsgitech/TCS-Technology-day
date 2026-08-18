"""
BankPulse AI - Outcome-Based Intervention Calibration Engine (Member 3F)  [P5]

Previously named "AI Learning Loop". Renamed to reflect accurate terminology:
This module implements historical intervention memory and outcome-driven effectiveness
calibration — NOT a trainable ML model.

Accurate description for presentations:
  "Outcome-Based Intervention Calibration"

What it does:
  - Stores past intervention outcomes as structured records
  - Matches similar past cases by journey, failure domain, and product
  - Blends empirical historical effectiveness (70%) with prior baseline (30%)
  - Generates evidence-driven calibration insights for future interventions

What it does NOT do:
  - Does NOT train any neural network or gradient model
  - Does NOT update weights or embeddings
  - Does NOT perform online learning
"""


from typing import List, Dict, Any, Optional
import json
import os
from shared.schemas import HistoricalIntervention, Outcome, Intervention, CustomerIssue
from shared.constants import InterventionStatus, DISCLAIMER_SYNTHETIC


# Seed historical interventions representing real-world banking operational precedents
DEFAULT_HISTORICAL_DATA: List[Dict[str, Any]] = [
    {
        "history_id": "HIST-001",
        "issue_type": "UPI Timeout & Debit Uncertainty",
        "journey": "Fund Transfer & Payments",
        "failure_domain": "External Dependency",
        "root_cause_category": "GATEWAY_TIMEOUT",
        "intervention_type": "Async status polling + auto-reversal job",
        "effort_sp": 5,
        "expected_effectiveness": 0.70,
        "actual_effectiveness": 0.63,
        "outcome_status": "VALIDATED",
        "pre_metric_value": 1284.0,
        "post_metric_value": 472.0,
        "kpi_name": "Monthly UPI Timeout Complaints",
        "notes": "Retry + auto-reversal reduced customer debit complaints by 63.2% within 14 days.",
        "is_synthetic": True,
    },
    {
        "history_id": "HIST-002",
        "issue_type": "SMS OTP Delivery Latency",
        "journey": "Authentication & Security",
        "failure_domain": "External Dependency",
        "root_cause_category": "SMS_GATEWAY_OUTAGE",
        "intervention_type": "Multi-telecom dynamic failover + WhatsApp fallback",
        "effort_sp": 3,
        "expected_effectiveness": 0.85,
        "actual_effectiveness": 0.88,
        "outcome_status": "VALIDATED",
        "pre_metric_value": 850.0,
        "post_metric_value": 102.0,
        "kpi_name": "Auth Timeout Tickets",
        "notes": "Secondary route fallback reduced OTP delivery drop-offs by 88%.",
        "is_synthetic": True,
    },
    {
        "history_id": "HIST-003",
        "issue_type": "Statement PDF Download Timeout",
        "journey": "Cards & Account Services",
        "failure_domain": "Internal Platform",
        "root_cause_category": "HIGH_CONCURRENCY_LATENCY",
        "intervention_type": "Async worker pool + Redis statement cache",
        "effort_sp": 3,
        "expected_effectiveness": 0.80,
        "actual_effectiveness": 0.76,
        "outcome_status": "VALIDATED",
        "pre_metric_value": 410.0,
        "post_metric_value": 98.0,
        "kpi_name": "Billing Peak 504 Errors",
        "notes": "Redis cache reduced month-end statement download failures by 76%.",
        "is_synthetic": True,
    },
    {
        "history_id": "HIST-004",
        "issue_type": "e-KYC Document Upload Failure",
        "journey": "Onboarding & e-KYC",
        "failure_domain": "External Dependency",
        "root_cause_category": "THIRD_PARTY_API_TIMEOUT",
        "intervention_type": "DigiLocker alternate flow + client-side compression",
        "effort_sp": 5,
        "expected_effectiveness": 0.75,
        "actual_effectiveness": 0.52,
        "outcome_status": "PARTIALLY EFFECTIVE",
        "pre_metric_value": 620.0,
        "post_metric_value": 298.0,
        "kpi_name": "KYC Drop-off Rate",
        "notes": "Client compression helped, but UIDAI gateway latency still caused occasional 504s.",
        "is_synthetic": True,
    },
]


class InterventionCalibrationEngine:
    """
    Outcome-Based Intervention Calibration Engine.

    Manages historical intervention records and calibrates effectiveness estimates
    based on empirical past outcomes. Uses a 70/30 blend of historical evidence
    versus prior baseline effectiveness.

    This is calibration, not ML training — all logic is deterministic and auditable.
    """

    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = storage_path
        self.history: List[HistoricalIntervention] = []
        self._load_history()

    def _load_history(self):
        """Loads historical records from disk or initializes defaults."""
        if self.storage_path and os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.history = [HistoricalIntervention(**item) for item in data]
                    return
            except Exception:
                pass

        self.history = [HistoricalIntervention(**item) for item in DEFAULT_HISTORICAL_DATA]

    def save_history(self):
        """Persists historical records to disk if storage path is configured."""
        if self.storage_path:
            os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump([h.model_dump() for h in self.history], f, indent=2)

    def find_similar_interventions(
        self,
        journey: Optional[str] = None,
        failure_domain: Optional[str] = None,
        product: Optional[str] = None,
    ) -> List[HistoricalIntervention]:
        """Finds matching past interventions by journey, failure domain, or product."""
        matches = []
        for rec in self.history:
            score = 0
            if journey and journey.lower() in rec.journey.lower():
                score += 2
            if failure_domain and failure_domain.lower() in rec.failure_domain.lower():
                score += 1
            if product and product.lower() in rec.issue_type.lower():
                score += 3
            if score > 0:
                matches.append((score, rec))

        matches.sort(key=lambda x: x[0], reverse=True)
        return [m[1] for m in matches]

    def calibrate_effectiveness(
        self,
        journey: str,
        failure_domain: str,
        product: str,
        baseline_effectiveness: float = 0.70,
    ) -> Dict[str, Any]:
        """
        Calibrates the expected intervention effectiveness based on past empirical outcomes.
        Returns calibrated effectiveness and an explainable learning statement.
        """
        similar = self.find_similar_interventions(journey, failure_domain, product)
        
        if not similar:
            return {
                "calibrated_effectiveness": baseline_effectiveness,
                "confidence_in_estimate": "MODERATE (Prior Baseline)",
                "learning_insight": f"No direct historical precedents in memory. Using default baseline effectiveness of {int(baseline_effectiveness * 100)}%.",
                "precedent_count": 0,
            }

        actual_rates = [rec.actual_effectiveness for rec in similar]
        avg_actual = sum(actual_rates) / len(actual_rates)

        # Blend prior baseline (30% weight) with empirical history (70% weight)
        calibrated = round((baseline_effectiveness * 0.30) + (avg_actual * 0.70), 2)
        top_precedent = similar[0]

        learning_insight = (
            f"Historical precedent ({top_precedent.issue_type}) achieved "
            f"{int(top_precedent.actual_effectiveness * 100)}% actual resolution "
            f"via '{top_precedent.intervention_type}'. "
            f"Calibrated future effectiveness is {int(calibrated * 100)}%."
        )

        return {
            "calibrated_effectiveness": calibrated,
            "confidence_in_estimate": "HIGH (Empirically Calibrated)",
            "learning_insight": learning_insight,
            "precedent_count": len(similar),
            "top_precedent": top_precedent.model_dump(),
        }

    def record_outcome(self, outcome: Outcome, intervention: Intervention, issue: CustomerIssue):
        """
        Records a newly validated outcome into the learning history store.
        """
        actual_eff = round(min(1.0, max(0.0, outcome.improvement_pct / 100.0)), 2)
        new_hist = HistoricalIntervention(
            history_id=f"HIST-{len(self.history) + 1:03d}",
            issue_type=issue.issue_name,
            journey=issue.journey,
            failure_domain=intervention.failure_domain,
            root_cause_category=intervention.title,
            intervention_type=intervention.recommended_fix,
            effort_sp=intervention.effort_story_points,
            expected_effectiveness=intervention.expected_effectiveness,
            actual_effectiveness=actual_eff,
            outcome_status=outcome.status,
            pre_metric_value=outcome.pre_metric,
            post_metric_value=outcome.post_metric,
            kpi_name=outcome.kpi_name,
            notes=outcome.learning_insight,
            is_synthetic=True,
        )
        self.history.append(new_hist)
        self.save_history()
        return new_hist


# Backward-compatibility alias — existing code using HistoricalLearningEngine still works
HistoricalLearningEngine = InterventionCalibrationEngine
