import os
import json
import pytest
from pathlib import Path
from shared.schemas import Feedback, CustomerIssue
from member1_data.ingestion import load_feedback, generate_synthetic_feedback
from member1_data.sanitizer import sanitize_feedback
from member1_data.clustering import cluster_feedback
from member1_data.journey_mapping import map_journey, map_product, map_feature, build_issue_clusters

def test_synthetic_generation():
    """Verify that synthetic generation creates accurate count and fields."""
    feedbacks = generate_synthetic_feedback(50)
    assert len(feedbacks) == 50
    for fb in feedbacks:
        assert fb.id.startswith("FB-")
        assert fb.channel in ["ivr", "zendesk", "play_store"]
        assert fb.text != ""
        assert fb.timestamp != ""
        assert not fb.pii_detected  # Raw generated data starts with PII unmasked

def test_pii_sanitization():
    """Verify regex-based and dictionary-based PII redactions."""
    raw_fb = Feedback(
        id="FB-TEST",
        channel="zendesk",
        timestamp="2026-08-18T10:15:35Z",
        text="Hi, I am Rajesh Kumar. My mobile number is 9876543210. I sent a payment of 5000 to amit@okaxis from account 123456789012 but it timed out. Please write back to rajesh@gmail.com."
    )
    
    sanitized = sanitize_feedback(raw_fb)
    
    assert sanitized.pii_detected is True
    assert "CUSTOMER_NAME" in sanitized.pii_types
    assert "PHONE_NUMBER" in sanitized.pii_types
    assert "UPI_ID" in sanitized.pii_types
    assert "ACCOUNT_NUMBER" in sanitized.pii_types
    assert "EMAIL_ADDRESS" in sanitized.pii_types
    
    # Check that text is masked
    assert "[REDACTED_NAME]" in sanitized.sanitized_text
    assert "[REDACTED_PHONE]" in sanitized.sanitized_text
    assert "[REDACTED_UPI]" in sanitized.sanitized_text
    assert "[REDACTED_ACC]" in sanitized.sanitized_text
    assert "[REDACTED_EMAIL]" in sanitized.sanitized_text
    
    # Assert counts
    assert sanitized.sanitization_count >= 5

def test_feedback_clustering():
    """Verify grouping similar issues together and centroid naming."""
    test_feedbacks = [
        # Cluster 1: UPI Debit failures
        Feedback(id="FB-C1-1", channel="ivr", timestamp="2026-08-18T10:15:35Z", text="UPI payment failed but money was debited from account 123456789012"),
        Feedback(id="FB-C1-2", channel="zendesk", timestamp="2026-08-18T10:16:35Z", text="My account was debited after my UPI transaction got timed out"),
        Feedback(id="FB-C1-3", channel="play_store", timestamp="2026-08-18T10:17:35Z", text="Transaction failed but balance is reduced for UPI transfer"),
        
        # Cluster 2: App Login crashes
        Feedback(id="FB-C2-1", channel="play_store", timestamp="2026-08-18T10:18:35Z", text="The app crashes on the login screen every time I open it"),
        Feedback(id="FB-C2-2", channel="zendesk", timestamp="2026-08-18T10:19:35Z", text="Mobile banking application closes down when entering passcode"),
        Feedback(id="FB-C2-3", channel="ivr", timestamp="2026-08-18T10:20:35Z", text="Passcode screen freezes and then application crashes on mobile")
    ]
    
    # Sanitize first
    sanitized = [sanitize_feedback(fb) for fb in test_feedbacks]
    
    # Cluster into 2 groups
    issues = cluster_feedback(sanitized, n_clusters=2)
    
    assert len(issues) == 2
    
    # Verify separation
    issue1_fbs = issues[0].feedback_ids
    issue2_fbs = issues[1].feedback_ids
    
    # Clean check: FB-C1-X should be grouped together and FB-C2-X together
    c1_grouped = all(fid.startswith("FB-C1-") for fid in issue1_fbs) or all(fid.startswith("FB-C1-") for fid in issue2_fbs)
    c2_grouped = all(fid.startswith("FB-C2-") for fid in issue1_fbs) or all(fid.startswith("FB-C2-") for fid in issue2_fbs)
    
    assert c1_grouped is True
    assert c2_grouped is True

def test_journey_product_feature_mapping():
    """Verify issue names map correctly to journeys, products, and features."""
    issue = CustomerIssue(
        issue_id="ISS-MOCK",
        issue_name="UPI Transaction Timeout / Failure",
        feedback_ids=["FB-1"],
        channels=["ivr"],
        journey="",
        product="",
        feature=""
    )
    
    texts = ["UPI failed, money debited"]
    journey = map_journey(issue, texts)
    product = map_product(issue, texts)
    feature = map_feature(issue, texts)
    
    assert journey == "Fund Transfer & Payments"
    assert product == "UPI"
    assert feature == "Transaction Timeout Handling"

def test_end_to_end_pipeline(tmp_path):
    """Verify that build_issue_clusters correctly generates all required output files."""
    # Use temporary file paths for configuration to avoid overwriting production data in tests
    import shared.config as cfg
    
    orig_sanitized_path = cfg.SANITIZED_FEEDBACK_FILE
    orig_issue_path = cfg.ISSUE_CLUSTERS_FILE
    orig_mapping_path = cfg.JOURNEY_MAPPING_FILE
    
    try:
        cfg.SANITIZED_FEEDBACK_FILE = tmp_path / "sanitized_feedback.json"
        cfg.ISSUE_CLUSTERS_FILE = tmp_path / "issue_clusters.json"
        cfg.JOURNEY_MAPPING_FILE = tmp_path / "journey_mapping.json"
        
        feedbacks = generate_synthetic_feedback(30)
        issues = build_issue_clusters(feedbacks)
        
        # Verify output files were created
        assert cfg.SANITIZED_FEEDBACK_FILE.exists()
        assert cfg.ISSUE_CLUSTERS_FILE.exists()
        assert cfg.JOURNEY_MAPPING_FILE.exists()
        
        # Check files are valid JSON
        with open(cfg.SANITIZED_FEEDBACK_FILE, "r") as f:
            data = json.load(f)
            assert len(data) == 30
            
        with open(cfg.ISSUE_CLUSTERS_FILE, "r") as f:
            data = json.load(f)
            assert len(data) > 0
            
    finally:
        # Restore configuration
        cfg.SANITIZED_FEEDBACK_FILE = orig_sanitized_path
        cfg.ISSUE_CLUSTERS_FILE = orig_issue_path
        cfg.JOURNEY_MAPPING_FILE = orig_mapping_path
