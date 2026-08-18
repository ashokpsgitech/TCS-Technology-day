import json
from datetime import datetime
from shared.schemas import CustomerIssue, Feedback
from member2_evidence.telemetry import generate_telemetry, inject_incident_telemetry
from member2_evidence.correlation import correlate_issue_with_telemetry
from member2_evidence.evi import get_evi_label
from member2_evidence.rca import generate_rca

def run_member2_demo():
    print("=" * 60)
    print(" BANKPULSE AI - MEMBER 2 PIPELINE DEMO")
    print("=" * 60)
    
    # 1. Setup sample customer feedback
    print("\n[Step 1] Ingesting Sample Customer Feedback...")
    fb_list = [
        Feedback(
            id="FB-UPI-001",
            channel="play_store",
            timestamp="2026-08-18T10:15:30Z",
            text="Worst experience. UPI payment failure. Account was debited but vendor did not receive money.",
            sanitized_text="Worst experience. UPI payment failure. Account was debited but vendor did not receive money.",
            pii_detected=False
        ),
        Feedback(
            id="FB-UPI-002",
            channel="zendesk",
            timestamp="2026-08-18T10:17:10Z",
            text="Transfer timed out. Error code NPCI_U30 shown.",
            sanitized_text="Transfer timed out. Error code [REDACTED_CODE] shown.",
            pii_detected=True,
            pii_types=["ERROR_CODE"],
            sanitization_count=1
        ),
        Feedback(
            id="FB-UPI-003",
            channel="ivr",
            timestamp="2026-08-18T10:18:00Z",
            text="Payment failed on UPI timeout but my balance was reduced.",
            sanitized_text="Payment failed on UPI timeout but my balance was reduced.",
            pii_detected=False
        )
    ]
    
    feedbacks_dict = {fb.id: fb for fb in fb_list}
    for fb in fb_list:
        print(f" - [{fb.channel.upper()}] ID: {fb.id} | Sanitized Text: \"{fb.sanitized_text}\"")

    # 2. Setup issue cluster
    upi_issue = CustomerIssue(
        issue_id="ISS-UPI-001",
        issue_name="UPI Payment Timeout / Debit Uncertainty",
        feedback_ids=[fb.id for fb in fb_list],
        channels=[fb.channel for fb in fb_list],
        journey="Fund Transfer & Payments",
        product="UPI",
        feature="Transaction Timeout Handling",
        recurrence_score=2.3
    )

    # 3. Generate Telemetry and inject NPCI Outage
    print("\n[Step 2] Generating Operational Telemetry & Injecting NPCI Outage...")
    base_events = generate_telemetry(num_events=500, base_time="2026-08-18T00:00:00Z")
    
    # Injected NPCI incident at 10:15 with 5 failed telemetry log traces
    telemetry = inject_incident_telemetry(
        incident_type="NPCI_OUTAGE",
        base_events=base_events,
        start_time="2026-08-18T10:15:00Z",
        duration_minutes=15,
        volume=5
    )
    print(f" - Total telemetry events: {len(telemetry)} (including 5 injected NPCI outage events)")

    # 4. Correlate Feedback with Telemetry (EVI)
    print("\n[Step 3] Running Evidence Correlation Engine (Calculating EVI)...")
    evidence = correlate_issue_with_telemetry(
        issue=upi_issue,
        feedbacks_dict=feedbacks_dict,
        telemetry=telemetry,
        time_window_minutes=5
    )
    
    evi_label = get_evi_label(evidence.evi)
    print(f" - Correlated feedback: {evidence.matching_events} of {evidence.total_feedback} complaints")
    print(f" - EVI: {evidence.evi}% ({evi_label})")
    print(f" - Correlated Error Codes: {evidence.error_codes}")
    print(f" - Correlated Telemetry Anomalies:")
    for a in evidence.operational_anomalies[:3]:
        print(f"   * {a}")

    # 5. Generate Root-Cause Analysis (RCA)
    print("\n[Step 4] Running Root-Cause Hypothesis Engine...")
    rca = generate_rca(upi_issue, evidence)
    
    print("\n" + "=" * 60)
    print(" ROOT CAUSE ANALYSIS RESULT")
    print("=" * 60)
    print(f" Issue ID:       {rca.issue_id}")
    print(f" Failure Domain:  {rca.failure_domain}")
    print(f" Classification:  {rca.evidence_classification}")
    print(f" Confidence:      {rca.confidence * 100}%")
    print(f"\n Symptom:\n {rca.symptom}")
    print(f"\n Technical Anomaly:\n {rca.technical_anomaly}")
    print(f"\n Hypothesis:\n {rca.root_cause_hypothesis}")
    print(f"\n Supporting Evidence:")
    for se in rca.supporting_evidence:
        print(f"  * {se}")
    print(f"\n Missing Evidence:")
    for me in rca.missing_evidence:
        print(f"  * {me}")
    print(f"\n Validation Action:\n  * {rca.validation_action}")
    print("=" * 60)

if __name__ == "__main__":
    run_member2_demo()
