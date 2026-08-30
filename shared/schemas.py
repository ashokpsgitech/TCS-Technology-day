"""
BankPulse AI - Shared Contracts and Data Schemas
Strict typed models for all 4 members: Feedback, Issues, Evidence, RCA, Impact, Backlog, Interventions, Simulations, Outcomes.

Schema version: 2.0 — Pre-Integration Hardened
Changes from v1.0:
  - ImpactAssessment: added data_provenance field (REAL | ESTIMATED | SIMULATED)
  - PriorityScoreBreakdown: added problem_priority_score and decision_confidence_score (two-dimensional model)
  - PrioritizedIssue: added data_provenance and why_not_ranked_higher fields
  - Intervention: added supporting_evidence, missing_evidence, technical_anomaly for evidence-awareness
  - SimulationResult: added severity_unchanged=True (P4 fix)
  - CustomerIssue: removed recurrence_score — recurrence ownership clarified to Member 3
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from shared.constants import (
    CustomerJourney,
    FailureDomain,
    EvidenceTag,
    InterventionStatus,
    DISCLAIMER_SYNTHETIC,
)


# ==========================================
# MEMBER 1 SCHEMAS - Customer Feedback & Issues
# ==========================================

class Feedback(BaseModel):
    id: str
    channel: str  # "zendesk", "play_store", "ivr"
    timestamp: str
    text: str
    sanitized_text: Optional[str] = None
    pii_detected: bool = False
    pii_types: List[str] = Field(default_factory=list)
    customer_id: Optional[str] = None
    rating: Optional[int] = None
    sanitization_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class CustomerIssue(BaseModel):
    issue_id: str
    issue_name: str
    feedback_ids: List[str] = Field(default_factory=list)
    channels: List[str] = Field(default_factory=list)
    journey: str
    product: str
    feature: str
    feedback_count: int = 0
    recurrence_score: Optional[float] = None
    summary: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


# ==========================================
# MEMBER 2 SCHEMAS - Evidence & RCA
# ==========================================

class EvidenceResult(BaseModel):
    issue_id: str
    matching_events: int
    total_feedback: int
    evi: float  # Evidence Verification Index % (0 - 100)
    error_codes: List[str] = Field(default_factory=list)
    avg_latency_ms: Optional[float] = None
    operational_anomalies: List[str] = Field(default_factory=list)
    failure_domain: str = FailureDomain.INTERNAL_PLATFORM.value
    evidence_tag: str = EvidenceTag.CORRELATED.value
    evidence_classification: Optional[str] = None

    def model_post_init(self, __context: Any) -> None:
        if self.evidence_classification and not self.evidence_tag:
            self.evidence_tag = self.evidence_classification
        elif self.evidence_tag and not self.evidence_classification:
            self.evidence_classification = self.evidence_tag

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class RCAResult(BaseModel):
    issue_id: str
    symptom: str
    technical_anomaly: str
    root_cause_hypothesis: str
    confidence: float  # 0.0 to 1.0 (e.g. 0.84 for 84%)
    supporting_evidence: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    validation_action: str
    failure_domain: str = FailureDomain.INTERNAL_PLATFORM.value
    evidence_tag: str = EvidenceTag.HYPOTHESIS.value
    evidence_classification: Optional[str] = None

    def model_post_init(self, __context: Any) -> None:
        if self.evidence_classification and not self.evidence_tag:
            self.evidence_tag = self.evidence_classification
        elif self.evidence_tag and not self.evidence_classification:
            self.evidence_classification = self.evidence_tag

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


# ==========================================
# MEMBER 3 SCHEMAS - Business Decision Engine
# ==========================================

class ImpactAssessment(BaseModel):
    issue_id: str
    affected_transactions: int = 0
    affected_customers: int = 0
    transaction_value_inr: float = 0.0
    support_cost_inr: float = 0.0
    revenue_exposure_inr: float = 0.0
    downstream_loss_inr: float = 0.0
    value_at_risk_inr: float = 0.0
    severity: int = 3  # 1 to 5
    customer_impact_score: float = 0.0  # 0 to 100
    operational_impact_score: float = 0.0  # 0 to 100
    recurrence_multiplier: float = 1.0
    repeat_contact_rate: float = 0.0
    trend_7d_velocity: float = 1.0
    acceleration: float = 1.0
    is_synthetic_estimate: bool = True
    disclaimer: str = DISCLAIMER_SYNTHETIC
    # P3: Explicit data provenance — REAL (from Member 1 records), ESTIMATED (fallback), SIMULATED (what-if)
    data_provenance: Literal["REAL", "ESTIMATED", "SIMULATED"] = "ESTIMATED"


class PriorityScoreBreakdown(BaseModel):
    issue_id: str
    raw_var_inr: float
    normalized_var: float         # 0 to 100 scale
    severity: int                 # 1 to 5 scale
    recurrence_multiplier: float  # 1.0 to 3.0 scale
    evidence_confidence: float    # 0.0 to 1.0 — from Member 2 RCA confidence
    expected_effectiveness: float # 0.0 to 1.0 — intervention effectiveness estimate
    engineering_effort_sp: int    # Story points (min 1)
    priority_score: float         # Combined ranking score

    # P2: Two-dimensional scoring
    # Problem Priority answers: "How severe/urgent is this problem?"
    # Formula: (NormalizedVaR × Severity × Recurrence) / Effort
    # Does NOT include evidence confidence — a catastrophic issue stays high-priority even with low RCA confidence
    problem_priority_score: float = 0.0

    # Decision Confidence answers: "How confident are we the proposed fix will work?"
    # Formula: Evidence Confidence × Expected Effectiveness  (0.0 to 1.0)
    decision_confidence_score: float = 0.0


class HumanOverride(BaseModel):
    override_id: str
    issue_id: str
    original_rank: int
    override_rank: int
    original_priority_score: float
    override_priority_score: Optional[float] = None
    original_owner: Optional[str] = None
    override_owner: Optional[str] = None
    reason: str
    author: str
    timestamp: str


class PrioritizedIssue(BaseModel):
    rank: int
    issue_id: str
    issue_name: str
    journey: str
    product: str
    feature: str
    failure_domain: str
    affected_customers: int
    recurrence_multiplier: float
    evi: float
    evidence_confidence: float
    value_at_risk_inr: float
    severity: int
    engineering_effort_sp: int
    priority_score: float
    owner: str
    status: str = "OPEN"
    score_breakdown: PriorityScoreBreakdown
    why_ranked_here: str
    what_could_move_it_up: List[str] = Field(default_factory=list)
    what_could_move_it_down: List[str] = Field(default_factory=list)
    is_overridden: bool = False
    override_details: Optional[HumanOverride] = None
    # P3: Propagated from ImpactAssessment — never hidden from Member 4
    data_provenance: Literal["REAL", "ESTIMATED", "SIMULATED"] = "ESTIMATED"
    # P7: "Why not #1?" — comparative explainability for rank 2+
    why_not_ranked_higher: Optional[str] = None


class Intervention(BaseModel):
    intervention_id: str
    issue_id: str
    title: str
    problem_statement: str
    root_cause_hypothesis: str
    recommended_fix: str
    owner: str
    failure_domain: str
    effort_story_points: int
    target_kpi: str
    expected_effectiveness: float
    expected_var_avoided_inr: float
    validation_method: str
    status: str = InterventionStatus.NOT_STARTED.value
    created_at: str
    notes: Optional[str] = None
    # P6: Evidence-awareness — carry RCA evidence into the intervention contract for Member 4
    supporting_evidence: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    technical_anomaly: Optional[str] = None


class SimulationInput(BaseModel):
    issue_id: str
    expected_reduction_pct: float = 60.0
    effort_story_points: int = 5
    implementation_days: int = 7
    expected_recurrence_reduction_pct: Optional[float] = None
    expected_support_reduction_pct: Optional[float] = None


class SimulationResult(BaseModel):
    simulation_id: str
    issue_id: str
    current_rank: int
    projected_rank: int
    current_var_inr: float
    projected_var_inr: float
    potential_exposure_avoided_inr: float
    current_priority_score: float
    projected_priority_score: float
    complaint_reduction_pct: float
    support_contacts_avoided: int
    support_cost_saved_inr: float
    engineering_cost_inr: float
    estimated_roi_multiplier: float
    simulation_label: str = EvidenceTag.SIMULATED.value
    disclaimer: str = DISCLAIMER_SYNTHETIC
    # P4: Severity is a characteristic of remaining harm, not complaint volume — never auto-reduced
    severity_unchanged: bool = True


class HistoricalIntervention(BaseModel):
    history_id: str
    issue_type: str
    journey: str
    failure_domain: str
    root_cause_category: str
    intervention_type: str
    effort_sp: int
    expected_effectiveness: float
    actual_effectiveness: float
    outcome_status: str
    pre_metric_value: float
    post_metric_value: float
    kpi_name: str
    notes: str
    is_synthetic: bool = True


class Outcome(BaseModel):
    outcome_id: str
    intervention_id: str
    issue_id: str
    kpi_name: str
    pre_metric: float
    post_metric: float
    target_metric: float
    improvement_pct: float
    target_achievement_pct: float
    status: str  # VALIDATED, PARTIALLY EFFECTIVE, FAILED
    requires_rca_reinvestigation: bool = False
    measured_at: str
    learning_insight: str



