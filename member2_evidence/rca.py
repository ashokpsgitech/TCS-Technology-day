import os
import json
import urllib.request
from typing import List, Dict, Any, Optional
from shared.schemas import CustomerIssue, EvidenceResult, RCAResult
from member2_evidence.confidence import calculate_confidence

def generate_rca_fallback(issue: CustomerIssue, evidence: EvidenceResult) -> RCAResult:
    """
    Deterministic template-based rule engine to generate root-cause hypotheses
    when no LLM API credentials are provided.
    """
    prod_lower = issue.product.lower() if issue.product else ""
    feat_lower = issue.feature.lower() if issue.feature else ""
    errors = evidence.error_codes
    
    # Defaults
    symptom = f"Customers report issues with {issue.product or 'system functionality'} affecting {issue.feature or 'application component'}."
    technical_anomaly = f"Anomalous telemetry events correlate with {evidence.matching_events} out of {evidence.total_feedback} customer complaints."
    hypothesis = "The issue appears to be caused by a generic system anomaly or latency spike."
    failure_domain = "Internal Platform"
    supporting_evidence = [
        f"{evidence.matching_events} complaints occurred within the time window of telemetry exceptions.",
    ]
    missing_evidence = ["Full microservice logs", "Detailed system resource metrics (CPU/Memory)"]
    validation_action = "Review server application logs and check connection metrics."
    
    # 1. UPI Payment Timeout Scenario
    if "upi" in prod_lower or "qr" in prod_lower:
        symptom = "Customers report UPI transactions timing out after debit or showing pending status without resolution."
        if any(e in ["NPCI_U30", "NPCI_U69", "HTTP_504"] for e in errors):
            technical_anomaly = f"NPCI/Partner bank gateway timeout codes ({', '.join(errors)}) and high response latency (>12s) correlate with {evidence.matching_events} complaints."
            hypothesis = "Partner bank switch or NPCI central gateway timeout is preventing timely transaction confirmation."
            failure_domain = "External Dependency"
            supporting_evidence = [
                f"{evidence.matching_events} customer complaints match NPCI timeout errors.",
                "NPCI gateway latency exceeded the standard SLA threshold.",
                "Specific error code signature (NPCI_U30/NPCI_U69/HTTP_504) detected."
            ]
            missing_evidence = ["Partner bank switch logs", "NPCI network connection traces"]
            validation_action = "Coordinate with partner bank network team and run reconciliation scripts."
        else:
            technical_anomaly = f"Internal UPI processor service returned HTTP 500 error codes correlating with {evidence.matching_events} complaints."
            hypothesis = "Internal UPI processor application encountered a database lock or thread pool exhaustion under load."
            failure_domain = "Internal Platform"
            supporting_evidence = [
                f"{evidence.matching_events} complaints correlate with internal 500 database lock anomalies."
            ]
            missing_evidence = ["Database deadlock statistics during the incident window"]
            validation_action = "Inspect UPI transaction database locking history and pool size."

    # 2. OTP Gateway Failure Scenario
    elif "otp" in prod_lower or "otp" in feat_lower or "sms" in prod_lower:
        symptom = "Customers report not receiving OTP SMS codes or receiving them past the standard expiration window."
        if any("SMS" in e or "504" in e for e in errors):
            technical_anomaly = f"SMS Gateway timeout and latency (>60s) on SMS delivery endpoints correlate with {evidence.matching_events} complaints."
            hypothesis = "Third-party SMS delivery gateway (e.g. SMS_GUPSHUP) is experiencing high queues or network outage."
            failure_domain = "External Dependency"
            supporting_evidence = [
                f"{evidence.matching_events} complaints match SMS Delivery latency peaks.",
                "Gateway HTTP 504 timeouts recorded during the period."
            ]
            missing_evidence = ["SMS Gateway status outage logs", "SMS queue length metrics"]
            validation_action = "Contact the external SMS vendor support team and verify SMS queue levels."
        else:
            symptom = "Customers report authentication / OTP rendering errors in the application interface."
            technical_anomaly = f"Client validation errors and rendering failure events correlate with {evidence.matching_events} complaints."
            hypothesis = "Client-side application build contains UI bugs preventing proper OTP entry input rendering."
            failure_domain = "Product / Client"
            supporting_evidence = [
                f"{evidence.matching_events} client-side app crashes or errors detected in validation logs."
            ]
            missing_evidence = ["Client app analytics metadata", "OS version compatibility report"]
            validation_action = "Analyze client app crash logs (Sentry/Firebase) and reproduce in staging."

    # 3. Account Balance Scenario
    elif "balance" in prod_lower or "account" in prod_lower:
        symptom = "Customers are unable to retrieve account balance or view dashboard data."
        technical_anomaly = f"Core banking API timeout errors (HTTP 500) correlate with {evidence.matching_events} complaints."
        hypothesis = "Core banking system experienced a latency spike due to database pool locking or lock contention."
        failure_domain = "Internal Platform"
        supporting_evidence = [
            f"{evidence.matching_events} queries matched database lock exception logs."
        ]
        missing_evidence = ["Redis database connection pool logs", "Core banking server CPU metrics"]
        validation_action = "Review core banking database locks and scale the read replicas if necessary."

    # Check if there is an active incident signature to boost confidence
    has_signature = False
    if "NPCI" in hypothesis or "SMS_GATEWAY" in hypothesis:
        has_signature = True

    confidence = calculate_confidence(
        evi=evidence.evi,
        total_feedback=evidence.total_feedback,
        error_codes=errors,
        has_incident_signature=has_signature
    )

    return RCAResult(
        issue_id=issue.issue_id,
        symptom=symptom,
        technical_anomaly=technical_anomaly,
        root_cause_hypothesis=hypothesis,
        confidence=confidence,
        supporting_evidence=supporting_evidence,
        missing_evidence=missing_evidence,
        validation_action=validation_action,
        failure_domain=failure_domain,
        evidence_classification="HYPOTHESIS"
    )

def generate_rca(issue: CustomerIssue, evidence: EvidenceResult, api_key: Optional[str] = None) -> RCAResult:
    """
    Generates a structured Root-Cause Hypothesis.
    Uses LLM reasoning if an API key is provided, otherwise falls back to the local rule engine.
    """
    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    
    if not api_key:
        return generate_rca_fallback(issue, evidence)
        
    # Attempt LLM call
    try:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        prompt = f"""
You are the Root Cause Analysis engine for BankPulse AI.
Analyze the customer issue and correlated operational evidence below, and output a structured JSON root-cause analysis report.

CUSTOMER ISSUE:
- Issue Name: {issue.issue_name}
- Product: {issue.product}
- Feature: {issue.feature}
- Journey: {issue.journey}
- Total Feedback Complaints: {evidence.total_feedback}

CORRELATED EVIDENCE:
- Evidence Verification Index (EVI): {evidence.evi}%
- Correlated Complaints Count: {evidence.matching_events}
- Detected Error Codes: {evidence.error_codes}
- Operational Anomalies: {evidence.operational_anomalies}

Your output MUST be a valid JSON object matching the schema:
{{
  "symptom": "Observed customer symptom description",
  "technical_anomaly": "Description of the technical anomaly from telemetry matching the complaints",
  "root_cause_hypothesis": "The plausible technical root-cause explanation. Do NOT assume absolute certainty. Use tentative language (e.g. 'likely', 'probable')",
  "supporting_evidence": ["Evidence bullet 1", "Evidence bullet 2"],
  "missing_evidence": ["Evidence we don't have yet but need"],
  "validation_action": "Actionable step to validate the hypothesis",
  "failure_domain": "One of: ['Product / Client', 'Internal Platform', 'External Dependency', 'Process / Operations']"
}}

Generate clear, domain-specific BFSI descriptions. Return ONLY the raw JSON string. Do not wrap in markdown ```json blocks.
"""
        data = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant that outputs only raw JSON data."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2
        }
        
        req = urllib.request.Request(
            url, 
            data=json.dumps(data).encode("utf-8"), 
            headers=headers
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            content_str = res_json["choices"][0]["message"]["content"].strip()
            
            # Clean possible markdown wrapping
            if content_str.startswith("```"):
                content_str = content_str.split("\n", 1)[1]
            if content_str.endswith("```"):
                content_str = content_str.rsplit("\n", 1)[0]
            if content_str.startswith("json"):
                content_str = content_str[4:].strip()
                
            parsed = json.loads(content_str)
            
            # Calculate confidence using our deterministic logic to ensure score safety
            confidence = calculate_confidence(
                evi=evidence.evi,
                total_feedback=evidence.total_feedback,
                error_codes=evidence.error_codes,
                has_incident_signature=(parsed.get("failure_domain") == "External Dependency")
            )
            
            return RCAResult(
                issue_id=issue.issue_id,
                symptom=parsed.get("symptom", ""),
                technical_anomaly=parsed.get("technical_anomaly", ""),
                root_cause_hypothesis=parsed.get("root_cause_hypothesis", ""),
                confidence=confidence,
                supporting_evidence=parsed.get("supporting_evidence", []),
                missing_evidence=parsed.get("missing_evidence", []),
                validation_action=parsed.get("validation_action", ""),
                failure_domain=parsed.get("failure_domain", "Internal Platform"),
                evidence_classification="HYPOTHESIS"
            )
            
    except Exception as e:
        # Fallback to local rule engine in case of API failure or timeout
        print(f"LLM RCA failed (falling back to rule engine): {e}")
        return generate_rca_fallback(issue, evidence)
