import unittest
from datetime import datetime, timedelta
from shared.schemas import CustomerIssue, Feedback, EvidenceResult
from member2_evidence.telemetry import generate_telemetry, inject_incident_telemetry
from member2_evidence.correlation import correlate_issue_with_telemetry
from member2_evidence.evi import calculate_evi, get_evi_label, get_evi_summary
from member2_evidence.confidence import calculate_confidence
from member2_evidence.rca import generate_rca

class TestMember2EvidenceAndRCA(unittest.TestCase):
    
    def setUp(self):
        # Base setup for feedbacks
        self.fb1 = Feedback(
            id="FB-001",
            channel="play_store",
            timestamp="2026-08-18T10:15:30Z",
            text="UPI transfer failed and money was deducted",
            sanitized_text="UPI transfer failed and money was deducted",
            pii_detected=False
        )
        self.fb2 = Feedback(
            id="FB-002",
            channel="zendesk",
            timestamp="2026-08-18T10:17:10Z",
            text="UPI failed to respond on timeout",
            sanitized_text="UPI failed to respond on timeout",
            pii_detected=False
        )
        # An unrelated feedback (e.g. SMS/OTP)
        self.fb3 = Feedback(
            id="FB-003",
            channel="ivr",
            timestamp="2026-08-18T10:20:00Z",
            text="OTP not received",
            sanitized_text="OTP not received",
            pii_detected=False
        )
        
        self.feedbacks_dict = {
            "FB-001": self.fb1,
            "FB-002": self.fb2,
            "FB-003": self.fb3
        }
        
        # Issue clusters
        self.upi_issue = CustomerIssue(
            issue_id="ISS-001",
            issue_name="UPI Timeout",
            feedback_ids=["FB-001", "FB-002"],
            channels=["play_store", "zendesk"],
            journey="Fund Transfer & Payments",
            product="UPI",
            feature="Transaction Timeout Handling",
            recurrence_score=1.5
        )
        
        self.otp_issue = CustomerIssue(
            issue_id="ISS-002",
            issue_name="OTP Delayed",
            feedback_ids=["FB-003"],
            channels=["ivr"],
            journey="Authentication & Security",
            product="OTP",
            feature="OTP Fallback",
            recurrence_score=1.0
        )

    def test_telemetry_generation(self):
        """Test base telemetry generation and basic field validation."""
        telemetry = generate_telemetry(num_events=100, seed=42)
        self.assertEqual(len(telemetry), 100)
        
        first_event = telemetry[0]
        self.assertIn("event_id", first_event)
        self.assertIn("timestamp", first_event)
        self.assertIn("service", first_event)
        self.assertIn("http_status", first_event)
        self.assertIn("latency_ms", first_event)

    def test_telemetry_incident_injection(self):
        """Test that incident injection properly appends anomalous events."""
        base_telemetry = generate_telemetry(num_events=50, base_time="2026-08-18T10:00:00Z")
        
        # Inject an NPCI outage at 10:15
        injected = inject_incident_telemetry(
            incident_type="NPCI_OUTAGE",
            base_events=base_telemetry,
            start_time="2026-08-18T10:15:00Z",
            duration_minutes=10,
            volume=5
        )
        
        # Check that events list is larger and sorted by timestamp
        self.assertEqual(len(injected), 55)
        
        # Check if NPCI_OUTAGE attributes were injected
        npci_injections = [t for t in injected if "INJ-NPC" in t["event_id"]]
        self.assertEqual(len(npci_injections), 5)
        for e in npci_injections:
            self.assertEqual(e["service"], "UPI_TRANSFER")
            self.assertEqual(e["http_status"], 504)

    def test_evidence_correlation_within_window(self):
        """Verify that complaints correlate with telemetry when within time window."""
        # Create a single telemetry anomaly close to fb1 (10:15:30)
        telemetry = [{
            "event_id": "TEL-INJ-001",
            "timestamp": "2026-08-18T10:15:35Z",  # 5 seconds later
            "service": "UPI_TRANSFER",
            "endpoint": "/api/v2/upi/transfer",
            "http_status": 504,
            "latency_ms": 12000,
            "switch_code": "NPCI_U30",
            "partner": "HDFC",
            "amount_inr": 15000
        }]
        
        res = correlate_issue_with_telemetry(self.upi_issue, self.feedbacks_dict, telemetry, time_window_minutes=5)
        
        # FB-001 should match, FB-002 is outside self.fb2 (10:17:10 - 10:15:35 = 1m35s, so both actually match)
        self.assertEqual(res.matching_events, 2)
        self.assertEqual(res.total_feedback, 2)
        self.assertEqual(res.evi, 100.0)
        self.assertIn("NPCI_U30", res.error_codes)
        self.assertIn("HTTP_504", res.error_codes)

    def test_evidence_correlation_outside_window(self):
        """Verify that telemetry events outside time window are not correlated."""
        telemetry = [{
            "event_id": "TEL-INJ-001",
            "timestamp": "2026-08-18T14:32:00Z",  # hours later
            "service": "UPI_TRANSFER",
            "endpoint": "/api/v2/upi/transfer",
            "http_status": 504,
            "latency_ms": 12000,
            "switch_code": "NPCI_U30",
            "partner": "HDFC",
            "amount_inr": 15000
        }]
        
        res = correlate_issue_with_telemetry(self.upi_issue, self.feedbacks_dict, telemetry, time_window_minutes=5)
        self.assertEqual(res.matching_events, 0)
        self.assertEqual(res.evi, 0.0)

    def test_noise_logs_are_excluded(self):
        """Ensure successful operational logs are not treated as correlation evidence."""
        # Successful event within time window
        telemetry = [{
            "event_id": "TEL-INJ-001",
            "timestamp": "2026-08-18T10:15:35Z",
            "service": "UPI_TRANSFER",
            "endpoint": "/api/v2/upi/transfer",
            "http_status": 200,
            "latency_ms": 150,
            "switch_code": "NPCI_SUCCESS",
            "partner": "HDFC",
            "amount_inr": 500
        }]
        
        res = correlate_issue_with_telemetry(self.upi_issue, self.feedbacks_dict, telemetry, time_window_minutes=5)
        self.assertEqual(res.matching_events, 0)
        self.assertEqual(res.evi, 0.0)

    def test_service_type_mismatch_filtering(self):
        """Ensure issue is only correlated with relevant services (e.g. UPI issue not matching SMS failures)."""
        # SMS OTP failure within window of UPI complaint
        telemetry = [{
            "event_id": "TEL-INJ-001",
            "timestamp": "2026-08-18T10:15:35Z",
            "service": "SMS_OTP",
            "endpoint": "/api/v1/auth/otp",
            "http_status": 504,
            "latency_ms": 60000,
            "switch_code": "SMS_GATEWAY_TIMEOUT",
            "partner": "TWILIO",
            "amount_inr": 0
        }]
        
        res = correlate_issue_with_telemetry(self.upi_issue, self.feedbacks_dict, telemetry, time_window_minutes=5)
        self.assertEqual(res.matching_events, 0)

    def test_evi_calculation_and_labels(self):
        """Test EVI calculations and mapping to verbal labels."""
        self.assertEqual(calculate_evi(5, 10), 50.0)
        self.assertEqual(calculate_evi(0, 5), 0.0)
        self.assertEqual(calculate_evi(3, 3), 100.0)
        
        # Test Labels
        self.assertEqual(get_evi_label(15.0), "WEAK")
        self.assertEqual(get_evi_label(45.0), "MODERATE")
        self.assertEqual(get_evi_label(70.0), "STRONG")
        self.assertEqual(get_evi_label(90.0), "VERY STRONG")
        
        # Test Custom Thresholds
        custom_thresholds = {
            "WEAK": (0.0, 50.0),
            "STRONG": (50.0, 100.0)
        }
        self.assertEqual(get_evi_label(45.0, thresholds=custom_thresholds), "WEAK")
        self.assertEqual(get_evi_label(60.0, thresholds=custom_thresholds), "STRONG")

    def test_confidence_calculations(self):
        """Test confidence calculations accounting for EVI, volume, and anomaly type."""
        # High volume, strong error signature
        conf1 = calculate_confidence(
            evi=90.0,
            total_feedback=15,
            error_codes=["NPCI_U30"],
            has_incident_signature=True
        )
        # EVI 90% -> 0.90, Volume >= 10 -> factor 1.0, Strong code -> factor 1.0
        self.assertEqual(conf1, 0.90)

        # Low volume penalty
        conf2 = calculate_confidence(
            evi=100.0,
            total_feedback=2,
            error_codes=["NPCI_U30"]
        )
        # EVI 100% -> 1.0, Volume 2 -> factor 0.2, Strong code -> 1.0. Total = 0.20
        self.assertEqual(conf2, 0.20)

        # Generic code discount
        conf3 = calculate_confidence(
            evi=100.0,
            total_feedback=10,
            error_codes=["HTTP_500"]
        )
        # EVI 100% -> 1.0, Volume 10 -> factor 1.0, Generic code -> factor 0.85
        self.assertEqual(conf3, 0.85)

    def test_rca_generation_fallback(self):
        """Test structured RCA fallback generation matches schema rules."""
        evidence = EvidenceResult(
            issue_id="ISS-001",
            matching_events=2,
            total_feedback=2,
            evi=100.0,
            error_codes=["NPCI_U30", "HTTP_504"],
            operational_anomalies=["UPI_TRANSFER: HTTP 504 (NPCI_U30) with latency 12000ms"]
        )
        
        rca = generate_rca(self.upi_issue, evidence)
        
        self.assertEqual(rca.issue_id, "ISS-001")
        self.assertEqual(rca.failure_domain, "External Dependency")
        self.assertIn("NPCI", rca.root_cause_hypothesis)
        self.assertEqual(rca.evidence_classification, "HYPOTHESIS")
        self.assertTrue(rca.confidence > 0.0)
        self.assertTrue(len(rca.supporting_evidence) > 0)
        self.assertTrue(len(rca.validation_action) > 0)

if __name__ == "__main__":
    unittest.main()
