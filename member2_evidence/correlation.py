from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from shared.schemas import CustomerIssue, Feedback, EvidenceResult

def parse_iso_timestamp(ts: str) -> datetime:
    """Helper to parse ISO-8601 strings, supporting both Z and non-Z formats."""
    if ts.endswith("Z"):
        ts = ts[:-1]
    return datetime.fromisoformat(ts)

def get_matching_services_for_product(product: str, feature: str) -> List[str]:
    """Maps issue products/features to corresponding telemetry service names."""
    prod_lower = product.lower() if product else ""
    feat_lower = feature.lower() if feature else ""

    services = []
    if "upi" in prod_lower or "upi" in feat_lower:
        services.extend(["UPI_TRANSFER", "QR_PAYMENT"])
    if "qr" in prod_lower or "qr" in feat_lower:
        services.append("QR_PAYMENT")
    if "otp" in prod_lower or "otp" in feat_lower or "auth" in prod_lower or "login" in prod_lower:
        services.append("SMS_OTP")
    if "balance" in prod_lower or "account" in prod_lower:
        services.append("ACCOUNT_BALANCE")
    if "bill" in prod_lower or "payment" in prod_lower:
        services.extend(["BILL_PAYMENT", "UPI_TRANSFER", "QR_PAYMENT"])
        
    # If empty, default to checking all services
    return services

def is_telemetry_anomaly(event: Dict[str, Any]) -> bool:
    """
    Determines if a telemetry event represents an operational anomaly.
    Anomalies include:
    - HTTP statuses indicating errors (>= 400).
    - Latency above standard thresholds (e.g., > 3000ms).
    - Failed transaction switch codes (not NPCI_SUCCESS or SUCCESS).
    """
    http_status = event.get("http_status", 200)
    latency_ms = event.get("latency_ms", 0)
    switch_code = event.get("switch_code", "")

    if http_status >= 400:
        return True
    if latency_ms >= 3000:
        return True
    if switch_code not in ["NPCI_SUCCESS", "SUCCESS", "SUCCESSFUL", ""]:
        return True
        
    return False

def correlate_issue_with_telemetry(
    issue: CustomerIssue,
    feedbacks_dict: Dict[str, Feedback],
    telemetry: List[Dict[str, Any]],
    time_window_minutes: int = 5
) -> EvidenceResult:
    """
    Correlates a CustomerIssue with operational telemetry events.
    
    Parameters:
    - issue: The CustomerIssue cluster to evaluate.
    - feedbacks_dict: A lookup dict of feedback_id -> Feedback object.
    - telemetry: List of telemetry event dicts.
    - time_window_minutes: Max time difference allowed between feedback and telemetry.
    
    Returns:
      EvidenceResult containing EVI, matching events, error codes, and operational anomalies.
    """
    total_feedback = len(issue.feedback_ids)
    if total_feedback == 0:
        return EvidenceResult(
            issue_id=issue.issue_id,
            matching_events=0,
            total_feedback=0,
            evi=0.0,
            error_codes=[],
            operational_anomalies=[]
        )

    # Filter telemetry to only look at anomaly events that match the product's services
    target_services = get_matching_services_for_product(issue.product, issue.feature)
    
    anomaly_events = []
    for event in telemetry:
        if is_telemetry_anomaly(event):
            # If target services are specified, filter by them to avoid noise correlation
            if not target_services or event.get("service") in target_services:
                anomaly_events.append(event)

    correlated_feedback_ids = set()
    matched_telemetry_events = []
    
    # Track error codes and anomaly descriptions
    error_codes_set = set()
    anomalies_summary = []

    for fb_id in issue.feedback_ids:
        fb = feedbacks_dict.get(fb_id)
        if not fb:
            continue
            
        fb_time = parse_iso_timestamp(fb.timestamp)
        
        # Search for any telemetry anomaly in the window
        for event in anomaly_events:
            event_time = parse_iso_timestamp(event["timestamp"])
            time_diff = abs((fb_time - event_time).total_seconds())
            
            if time_diff <= time_window_minutes * 60:
                correlated_feedback_ids.add(fb_id)
                matched_telemetry_events.append(event)
                
                # Capture error status and switch code
                http_status = event.get("http_status")
                switch_code = event.get("switch_code")
                
                if http_status and http_status >= 400:
                    error_codes_set.add(f"HTTP_{http_status}")
                if switch_code and switch_code not in ["NPCI_SUCCESS", "SUCCESS"]:
                    error_codes_set.add(switch_code)
                    
                # Format a concise summary of the anomaly
                service = event.get("service", "UNKNOWN")
                err_desc = f"{service}: HTTP {http_status} ({switch_code}) with latency {event.get('latency_ms')}ms"
                if err_desc not in anomalies_summary:
                    anomalies_summary.append(err_desc)

    matching_events = len(correlated_feedback_ids)
    evi = round((matching_events / total_feedback) * 100.0, 1)

    # Limit summary lists to prevent massive JSON payloads
    error_codes = sorted(list(error_codes_set))[:10]
    operational_anomalies = anomalies_summary[:10]

    return EvidenceResult(
        issue_id=issue.issue_id,
        matching_events=matching_events,
        total_feedback=total_feedback,
        evi=evi,
        error_codes=error_codes,
        operational_anomalies=operational_anomalies
    )
