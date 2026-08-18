"""
BankPulse AI - Recurrence Engine (Member 3A)
Calculates multi-dimensional recurrence metrics, unique customer deduplication,
repeat contact rates, temporal velocity, acceleration, and composite recurrence multiplier.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import math
from dateutil import parser as date_parser


def calculate_recurrence(
    issue_id: str,
    feedback_records: Optional[List[Dict[str, Any]]] = None,
    reference_timestamp: Optional[str] = None,
    default_total: int = 20,
    default_unique: int = 18,
    channels: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Computes recurrence metrics from a list of feedback records belonging to an issue.
    If raw feedback list is not available, uses fallback counts.

    Crucial rule: 100 complaints from 1 customer is NOT equal to 100 independent customers.

    Returns:
        Dict with:
            - total_occurrences: int
            - unique_customers: int
            - repeat_contact_rate: float (0.0 to 1.0)
            - trend_7d_velocity: float (complaints per day in last 7d)
            - trend_30d_velocity: float (complaints per day in last 30d)
            - acceleration: float (ratio of recent velocity to historical baseline)
            - channel_spread: int (number of distinct channels)
            - recurrence_multiplier: float (1.0 to 3.0 scale)
    """
    if feedback_records is None:
        # Fallback heuristic calculation if raw records are not passed
        total = max(1, default_total)
        unique = max(1, min(default_unique, total))
        repeat_rate = round((total - unique) / total, 3)
        num_channels = len(channels) if channels else 2
        channel_mult = 1.0 + (0.15 * max(0, num_channels - 1))
        recurrence_multiplier = round(min(3.0, max(1.0, 1.0 + (repeat_rate * 0.8) + (channel_mult - 1.0))), 2)
        
        return {
            "issue_id": issue_id,
            "total_occurrences": total,
            "unique_customers": unique,
            "repeat_contact_rate": repeat_rate,
            "trend_7d_velocity": round(total / 7.0, 2),
            "trend_30d_velocity": round(total / 30.0, 2),
            "acceleration": 1.25,
            "channel_spread": num_channels,
            "recurrence_multiplier": recurrence_multiplier,
            # P3: Explicit provenance — no silent blending of real and estimated values
            "data_provenance": "ESTIMATED",
        }

    total_occurrences = len(feedback_records)
    if total_occurrences == 0:
        return {
            "issue_id": issue_id,
            "total_occurrences": 0,
            "unique_customers": 0,
            "repeat_contact_rate": 0.0,
            "trend_7d_velocity": 0.0,
            "trend_30d_velocity": 0.0,
            "acceleration": 1.0,
            "channel_spread": 0,
            "recurrence_multiplier": 1.0,
        }

    # 1. Unique Customer Deduplication
    unique_customer_ids = set()
    channels_seen = set()
    timestamps = []

    for fb in feedback_records:
        # Use customer_id if present, else proxy via id or channel-specific hash
        cust_id = fb.get("customer_id") or fb.get("user_id") or fb.get("id")
        if cust_id:
            unique_customer_ids.add(str(cust_id))
        
        ch = fb.get("channel") or fb.get("original_channel")
        if ch:
            channels_seen.add(ch.lower())
            
        ts_str = fb.get("timestamp")
        if ts_str:
            try:
                dt = date_parser.parse(ts_str)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                timestamps.append(dt)
            except Exception:
                pass

    unique_customers = max(1, len(unique_customer_ids))
    repeat_contact_rate = round((total_occurrences - unique_customers) / total_occurrences, 3)
    channel_spread = max(1, len(channels_seen))

    # 2. Velocity and Acceleration over time
    if reference_timestamp:
        try:
            ref_dt = date_parser.parse(reference_timestamp)
            if ref_dt.tzinfo is None:
                ref_dt = ref_dt.replace(tzinfo=timezone.utc)
        except Exception:
            ref_dt = max(timestamps) if timestamps else datetime.now(timezone.utc)
    else:
        ref_dt = max(timestamps) if timestamps else datetime.now(timezone.utc)

    recent_7d_count = 0
    prior_window_count = 0

    if timestamps:
        for dt in timestamps:
            delta_days = (ref_dt - dt).total_seconds() / 86400.0
            if 0 <= delta_days <= 7.0:
                recent_7d_count += 1
            elif 7.0 < delta_days <= 30.0:
                prior_window_count += 1
            elif delta_days < 0:
                # If event is slightly ahead due to clock skew, treat as recent
                recent_7d_count += 1

        recent_7d_velocity = recent_7d_count / 7.0
        baseline_velocity = prior_window_count / 23.0 if prior_window_count > 0 else (total_occurrences / 30.0)
        
        # Acceleration is ratio of recent velocity to historical baseline
        effective_baseline = max(baseline_velocity, 0.1)
        raw_acceleration = recent_7d_velocity / effective_baseline
        acceleration = round(min(5.0, max(0.2, raw_acceleration)), 2)
    else:
        recent_7d_velocity = total_occurrences / 7.0
        baseline_velocity = total_occurrences / 30.0
        acceleration = 1.0

    # 3. Composite Recurrence Multiplier Calculation
    # Formula:
    # Base: 1.0
    # + (acceleration capped contribution: up to +0.8)
    # + (repeat_contact_rate contribution: up to +0.6)
    # + (cross_channel spread bonus: +0.2 per additional channel beyond 1, max +0.6)
    # Total range: [1.0, 3.0]

    accel_contribution = max(0.0, min(0.8, (acceleration - 1.0) * 0.4))
    repeat_contribution = max(0.0, min(0.6, repeat_contact_rate * 1.0))
    channel_contribution = max(0.0, min(0.6, (channel_spread - 1) * 0.25))

    raw_multiplier = 1.0 + accel_contribution + repeat_contribution + channel_contribution
    recurrence_multiplier = round(min(3.0, max(1.0, raw_multiplier)), 2)

    return {
        "issue_id": issue_id,
        "total_occurrences": total_occurrences,
        "unique_customers": unique_customers,
        "repeat_contact_rate": repeat_contact_rate,
        "trend_7d_velocity": round(recent_7d_velocity, 2),
        "trend_30d_velocity": round(baseline_velocity, 2),
        "acceleration": acceleration,
        "channel_spread": channel_spread,
        "recurrence_multiplier": recurrence_multiplier,
        # P3: REAL = actual timestamps and customer_ids were processed
        "data_provenance": "REAL",
    }
