import random
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any

def generate_telemetry_event(
    event_id: str,
    timestamp: datetime,
    service: str,
    endpoint: str,
    http_status: int,
    latency_ms: int,
    switch_code: str = "NPCI_SUCCESS",
    partner: str = "NPCI",
    amount_inr: float = 0.0
) -> Dict[str, Any]:
    """Helper to structure a single telemetry event dict."""
    return {
        "event_id": event_id,
        "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "service": service,
        "endpoint": endpoint,
        "http_status": http_status,
        "latency_ms": latency_ms,
        "switch_code": switch_code,
        "partner": partner,
        "amount_inr": amount_inr
    }

def generate_telemetry(
    num_events: int = 5000,
    seed: int = 42,
    base_time: str = "2026-08-18T00:00:00Z"
) -> List[Dict[str, Any]]:
    """
    Generates a realistic set of telemetry events, incorporating:
    - Normal banking telemetry (HTTP 200, low latency).
    - Periodic background noise errors (occasional 500s or timeouts).
    - Specific standard distributions.
    """
    random.seed(seed)
    events = []
    
    start_dt = datetime.strptime(base_time, "%Y-%m-%dT%H:%M:%SZ")
    
    # Standard configuration templates
    services = {
        "UPI_TRANSFER": {
            "endpoint": "/api/v2/upi/transfer",
            "normal_latency": (150, 450),
            "partners": ["HDFC", "ICICI", "SBI", "AXIS"]
        },
        "QR_PAYMENT": {
            "endpoint": "/api/v2/payment/qr",
            "normal_latency": (200, 600),
            "partners": ["PAYTM", "PHONEPE", "NPCI"]
        },
        "ACCOUNT_BALANCE": {
            "endpoint": "/api/v1/accounts/balance",
            "normal_latency": (50, 150),
            "partners": ["CORE_BANKING"]
        },
        "SMS_OTP": {
            "endpoint": "/api/v1/auth/otp",
            "normal_latency": (100, 250),
            "partners": ["SMS_GUPSHUP", "TWILIO"]
        },
        "BILL_PAYMENT": {
            "endpoint": "/api/v1/bills/pay",
            "normal_latency": (300, 900),
            "partners": ["BHARAT_BILLPAY"]
        }
    }

    service_keys = list(services.keys())
    
    for i in range(num_events):
        event_id = f"TEL-{i+1:05d}"
        
        # Distribute events over a 24-hour period
        offset_seconds = random.randint(0, 86400)
        event_time = start_dt + timedelta(seconds=offset_seconds)
        
        # Pick service with weighted distribution
        service = random.choices(
            service_keys, 
            weights=[40, 25, 15, 10, 10], 
            k=1
        )[0]
        
        srv_conf = services[service]
        endpoint = srv_conf["endpoint"]
        partner = random.choice(srv_conf["partners"])
        
        # Determine success vs failure based on standard rate (e.g., 98.5% success rate baseline)
        is_success = random.random() < 0.985
        
        if is_success:
            http_status = 200
            latency = random.randint(*srv_conf["normal_latency"])
            switch_code = "NPCI_SUCCESS" if service in ["UPI_TRANSFER", "QR_PAYMENT"] else "SUCCESS"
        else:
            # Generate random error noise
            error_type = random.choice(["TIMEOUT", "SERVER_ERROR", "BAD_REQUEST"])
            if error_type == "TIMEOUT":
                http_status = 504
                latency = random.randint(10000, 15000)
                switch_code = "NPCI_U30" if service in ["UPI_TRANSFER", "QR_PAYMENT"] else "GATEWAY_TIMEOUT"
            elif error_type == "SERVER_ERROR":
                http_status = 500
                latency = random.randint(500, 2000)
                switch_code = "SYSTEM_ERR"
            else:
                http_status = 400
                latency = random.randint(50, 200)
                switch_code = "INVALID_REQ"
                
        amount = 0.0
        if service in ["UPI_TRANSFER", "QR_PAYMENT", "BILL_PAYMENT"]:
            amount = round(random.uniform(10.0, 100000.0), 2)
            
        events.append(
            generate_telemetry_event(
                event_id=event_id,
                timestamp=event_time,
                service=service,
                endpoint=endpoint,
                http_status=http_status,
                latency_ms=latency,
                switch_code=switch_code,
                partner=partner,
                amount_inr=amount
            )
        )
        
    # Sort events by timestamp
    events.sort(key=lambda x: x["timestamp"])
    return events


def inject_incident_telemetry(
    incident_type: str,
    base_events: List[Dict[str, Any]],
    start_time: str,
    duration_minutes: int = 30,
    volume: int = 100
) -> List[Dict[str, Any]]:
    """
    Injects custom operational failure events at a specific time range to simulate an incident.
    """
    start_dt = datetime.strptime(start_time, "%Y-%m-%dT%H:%M:%SZ")
    injected_events = []
    
    for i in range(volume):
        event_id = f"TEL-INJ-{incident_type[:3]}-{i+1:04d}"
        
        # Spread events across the incident window
        offset_seconds = random.randint(0, duration_minutes * 60)
        event_time = start_dt + timedelta(seconds=offset_seconds)
        
        if incident_type == "OTP_GATEWAY_FAILURE":
            # OTP failure: high SMS gateway latency, failed status codes, specific partner issues
            service = "SMS_OTP"
            endpoint = "/api/v1/auth/otp"
            http_status = 504
            latency = random.randint(60000, 75000)  # > 60 seconds delivery latency
            switch_code = "SMS_GATEWAY_TIMEOUT"
            partner = "SMS_GUPSHUP"
            amount = 0.0
            
        elif incident_type == "NPCI_OUTAGE":
            # UPI failure: NPCI timeout/outage codes, 504 gateway timeouts
            service = "UPI_TRANSFER"
            endpoint = "/api/v2/upi/transfer"
            http_status = 504
            latency = random.randint(12000, 15000)
            switch_code = random.choice(["NPCI_U30", "NPCI_U69"])
            partner = random.choice(["HDFC", "ICICI", "SBI"])
            amount = round(random.uniform(500.0, 50000.0), 2)
            
        elif incident_type == "INTERNAL_API_FAILURE":
            # Internal platform issue: HTTP 500, database locking, high latency
            service = "ACCOUNT_BALANCE"
            endpoint = "/api/v1/accounts/balance"
            http_status = 500
            latency = random.randint(8000, 12000)
            switch_code = "DB_LOCK_TIMEOUT"
            partner = "CORE_BANKING"
            amount = 0.0
            
        else:
            continue
            
        injected_events.append(
            generate_telemetry_event(
                event_id=event_id,
                timestamp=event_time,
                service=service,
                endpoint=endpoint,
                http_status=http_status,
                latency_ms=latency,
                switch_code=switch_code,
                partner=partner,
                amount_inr=amount
            )
        )
        
    combined = base_events + injected_events
    combined.sort(key=lambda x: x["timestamp"])
    return combined

def save_telemetry_to_json(events: List[Dict[str, Any]], filepath: str) -> None:
    """Saves telemetry events list to a JSON file, creating directories if needed."""
    directory = os.path.dirname(filepath)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(events, f, indent=2)
    print(f"Saved {len(events)} telemetry events to {filepath}")

if __name__ == "__main__":
    # When run directly, generate a default synthetic dataset of 5,000 baseline telemetry logs
    # and save it to data/synthetic/telemetry.json for use by other modules.
    print("Generating baseline telemetry dataset...")
    base_events = generate_telemetry(num_events=5000, base_time="2026-08-18T00:00:00Z")
    
    # Inject NPCI_OUTAGE incident around 10:15
    events_with_incidents = inject_incident_telemetry(
        incident_type="NPCI_OUTAGE",
        base_events=base_events,
        start_time="2026-08-18T10:15:00Z",
        duration_minutes=15,
        volume=100
    )
    
    # Inject OTP Gateway failure around 14:00
    events_with_incidents = inject_incident_telemetry(
        incident_type="OTP_GATEWAY_FAILURE",
        base_events=events_with_incidents,
        start_time="2026-08-18T14:00:00Z",
        duration_minutes=20,
        volume=80
    )
    
    # Save the file
    save_path = os.path.join("data", "synthetic", "telemetry.json")
    save_telemetry_to_json(events_with_incidents, save_path)
