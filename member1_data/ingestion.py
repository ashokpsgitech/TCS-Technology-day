import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
from shared.schemas import Feedback
from shared.config import RAW_FEEDBACK_FILE

# Set random seed for deterministic generation
random.seed(42)

# Names, phone numbers, emails, accounts, UPI IDs for PII injection
NAMES = ["Rajesh Kumar", "Amit Sharma", "Priya Patel", "Sunita Rao", "Deepak Gupta", 
         "Rohan Verma", "Sneha Iyer", "Vikram Singh", "Anjali Mehta", "Sanjay Joshi",
         "Karan Johar", "Preeti Zinta", "Rahul Dravid", "Sachin Tendulkar"]

PHONES = ["9876543210", "9123456789", "8765432109", "7654321098", "9988776655",
          "8887776665", "9998887776", "9555123456", "9444987654", "9333555222"]

EMAILS = ["rajesh@gmail.com", "amit.sharma@yahoo.com", "priya.patel@hotmail.com", 
          "sunita.rao@outlook.com", "deepak.gupta@rediffmail.com", "rohan.v@gmail.com",
          "sneha.iyer@company.in", "vikram.s@outlook.com", "anjali.mehta@yahoo.co.in",
          "sanjay.j@gmail.com"]

ACCOUNTS = ["123456789012", "987654321098", "555544443333", "111122223333", 
            "999988887777", "222233334444", "888899990000", "777766665555"]

UPI_IDS = ["rajesh@okaxis", "amit@okhdfcbank", "priya@okicici", "sunita@oksbi", 
           "deepak@okaxis", "rohan@okhdfcbank", "sneha@okicici", "vikram@oksbi",
           "anjali@okaxis", "sanjay@okhdfcbank"]

# Feedback Templates by Issue Category
# (15 categories representing realistic bank customer issues)
TEMPLATES = {
    "UPI_DEBIT_FAIL": [
        "Tried to send ₹{amount} to {upi_id} but it failed. My account {acc_num} was debited.",
        "I sent money using UPI, payment timed out, and the amount was deducted from my balance.",
        "Transaction to {name} was unsuccessful, but my account got debited. Refund my money.",
        "UPI payment of {amount} to {upi_id} shows failed, but balance is reduced. Please resolve.",
        "Money deducted but payment failed when sending to {upi_id}.",
        "UPI failed after debit. Account {acc_num} shows transaction success but receiver got nothing.",
        "Transaction timed out and amount disappeared from bank account.",
        "Recipient hasn't received money but balance reduced in account {acc_num}."
    ],
    "APP_LOGIN_CRASH": [
        "App keeps crashing when I open it on my phone. Cannot login.",
        "Since the last update, the app closes automatically when I try to log in. Please fix.",
        "Very buggy update! It crashes right after entering my passcode.",
        "Cannot even open the app, it just shows a black screen and stops working.",
        "App closes down on splash screen. Model is Samsung, OS is Android.",
        "Login screen freezes when entering pin. Frustrating!",
        "Every time I open the application, it crash within 2 seconds."
    ],
    "OTP_NOT_RECEIVED": [
        "I am trying to register, but I am not receiving any OTP on my mobile {phone}.",
        "SMS verification is not working. The OTP timed out.",
        "Waiting for the verification code to log in, but no message has arrived.",
        "OTP has not been sent to my registered number {phone} after multiple attempts.",
        "Not getting login OTP. Tried resending 5 times. Phone: {phone}.",
        "Verification code is delayed. Unable to complete transaction.",
        "SMS gateway seems to be down. No OTP coming for last one hour."
    ],
    "BIOMETRIC_FAIL": [
        "Biometric login is not working anymore. Had to enter PIN every time.",
        "Fingerprint authentication fails repeatedly. App says sensor error.",
        "Face ID is not recognized by the app. Please fix this bug.",
        "Unable to use biometric login after the new update.",
        "Fingerprint scanner prompt doesn't show up. Only password login works.",
        "Face recognition is not working in low light or at all."
    ],
    "REFUND_DELAY": [
        "Failed transaction of ₹{amount} has not been refunded to my account {acc_num} yet.",
        "It's been {days} days and I haven't received my refund for the failed bill payment.",
        "My UPI transfer failed, and it said refund in 48 hours. Still waiting.",
        "Refund not credited to {acc_num} for the failed transfer done on {date}.",
        "Where is my refund for failed payment to {name}? Balance debited from {acc_num} but no refund yet.",
        "Extremely slow refund system. Need my money back ASAP."
    ],
    "BALANCE_INCORRECT": [
        "The app shows a wrong balance for account {acc_num}. It's not updating.",
        "Balance display is incorrect. It shows older balance even after transactions.",
        "Balance checked in the app is different from my mini statement.",
        "Unable to fetch account balance. It keeps loading and shows error.",
        "My account balance shows 0.00 but I have funds. Please fix balance query.",
        "Server error when checking account balance. Tried multiple times."
    ],
    "BILL_PAY_TIMEOUT": [
        "Paid electricity bill of ₹{amount} via UPI. Transaction timed out but money debited.",
        "My phone recharge failed, but balance was deducted. UPI ID was {upi_id}.",
        "DTH recharge timed out. Money debited from my bank account {acc_num}.",
        "Bill payment failed, but transaction status says success on bank account.",
        "Credit card bill payment of ₹{amount} is pending since yesterday, but money debited.",
        "Timeout error while processing broadband bill. Money deducted."
    ],
    "CARD_BLOCK_REQ": [
        "I lost my debit card and I am trying to block it, but the app gives an error.",
        "Cannot block my card through the app. Please block it immediately.",
        "Blocking feature is not working. Very unsafe app!",
        "Need to temporarily lock my credit card, but screen freezes.",
        "Lost my card and trying to block. App is stuck. Card last digits: 4321.",
        "Unable to disable international usage on my debit card."
    ],
    "ACCOUNT_LINK_FAIL": [
        "Failed to link my account {acc_num}. SMS verification failed.",
        "The app is unable to detect my SIM card for account verification.",
        "Getting SMS sending error while linking my bank account.",
        "It says my phone number {phone} is not registered with the bank, which is wrong.",
        "Registration fails at SIM verification step. Message not sending.",
        "Unable to bind device with my bank profile."
    ],
    "DAILY_LIMIT_ERROR": [
        "Getting daily limit exceeded error when sending just ₹{amount}.",
        "Why is my UPI daily limit blocked? I only did one small transaction today.",
        "Cannot transfer money. It says transaction limit reached.",
        "Limit exceeded error is showing up for account {acc_num}.",
        "Transaction rejected due to daily usage limit, but I have not sent anything today.",
        "Limit error when sending to {upi_id}."
    ],
    "KYC_REJECTION": [
        "My video KYC was rejected for no reason. Uploaded all documents.",
        "KYC is pending for {days} days now. App does not let me upload documents.",
        "Why is my KYC verification failing? I submitted my PAN and Aadhaar.",
        "Document verification rejected. Customer support is not helping.",
        "Video KYC agent did not connect. App timed out.",
        "KYC status shows rejected. Support email {email} is not responding."
    ],
    "CHARGE_DISPUTE": [
        "I was charged an extra fee of ₹{amount} on my account {acc_num} without explanation.",
        "Why was my account debited for SMS charges twice this month?",
        "Unrecognized transaction of ₹{amount} on my credit card.",
        "Hidden charges debited from my account. Need explanation.",
        "Disputed interest charge of ₹{amount} on my loan account."
    ],
    "BENEFICIARY_ADD_FAIL": [
        "Cannot add a new beneficiary for transfer. The app shows error.",
        "Tried to add payee {name} with account {acc_num}, but verification timed out.",
        "Beneficiary activation is taking forever. It should be instant.",
        "Unable to save bank details for fund transfer.",
        "Getting error while adding beneficiary: activation OTP not coming."
    ],
    "STATEMENT_DOWNLOAD_FAIL": [
        "Statement download fails. It says server error.",
        "Need to download PDF statement for my account {acc_num}, but it doesn't download.",
        "E-statement request is not working. Checked my email {email} but nothing came.",
        "App crashes when I click on download statement.",
        "Unable to fetch account statement for last 6 months."
    ],
    "NOTIFICATION_DELAY": [
        "I do not receive any SMS alerts for my debits and credits on {phone}.",
        "Push notifications are delayed by hours. Very risky.",
        "Did not get transaction notification for UPI transfer of ₹{amount}.",
        "SMS alerts are completely stopped for account {acc_num}."
    ]
}

def generate_synthetic_feedback(count: int = 1000) -> List[Feedback]:
    """
    Generates realistic customer feedback records based on templates with PII injection.
    """
    feedback_list = []
    channels = ["ivr", "zendesk", "play_store"]
    
    # 7-day time window leading up to today
    base_date = datetime.now() - timedelta(days=7)
    
    categories = list(TEMPLATES.keys())
    
    for i in range(count):
        fb_id = f"FB-{i+1:04d}"
        
        # Pick category
        # Assign different probabilities to simulate realistic volumes (e.g. UPI failures are high)
        weights = [1.5 if c in ["UPI_DEBIT_FAIL", "APP_LOGIN_CRASH", "OTP_NOT_RECEIVED", "REFUND_DELAY"] else 0.8 for c in categories]
        category = random.choices(categories, weights=weights, k=1)[0]
        
        # Select template
        template = random.choice(TEMPLATES[category])
        
        # Construct template values
        amount = random.randint(100, 50000)
        upi_id = random.choice(UPI_IDS)
        acc_num = random.choice(ACCOUNTS)
        name = random.choice(NAMES)
        phone = random.choice(PHONES)
        email = random.choice(EMAILS)
        days = random.randint(2, 10)
        date = (base_date + timedelta(days=random.randint(0, 5))).strftime("%Y-%m-%d")
        
        # Interpolate
        text = template.format(
            amount=amount,
            upi_id=upi_id,
            acc_num=acc_num,
            name=name,
            phone=phone,
            email=email,
            days=days,
            date=date
        )
        
        # Choose channel
        channel = random.choices(channels, weights=[0.25, 0.45, 0.30], k=1)[0]
        
        # Timestamp
        seconds_offset = random.randint(0, 7 * 24 * 3600)
        timestamp = (base_date + timedelta(seconds=seconds_offset)).isoformat() + "Z"
        
        fb = Feedback(
            id=fb_id,
            channel=channel,
            timestamp=timestamp,
            text=text
        )
        feedback_list.append(fb)
        
    return feedback_list

def load_feedback(path_or_data: Optional[str] = None) -> List[Feedback]:
    """
    Loads raw customer feedback from a JSON file.
    If the file does not exist, generates synthetic feedback, saves it, and returns it.
    """
    file_path = Path(path_or_data) if path_or_data else RAW_FEEDBACK_FILE
    
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return [Feedback(**item) for item in data]
    else:
        # Generate and save
        print(f"File {file_path} not found. Generating 1050 synthetic feedback records...")
        feedbacks = generate_synthetic_feedback(1050)
        
        # Ensure parent directories exist
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, "w", encoding="utf-8") as f:
            # Serialize using Pydantic mode
            json.dump([fb.model_dump() for fb in feedbacks], f, indent=2)
            
        return feedbacks
