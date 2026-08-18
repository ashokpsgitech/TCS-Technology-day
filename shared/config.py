import os
from pathlib import Path

# Base workspace path
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"

# Make sure all directories exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, SYNTHETIC_DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Data file paths
RAW_FEEDBACK_FILE = RAW_DATA_DIR / "feedback.json"
SANITIZED_FEEDBACK_FILE = PROCESSED_DATA_DIR / "sanitized_feedback.json"
ISSUE_CLUSTERS_FILE = PROCESSED_DATA_DIR / "issue_clusters.json"
JOURNEY_MAPPING_FILE = PROCESSED_DATA_DIR / "journey_mapping.json"
TELEMETRY_FILE = PROCESSED_DATA_DIR / "telemetry.json"
