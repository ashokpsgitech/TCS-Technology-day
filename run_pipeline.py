import json
from member1_data import load_feedback, build_issue_clusters
from shared.config import (
    RAW_FEEDBACK_FILE,
    SANITIZED_FEEDBACK_FILE,
    ISSUE_CLUSTERS_FILE,
    JOURNEY_MAPPING_FILE
)

def main():
    print("==================================================")
    print("Starting BankPulse AI - Member 1 Ingestion Pipeline")
    print("==================================================")
    
    # 1. Load or dynamically generate raw feedback (1,000+ items across 3 channels)
    print("\n[Step 1] Loading raw customer feedback...")
    raw_feedbacks = load_feedback()
    print(f"-> Loaded {len(raw_feedbacks)} feedback records.")
    print(f"-> Saved to: {RAW_FEEDBACK_FILE}")

    # 2. Run the PII scrubber, cluster complaints, map journeys, features, and products
    print("\n[Step 2] Running PII sanitization, clustering, and journey mapping...")
    issues = build_issue_clusters(raw_feedbacks)
    print(f"-> Generated {len(issues)} issue clusters.")
    
    # 3. Print verification stats
    print("\n[Step 3] Verifying output files...")
    print(f"-> Sanitized Feedback saved to: {SANITIZED_FEEDBACK_FILE} ({SANITIZED_FEEDBACK_FILE.exists()})")
    print(f"-> Issue Clusters saved to: {ISSUE_CLUSTERS_FILE} ({ISSUE_CLUSTERS_FILE.exists()})")
    print(f"-> Journey Mapping saved to: {JOURNEY_MAPPING_FILE} ({JOURNEY_MAPPING_FILE.exists()})")

    # Sample output check
    if ISSUE_CLUSTERS_FILE.exists():
        with open(ISSUE_CLUSTERS_FILE, "r", encoding="utf-8") as f:
            clusters = json.load(f)
            print(f"\n[Success] Sample discovered clusters (showing first 3):")
            for idx, c in enumerate(clusters[:3]):
                print(f"  {idx+1}. {c['issue_id']} - {c['issue_name']}: {len(c['feedback_ids'])} complaints across {c['channels']}")
    print("\nPipeline run complete!")

if __name__ == "__main__":
    main()
