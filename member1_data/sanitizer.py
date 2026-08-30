import re
from typing import Union, Dict, Any, List
from shared.schemas import Feedback
from member1_data.ingestion import NAMES

# Regex patterns for PII detection
EMAIL_REGEX = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b')
# Matches UPI VPA handles (e.g. name@okaxis, user@okhdfcbank, etc. with no dot in the domain)
UPI_REGEX = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z]{3,15}\b')
# Matches phone numbers (10 digits, optionally prefixed with +91 or 91)
PHONE_REGEX = re.compile(r'\b(?:\+?91[\-\s]?)?[6-9]\d{9}\b')
# Matches account numbers (usually 11-18 digits to avoid collision with 10-digit phones)
ACCOUNT_REGEX = re.compile(r'\b\d{11,18}\b')

def sanitize_text_content(text: str) -> tuple[str, bool, List[str], int]:
    """
    Sanitizes raw text and returns (sanitized_text, pii_detected, pii_types, sanitization_count).
    """
    sanitized = text
    pii_detected = False
    pii_types_set = set()
    sanitization_count = 0

    # 1. Redact Emails
    emails = EMAIL_REGEX.findall(sanitized)
    if emails:
        pii_detected = True
        pii_types_set.add("EMAIL_ADDRESS")
        for email in set(emails):
            count = len(re.findall(re.escape(email), sanitized))
            sanitization_count += count
            sanitized = re.sub(re.escape(email), "[REDACTED_EMAIL]", sanitized)

    # 2. Redact UPI IDs (VPAs)
    # We filter out any matches that were already replaced by [REDACTED_EMAIL]
    upi_matches = UPI_REGEX.findall(sanitized)
    for upi in set(upi_matches):
        if "[REDACTED_EMAIL]" in upi or "REDACTED" in upi:
            continue
        pii_detected = True
        pii_types_set.add("UPI_ID")
        count = len(re.findall(re.escape(upi), sanitized))
        sanitization_count += count
        sanitized = re.sub(re.escape(upi), "[REDACTED_UPI]", sanitized)

    # 3. Redact Account Numbers
    accounts = ACCOUNT_REGEX.findall(sanitized)
    if accounts:
        pii_detected = True
        pii_types_set.add("ACCOUNT_NUMBER")
        for acc in set(accounts):
            count = len(re.findall(re.escape(acc), sanitized))
            sanitization_count += count
            sanitized = re.sub(re.escape(acc), "[REDACTED_ACC]", sanitized)

    # 4. Redact Phone Numbers
    # Filter out sub-matches of already redacted strings
    phones = PHONE_REGEX.findall(sanitized)
    for phone in set(phones):
        if any(r in phone for r in ["REDACTED", "ACC", "UPI", "EMAIL"]):
            continue
        pii_detected = True
        pii_types_set.add("PHONE_NUMBER")
        count = len(re.findall(re.escape(phone), sanitized))
        sanitization_count += count
        sanitized = re.sub(re.escape(phone), "[REDACTED_PHONE]", sanitized)

    # 5. Redact Customer Names (from the synthetic data dictionary pool)
    for name in NAMES:
        # Match case-insensitively
        name_pattern = re.compile(rf'\b{re.escape(name)}\b', re.IGNORECASE)
        matches = name_pattern.findall(sanitized)
        if matches:
            pii_detected = True
            pii_types_set.add("CUSTOMER_NAME")
            sanitization_count += len(matches)
            sanitized = name_pattern.sub("[REDACTED_NAME]", sanitized)

    return sanitized, pii_detected, sorted(list(pii_types_set)), sanitization_count

def sanitize_feedback(raw_feedback: Union[Feedback, Dict[str, Any]]) -> Union[Feedback, Dict[str, Any]]:
    """
    Sanitizes raw feedback (either a Feedback Pydantic object or a dict).
    """
    is_pydantic = isinstance(raw_feedback, Feedback)
    
    if is_pydantic:
        feedback_dict = raw_feedback.model_dump()
    else:
        feedback_dict = dict(raw_feedback)

    text = feedback_dict.get("text", "")
    sanitized, pii_detected, pii_types, count = sanitize_text_content(text)

    feedback_dict["sanitized_text"] = sanitized
    feedback_dict["pii_detected"] = pii_detected
    feedback_dict["pii_types"] = pii_types
    feedback_dict["sanitization_count"] = count

    if is_pydantic:
        return Feedback(**feedback_dict)
    return feedback_dict
