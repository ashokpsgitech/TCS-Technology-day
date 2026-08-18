import json
from typing import List, Dict, Any
from shared.schemas import Feedback, CustomerIssue
import shared.config as cfg
from member1_data.sanitizer import sanitize_feedback
from member1_data.clustering import cluster_feedback
from shared.constants import (
    JOURNEY_FUND_TRANSFER, JOURNEY_ACCOUNT_SERVICES, JOURNEY_CARDS_WALLETS, JOURNEY_AUTH_SECURITY,
    PRODUCT_UPI, PRODUCT_IMPS_NEFT, PRODUCT_DEBIT_CARD, PRODUCT_MOBILE_APP,
    FEATURE_TIMEOUT_HANDLING, FEATURE_OTP_SMS, FEATURE_BIOMETRIC_LOGIN, FEATURE_BALANCE_CHECK, FEATURE_BILL_PAYMENTS
)

# Strict mappings based on standard issue names resolved during clustering
MAPPING_RULES = {
    "UPI Transaction Timeout / Failure": {
        "journey": JOURNEY_FUND_TRANSFER,
        "product": PRODUCT_UPI,
        "feature": FEATURE_TIMEOUT_HANDLING
    },
    "App Login Crash / Splash Screen Error": {
        "journey": JOURNEY_AUTH_SECURITY,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BIOMETRIC_LOGIN
    },
    "OTP SMS Verification Delayed": {
        "journey": JOURNEY_AUTH_SECURITY,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_OTP_SMS
    },
    "Fingerprint/Face Recognition Login Error": {
        "journey": JOURNEY_AUTH_SECURITY,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BIOMETRIC_LOGIN
    },
    "Refund Processing Delay for Failed Transfer": {
        "journey": JOURNEY_FUND_TRANSFER,
        "product": PRODUCT_UPI,
        "feature": FEATURE_TIMEOUT_HANDLING
    },
    "Account Balance Display Incorrect": {
        "journey": JOURNEY_ACCOUNT_SERVICES,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BALANCE_CHECK
    },
    "Utility Bill/Recharge Payment Timeout": {
        "journey": JOURNEY_FUND_TRANSFER,
        "product": PRODUCT_UPI,
        "feature": FEATURE_BILL_PAYMENTS
    },
    "Lost Card Blocking Failure": {
        "journey": JOURNEY_CARDS_WALLETS,
        "product": PRODUCT_DEBIT_CARD,
        "feature": FEATURE_OTP_SMS
    },
    "Bank Account Linking SIM Error": {
        "journey": JOURNEY_ACCOUNT_SERVICES,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_OTP_SMS
    },
    "Daily Transaction Limit Exceeded": {
        "journey": JOURNEY_FUND_TRANSFER,
        "product": PRODUCT_UPI,
        "feature": FEATURE_TIMEOUT_HANDLING
    },
    "Video KYC Document Rejection": {
        "journey": JOURNEY_ACCOUNT_SERVICES,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BALANCE_CHECK
    },
    "Disputed Hidden Charges / Fees": {
        "journey": JOURNEY_ACCOUNT_SERVICES,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BALANCE_CHECK
    },
    "Payee Beneficiary Activation Delay": {
        "journey": JOURNEY_FUND_TRANSFER,
        "product": PRODUCT_IMPS_NEFT,
        "feature": FEATURE_OTP_SMS
    },
    "PDF Account Statement Download Error": {
        "journey": JOURNEY_ACCOUNT_SERVICES,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_BALANCE_CHECK
    },
    "Transaction Notification SMS Delay": {
        "journey": JOURNEY_AUTH_SECURITY,
        "product": PRODUCT_MOBILE_APP,
        "feature": FEATURE_OTP_SMS
    }
}

def map_journey(issue: CustomerIssue, feedback_texts: List[str]) -> str:
    """
    Classifies a customer issue into a customer journey.
    """
    name = issue.issue_name
    if name in MAPPING_RULES:
        return MAPPING_RULES[name]["journey"]
        
    # Text-based keyword fallback
    text_corpus = " ".join(feedback_texts).lower()
    if any(k in text_corpus for k in ["upi", "transfer", "pay", "imps", "neft", "bill", "recharge"]):
        return JOURNEY_FUND_TRANSFER
    if any(k in text_corpus for k in ["card", "debit", "credit", "wallet"]):
        return JOURNEY_CARDS_WALLETS
    if any(k in text_corpus for k in ["login", "otp", "auth", "security", "fingerprint", "face id"]):
        return JOURNEY_AUTH_SECURITY
    return JOURNEY_ACCOUNT_SERVICES

def map_product(issue: CustomerIssue, feedback_texts: List[str]) -> str:
    """
    Classifies a customer issue into a banking product.
    """
    name = issue.issue_name
    if name in MAPPING_RULES:
        return MAPPING_RULES[name]["product"]
        
    text_corpus = " ".join(feedback_texts).lower()
    if "upi" in text_corpus or "vpa" in text_corpus or "npci" in text_corpus:
        return PRODUCT_UPI
    if any(k in text_corpus for k in ["imps", "neft", "rtgs", "beneficiary"]):
        return PRODUCT_IMPS_NEFT
    if any(k in text_corpus for k in ["card", "debit", "atm"]):
        return PRODUCT_DEBIT_CARD
    return PRODUCT_MOBILE_APP

def map_product_directly(text: str) -> str:
    """
    Helper for mapping products directly on strings.
    """
    text_lower = text.lower()
    if "upi" in text_lower or "vpa" in text_lower or "npci" in text_lower:
        return PRODUCT_UPI
    if any(k in text_lower for k in ["imps", "neft", "rtgs"]):
        return PRODUCT_IMPS_NEFT
    if any(k in text_lower for k in ["card", "debit", "atm"]):
        return PRODUCT_DEBIT_CARD
    return PRODUCT_MOBILE_APP

def map_journey_directly(text: str) -> str:
    """
    Helper for mapping journeys directly on strings.
    """
    text_lower = text.lower()
    if any(k in text_lower for k in ["upi", "transfer", "pay", "imps", "neft", "bill", "recharge"]):
        return JOURNEY_FUND_TRANSFER
    if any(k in text_lower for k in ["card", "debit", "credit", "wallet"]):
        return JOURNEY_CARDS_WALLETS
    if any(k in text_lower for k in ["login", "otp", "auth", "security", "fingerprint", "face id"]):
        return JOURNEY_AUTH_SECURITY
    return JOURNEY_ACCOUNT_SERVICES

def map_feature(issue: CustomerIssue, feedback_texts: List[str]) -> str:
    """
    Classifies a customer issue into a specific banking feature.
    """
    name = issue.issue_name
    if name in MAPPING_RULES:
        return MAPPING_RULES[name]["feature"]
        
    text_corpus = " ".join(feedback_texts).lower()
    if any(k in text_corpus for k in ["timeout", "timed out", "debit fail"]):
        return FEATURE_TIMEOUT_HANDLING
    if any(k in text_corpus for k in ["otp", "sms", "verification", "code"]):
        return FEATURE_OTP_SMS
    if any(k in text_corpus for k in ["fingerprint", "biometric", "face", "passcode"]):
        return FEATURE_BIOMETRIC_LOGIN
    if any(k in text_corpus for k in ["bill", "electricity", "recharge", "dth"]):
        return FEATURE_BILL_PAYMENTS
    return FEATURE_BALANCE_CHECK

def build_issue_clusters(feedbacks: List[Feedback]) -> List[CustomerIssue]:
    """
    Runs the complete Member 1 pipeline:
    1. Sanitizes raw feedback.
    2. Clusters the feedback.
    3. Maps journey, product, and features.
    4. Saves output json files.
    """
    if not feedbacks:
        return []

    # 1. Sanitize raw feedback records
    sanitized_feedbacks = [sanitize_feedback(fb) for fb in feedbacks]
    
    # Save sanitized feedback
    with open(cfg.SANITIZED_FEEDBACK_FILE, "w", encoding="utf-8") as f:
        json.dump([fb.model_dump() for fb in sanitized_feedbacks], f, indent=2)

    # 2. Cluster the feedback
    issues = cluster_feedback(sanitized_feedbacks, n_clusters=15)

    # 3. Map journey, product, feature
    journey_mapping_details = {}
    
    for issue in issues:
        # Fetch feedbacks for this cluster to help classification fallback
        matching_fb = [fb for fb in sanitized_feedbacks if fb.id in issue.feedback_ids]
        fb_texts = [fb.sanitized_text for fb in matching_fb]
        
        issue.journey = map_journey(issue, fb_texts)
        issue.product = map_product(issue, fb_texts)
        issue.feature = map_feature(issue, fb_texts)
        
        # Save mapping details for this cluster
        journey_mapping_details[issue.issue_id] = {
            "issue_id": issue.issue_id,
            "issue_name": issue.issue_name,
            "journey": issue.journey,
            "product": issue.product,
            "feature": issue.feature,
            "feedback_count": len(issue.feedback_ids),
            "channels": issue.channels
        }

    # 4. Save issue clusters and journey mapping details to disk
    with open(cfg.ISSUE_CLUSTERS_FILE, "w", encoding="utf-8") as f:
        json.dump([issue.model_dump() for issue in issues], f, indent=2)

    with open(cfg.JOURNEY_MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(journey_mapping_details, f, indent=2)

    return issues
