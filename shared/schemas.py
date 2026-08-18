from pydantic import BaseModel, Field
from typing import List, Optional

class Feedback(BaseModel):
    id: str = Field(..., description="Unique feedback ID")
    channel: str = Field(..., description="Ingestion channel: ivr, zendesk, or play_store")
    timestamp: str = Field(..., description="ISO timestamp of the feedback")
    text: str = Field(..., description="Raw text input from the customer")
    sanitized_text: str = Field("", description="PII-sanitized text content")
    pii_detected: bool = Field(False, description="Flag indicating if PII was detected and redacted")
    pii_types: List[str] = Field(default_factory=list, description="List of detected PII types (e.g. ACCOUNT_NUMBER)")
    sanitization_count: int = Field(0, description="Total number of redacted occurrences")

class CustomerIssue(BaseModel):
    issue_id: str = Field(..., description="Unique issue cluster ID")
    issue_name: str = Field(..., description="Human-readable title representing the issue cluster")
    feedback_ids: List[str] = Field(..., description="List of feedback IDs belonging to this cluster")
    channels: List[str] = Field(..., description="Unique channels from which feedback in this cluster originated")
    journey: str = Field(..., description="Mapped customer journey stage")
    product: str = Field(..., description="Mapped product line")
    feature: str = Field(..., description="Mapped specific feature")
    recurrence_score: float = Field(0.0, description="Calculated recurrence score based on volume and trends")

class EvidenceResult(BaseModel):
    issue_id: str = Field(..., description="Reference to the customer issue")
    matching_events: int = Field(..., description="Number of correlated telemetry events")
    total_feedback: int = Field(..., description="Total feedback records in this issue")
    evi: float = Field(..., description="Evidence Value Index (percentage or confidence score)")
    error_codes: List[str] = Field(..., description="List of unique error codes correlated with this issue")
    operational_anomalies: List[str] = Field(default_factory=list, description="List of observed operational anomalies")

class RCAResult(BaseModel):
    issue_id: str = Field(..., description="Reference to the customer issue")
    symptom: str = Field(..., description="Description of the symptom observed")
    technical_anomaly: str = Field(..., description="Summary of the technical anomaly from telemetry")
    root_cause_hypothesis: str = Field(..., description="Hypothesized root cause")
    confidence: float = Field(..., description="Confidence score (0.0 to 1.0) of the hypothesis")
    supporting_evidence: List[str] = Field(..., description="Evidence elements supporting the hypothesis")
    missing_evidence: List[str] = Field(..., description="Evidence elements missing but desirable")
    validation_action: str = Field(..., description="Recommended action to validate this hypothesis")

class ImpactAssessment(BaseModel):
    issue_id: str = Field(..., description="Reference to the customer issue")
    value_at_risk_inr: float = Field(..., description="Estimated value at risk in INR")
    affected_customers: int = Field(..., description="Count of affected customers")
    affected_transactions: int = Field(..., description="Count of affected transactions")
    severity: int = Field(..., description="Issue severity scale (e.g. 1 to 5)")
    recurrence_multiplier: float = Field(..., description="Multiplier based on trend and volume velocity")

class Intervention(BaseModel):
    intervention_id: str = Field(..., description="Unique intervention ID")
    issue_id: str = Field(..., description="Reference to the customer issue")
    title: str = Field(..., description="Actionable title of the intervention")
    owner: str = Field(..., description="Assigned team/owner")
    effort_story_points: int = Field(..., description="Estimated engineering effort in story points")
    target_kpi: str = Field(..., description="Target KPI for measuring success")
    expected_effectiveness: float = Field(..., description="Expected reduction factor (0.0 to 1.0)")
    status: str = Field("PENDING", description="Status of the intervention: PENDING, IMPLEMENTED, VALIDATED")

class Outcome(BaseModel):
    intervention_id: str = Field(..., description="Reference to the intervention")
    pre_metric: float = Field(..., description="Metric value prior to the intervention")
    post_metric: float = Field(..., description="Metric value post intervention")
    target_metric: float = Field(..., description="Target metric value to hit")
    improvement_pct: float = Field(..., description="Percentage improvement achieved")
    status: str = Field(..., description="Outcome status: VALIDATED, LEARNED")
