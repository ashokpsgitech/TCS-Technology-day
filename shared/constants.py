"""
BankPulse AI - Shared Constants and Enums
Defines standard classifications, status lifecycles, and default BFSI parameters.
"""

from enum import Enum


class CustomerJourney(str, Enum):
    ONBOARDING = "Onboarding & e-KYC"
    AUTHENTICATION = "Authentication & Security"
    FUND_TRANSFER = "Fund Transfer & Payments"
    BILL_PAYMENTS = "Bill Payments"
    CARDS_ACCOUNTS = "Cards & Account Services"
    SETTLEMENT = "Settlement / Reconciliation"
    CUSTOMER_SUPPORT = "Customer Support"


class FailureDomain(str, Enum):
    PRODUCT_CLIENT = "Product / Client"
    INTERNAL_PLATFORM = "Internal Platform"
    EXTERNAL_DEPENDENCY = "External Dependency"
    PROCESS_OPERATIONS = "Process / Operations"


class EvidenceTag(str, Enum):
    OBSERVED = "OBSERVED"
    CORRELATED = "CORRELATED"
    HYPOTHESIS = "HYPOTHESIS"
    ESTIMATED = "ESTIMATED"
    SIMULATED = "SIMULATED"
    VALIDATED = "VALIDATED"


class InterventionStatus(str, Enum):
    NOT_STARTED = "NOT STARTED"
    IN_PROGRESS = "IN PROGRESS"
    IMPLEMENTED = "IMPLEMENTED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    FAILED = "FAILED"
    PARTIALLY_EFFECTIVE = "PARTIALLY EFFECTIVE"


# Failure domain to default engineering/product owner mapping
DOMAIN_OWNER_MAP = {
    FailureDomain.PRODUCT_CLIENT: "Mobile Product Team",
    FailureDomain.INTERNAL_PLATFORM: "Platform Engineering",
    FailureDomain.EXTERNAL_DEPENDENCY: "Payments Operations",
    FailureDomain.PROCESS_OPERATIONS: "CX Operations",
}

# Specialized team owner mappings for key products
SPECIALIZED_OWNER_MAP = {
    "UPI": "Core Payments Engineering",
    "QR": "Core Payments Engineering",
    "OTP": "Platform Engineering",
    "SMS_GATEWAY": "DevOps / SRE",
    "INFRASTRUCTURE": "DevOps / SRE",
    "KYC": "Compliance & Onboarding Ops",
    "RECONCILIATION": "Finance & Settlement Ops",
}

# Financial and operational default assumptions (clearly synthetic)
DEFAULT_COST_PER_SUPPORT_CONTACT_INR = 350.0  # Avg blended cost per contact center/ticket contact in ₹
DEFAULT_FEE_MARGIN_RATE = 0.015               # 1.5% interchange / fee margin
DEFAULT_STORY_POINT_COST_INR = 30000.0        # Internal dev cost per Story Point for ROI calculation
DEFAULT_CUSTOMER_LTV_INR = 5000.0             # Estimated Customer Lifetime Value for churn modeling

DISCLAIMER_SYNTHETIC = "All figures are synthetic demonstration models for prototype evaluation."


# ==========================================
# MEMBER 1 CONSTANTS & CONVENIENCE ENUMS
# ==========================================
CHANNELS = ["ivr", "zendesk", "play_store"]

JOURNEY_FUND_TRANSFER = "Fund Transfer & Payments"
JOURNEY_ACCOUNT_SERVICES = "Account Services"
JOURNEY_CARDS_WALLETS = "Cards & Wallets"
JOURNEY_AUTH_SECURITY = "Authentication & Security"

JOURNEYS = [
    JOURNEY_FUND_TRANSFER,
    JOURNEY_ACCOUNT_SERVICES,
    JOURNEY_CARDS_WALLETS,
    JOURNEY_AUTH_SECURITY,
]

PRODUCT_UPI = "UPI"
PRODUCT_IMPS_NEFT = "IMPS / NEFT"
PRODUCT_DEBIT_CARD = "Debit Card"
PRODUCT_MOBILE_APP = "Mobile Banking App"

PRODUCTS = [
    PRODUCT_UPI,
    PRODUCT_IMPS_NEFT,
    PRODUCT_DEBIT_CARD,
    PRODUCT_MOBILE_APP,
]

FEATURE_TIMEOUT_HANDLING = "Transaction Timeout Handling"
FEATURE_OTP_SMS = "OTP / SMS Verification"
FEATURE_BIOMETRIC_LOGIN = "Biometric Login"
FEATURE_BALANCE_CHECK = "Balance Check"
FEATURE_BILL_PAYMENTS = "Bill Payments"

FEATURES = [
    FEATURE_TIMEOUT_HANDLING,
    FEATURE_OTP_SMS,
    FEATURE_BIOMETRIC_LOGIN,
    FEATURE_BALANCE_CHECK,
    FEATURE_BILL_PAYMENTS,
]
