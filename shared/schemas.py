from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

@dataclass
class Feedback:
    id: str
    channel: str
    timestamp: str  # ISO-8601 string, e.g. "2026-08-18T10:15:30Z"
    text: str
    sanitized_text: str
    pii_detected: bool
    pii_types: List[str] = field(default_factory=list)
    sanitization_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'Feedback':
        return cls(**d)

@dataclass
class CustomerIssue:
    issue_id: str
    issue_name: str
    feedback_ids: List[str]
    channels: List[str]
    journey: str
    product: str
    feature: str
    recurrence_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'CustomerIssue':
        return cls(**d)

@dataclass
class EvidenceResult:
    issue_id: str
    matching_events: int
    total_feedback: int
    evi: float  # e.g., 83.8
    error_codes: List[str] = field(default_factory=list)
    operational_anomalies: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'EvidenceResult':
        return cls(**d)

@dataclass
class RCAResult:
    issue_id: str
    symptom: str
    technical_anomaly: str
    root_cause_hypothesis: str
    confidence: float  # e.g. 0.84
    supporting_evidence: List[str] = field(default_factory=list)
    missing_evidence: List[str] = field(default_factory=list)
    validation_action: str = ""
    failure_domain: str = "Internal Platform"  # e.g., "Product / Client", "Internal Platform", "External Dependency", "Process / Operations"
    evidence_classification: str = "HYPOTHESIS"  # OBSERVED, CORRELATED, HYPOTHESIS, ESTIMATED, SIMULATED, VALIDATED

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'RCAResult':
        return cls(**d)

@dataclass
class ImpactAssessment:
    issue_id: str
    value_at_risk_inr: float
    affected_customers: int
    affected_transactions: int
    severity: int  # 1 to 5
    recurrence_multiplier: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'ImpactAssessment':
        return cls(**d)

@dataclass
class Intervention:
    intervention_id: str
    issue_id: str
    title: str
    owner: str
    effort_story_points: int
    target_kpi: str
    expected_effectiveness: float  # e.g., 0.70
    status: str = "NOT STARTED"  # NOT STARTED, IN PROGRESS, IMPLEMENTED, VALIDATING, VALIDATED, FAILED, PARTIALLY EFFECTIVE

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'Intervention':
        return cls(**d)

@dataclass
class Outcome:
    intervention_id: str
    pre_metric: float
    post_metric: float
    target_metric: float
    improvement_pct: float
    status: str  # e.g., "VALIDATED", "FAILED", "PARTIALLY EFFECTIVE"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'Outcome':
        return cls(**d)
