from typing import Dict, Tuple, Any

# Default EVI evaluation thresholds: (min_val_inclusive, max_val_exclusive)
DEFAULT_THRESHOLDS = {
    "WEAK": (0.0, 30.0),
    "MODERATE": (30.0, 60.0),
    "STRONG": (60.0, 80.0),
    "VERY STRONG": (80.0, 100.0)
}

def calculate_evi(matching_events: int, total_feedback: int) -> float:
    """
    Calculates EVI: Percentage of complaints with matching operational evidence.
    """
    if total_feedback <= 0:
        return 0.0
    # Bound matching events to total feedback just in case of dirty data
    matching_events = min(matching_events, total_feedback)
    return round((matching_events / total_feedback) * 100.0, 1)

def get_evi_label(evi: float, thresholds: Dict[str, Tuple[float, float]] = None) -> str:
    """
    Returns a text classification of the evidence verification index.
    Allows custom thresholds to be passed.
    """
    thresh = thresholds or DEFAULT_THRESHOLDS
    
    # Ensure EVI is between 0 and 100
    evi = max(0.0, min(evi, 100.0))
    
    for label, (low, high) in thresh.items():
        # Handle the boundary of 100.0 or the highest category
        if label == "VERY STRONG" and evi >= 80.0:
            return "VERY STRONG"
        if low <= evi < high:
            return label
            
    return "UNKNOWN"

def get_evi_summary(matching_events: int, total_feedback: int, thresholds: Dict[str, Tuple[float, float]] = None) -> Dict[str, Any]:
    """
    Combines calculation and labeling into a single summary output.
    """
    evi = calculate_evi(matching_events, total_feedback)
    label = get_evi_label(evi, thresholds)
    return {
        "evi": evi,
        "label": label,
        "matching_events": matching_events,
        "total_feedback": total_feedback
    }
