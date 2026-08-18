from typing import List

def calculate_confidence(
    evi: float,
    total_feedback: int,
    error_codes: List[str],
    has_incident_signature: bool = False
) -> float:
    """
    Calculates the confidence score of a Root-Cause Hypothesis.
    
    Parameters:
    - evi: The Evidence Verification Index (0.0 to 100.0)
    - total_feedback: Number of customer complaints in the cluster
    - error_codes: List of unique error codes identified in telemetry
    - has_incident_signature: True if a known incident signature is active (e.g., NPCI outage)
    
    Returns:
    - A confidence score between 0.0 and 1.0.
    """
    if total_feedback <= 0 or evi <= 0.0:
        return 0.0

    # 1. Base EVI contribution (EVI represents the percentage of corroborated events)
    base_confidence = evi / 100.0

    # 2. Volume Penalty (low sample size degrades confidence)
    # If we have 10 or more feedbacks, we have full confidence in the sample size.
    # Otherwise, scale down linearly to 0.2 (minimum volume factor).
    volume_factor = min(1.0, max(0.2, total_feedback / 10.0))

    # 3. Anomaly Signature Strength
    # Standard banking error codes or HTTP status codes provide a stronger diagnostic signature.
    has_strong_code = any(
        code in ["NPCI_U30", "NPCI_U69", "HTTP_504", "SMS_GATEWAY_TIMEOUT", "DB_LOCK_TIMEOUT"]
        for code in error_codes
    )
    
    if has_incident_signature or has_strong_code:
        anomaly_factor = 1.0
    else:
        # Generic errors (e.g. system exception, http 500, simple latency)
        # receive a small discount because they are less specific
        anomaly_factor = 0.85

    # Calculate final confidence
    confidence = base_confidence * volume_factor * anomaly_factor

    # Cap between 0.0 and 1.0, round to 2 decimals
    return round(max(0.0, min(confidence, 1.0)), 2)
