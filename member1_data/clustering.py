import numpy as np
from typing import List
from sklearn.cluster import KMeans
from shared.schemas import Feedback, CustomerIssue
from member1_data.embeddings import HybridEmbedder

# Mapping of standard issue names and their keyword patterns for cluster naming
STANDARD_ISSUES = {
    "UPI Transaction Timeout / Failure": ["upi", "deducted", "debited", "failed", "npc", "transfer", "send"],
    "App Login Crash / Splash Screen Error": ["crash", "login", "close", "black screen", "passcode", "splash", "freeze"],
    "OTP SMS Verification Delayed": ["otp", "verification", "sms", "delayed", "gateway", "code", "not receiving"],
    "Fingerprint/Face Recognition Login Error": ["biometric", "fingerprint", "face id", "sensor", "recognition", "unlock"],
    "Refund Processing Delay for Failed Transfer": ["refund", "reversal", "settlement", "wait", "crediting", "back"],
    "Account Balance Display Incorrect": ["balance", "incorrect", "wrong", "updating", "query", "zero", "0.00"],
    "Utility Bill/Recharge Payment Timeout": ["bill", "recharge", "electricity", "dth", "broadband", "payment timeout"],
    "Lost Card Blocking Failure": ["block", "card", "lost", "disable", "international", "lock"],
    "Bank Account Linking SIM Error": ["link", "sim", "detect", "bind", "device", "verification step"],
    "Daily Transaction Limit Exceeded": ["limit", "exceeded", "daily", "transaction limit", "amount", "rejected"],
    "Video KYC Document Rejection": ["kyc", "video kyc", "reject", "document", "upload", "pan", "aadhaar"],
    "Disputed Hidden Charges / Fees": ["charge", "fee", "dispute", "interest", "debit fee", "unrecognized"],
    "Payee Beneficiary Activation Delay": ["beneficiary", "payee", "add", "activation", "details", "save"],
    "PDF Account Statement Download Error": ["statement", "download", "pdf", "fetch statement", "e-statement"],
    "Transaction Notification SMS Delay": ["notification", "push", "sms alert", "delayed alert", "alerts stopped"]
}

def resolve_issue_name(representative_text: str) -> str:
    """
    Matches representative text against standard issue categories using keyword density.
    """
    scores = {}
    lower_text = representative_text.lower()
    
    for issue_name, keywords in STANDARD_ISSUES.items():
        score = sum(1 for kw in keywords if kw in lower_text)
        if score > 0:
            scores[issue_name] = score
            
    if scores:
        return max(scores, key=scores.get)
        
    # Fallback to a truncated version of the representative text
    return representative_text[:40] + "..." if len(representative_text) > 40 else representative_text

def cluster_feedback(feedbacks: List[Feedback], n_clusters: int = 15) -> List[CustomerIssue]:
    """
    Clusters feedback items using KMeans and returns a list of CustomerIssue records.
    Note: Journey, product, and feature fields will be mapped in the next stage.
    """
    if not feedbacks:
        return []

    # 1. Extract sanitized texts
    texts = [fb.sanitized_text for fb in feedbacks]

    # 2. Get embeddings
    embedder = HybridEmbedder()
    X = embedder.embed(texts)

    # Adjust clusters count if feedbacks count is very small
    actual_clusters = min(n_clusters, len(feedbacks))
    
    # 3. Perform KMeans Clustering
    kmeans = KMeans(n_clusters=actual_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X)

    # 4. Group feedbacks by cluster
    cluster_groups = {i: [] for i in range(actual_clusters)}
    for idx, label in enumerate(labels):
        cluster_groups[label].append(idx)

    customer_issues = []
    
    # 5. Extract representative name and construct issues
    for c_label, indices in cluster_groups.items():
        if not indices:
            continue
            
        fb_subset = [feedbacks[idx] for idx in indices]
        fb_ids = [fb.id for fb in fb_subset]
        channels = list(set(fb.channel for fb in fb_subset))
        
        # Calculate centroids and find closest feedback as representative text
        c_center = kmeans.cluster_centers_[c_label]
        distances = []
        for idx in indices:
            dist = np.linalg.norm(X[idx] - c_center)
            distances.append(dist)
            
        closest_idx_in_indices = np.argmin(distances)
        representative_fb = feedbacks[indices[closest_idx_in_indices]]
        
        # Resolve clean issue name
        issue_name = resolve_issue_name(representative_fb.sanitized_text)
        
        # Create issue
        issue_id = f"ISS-{c_label + 1:03d}"
        
        issue = CustomerIssue(
            issue_id=issue_id,
            issue_name=issue_name,
            feedback_ids=fb_ids,
            channels=channels,
            journey="",  # Mapped later
            product="",  # Mapped later
            feature="",  # Mapped later
            recurrence_score=float(len(fb_ids))  # Base recurrence on complaint volume
        )
        customer_issues.append(issue)

    return customer_issues
