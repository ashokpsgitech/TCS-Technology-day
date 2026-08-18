"""
BankPulse AI - Deliverables Generator (Member 3)
Generates the official output JSON files required by Member 4:
1. impact_results.json
2. prioritized_backlog.json
3. interventions.json
4. simulation_results.json
5. outcomes.json
"""

import json
import os
import sys
from typing import Dict, Any, List

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from shared.schemas import ImpactAssessment, PrioritizedIssue, Intervention, SimulationResult, Outcome
from member3_decision.impact import calculate_business_impact
from member3_decision.prioritization import generate_priority_backlog
from member3_decision.interventions import generate_all_interventions
from member3_decision.simulation import simulate_intervention
from member3_decision.outcomes import measure_outcome
from member3_decision.learning import HistoricalLearningEngine


def generate_all_deliverables(
    input_file_path: str = "data/synthetic/mock_member3_inputs.json",
    output_dir: str = "data/deliverables",
) -> Dict[str, Any]:
    """
    Executes Member 3's complete pipeline on input issues, evidence, and RCA results,
    then persists all 5 deliverables to output_dir.
    """
    os.makedirs(output_dir, exist_ok=True)

    with open(input_file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    issues = data["issues"]
    evidence_list = data["evidence"]
    rca_list = data["rca"]

    ev_map = {e["issue_id"]: e for e in evidence_list}
    rca_map = {r["issue_id"]: r for r in rca_list}

    # 1. Calculate Business Impact & VaR for each issue
    impact_results: List[ImpactAssessment] = []
    impact_map: Dict[str, ImpactAssessment] = {}

    for issue in issues:
        iid = issue["issue_id"]
        ev = ev_map.get(iid)
        impact = calculate_business_impact(issue=issue, evidence=ev)
        impact_results.append(impact)
        impact_map[iid] = impact

    # Save 1. impact_results.json
    impact_file = os.path.join(output_dir, "impact_results.json")
    with open(impact_file, "w", encoding="utf-8") as f:
        json.dump([i.model_dump() for i in impact_results], f, indent=2)

    # 2. Prioritize Backlog
    backlog: List[PrioritizedIssue] = generate_priority_backlog(
        issues=issues,
        evidence_list=evidence_list,
        rca_list=rca_list,
        impact_list=impact_results,
    )

    # Save 2. prioritized_backlog.json
    backlog_file = os.path.join(output_dir, "prioritized_backlog.json")
    with open(backlog_file, "w", encoding="utf-8") as f:
        json.dump([b.model_dump() for b in backlog], f, indent=2)

    # 3. Generate Interventions
    interventions: List[Intervention] = generate_all_interventions(
        backlog=backlog,
        rca_list=rca_list,
    )

    # Save 3. interventions.json
    interventions_file = os.path.join(output_dir, "interventions.json")
    with open(interventions_file, "w", encoding="utf-8") as f:
        json.dump([inv.model_dump() for inv in interventions], f, indent=2)

    # 4. Run What-If Simulation on Rank #1 issue (e.g. UPI Timeout: 60% reduction, 5 SP, 7 days)
    top_issue_id = backlog[0].issue_id
    simulation = simulate_intervention(
        issue_id=top_issue_id,
        backlog=backlog,
        expected_reduction_pct=60.0,
        effort_story_points=5,
        implementation_days=7,
    )

    # Save 4. simulation_results.json
    sim_file = os.path.join(output_dir, "simulation_results.json")
    with open(sim_file, "w", encoding="utf-8") as f:
        json.dump([simulation.model_dump()], f, indent=2)

    # 5. Measure Outcomes on historical/active fix
    top_intervention = interventions[0]
    measured_outcome = measure_outcome(
        intervention=top_intervention,
        pre_metric=1284.0,   # 1,284 complaints/month before fix
        post_metric=472.0,   # 472 complaints/month after fix
        target_metric=642.0, # 50% target reduction
        kpi_name="Monthly UPI Timeout & Debit Complaints",
    )

    # Save 5. outcomes.json
    outcomes_file = os.path.join(output_dir, "outcomes.json")
    with open(outcomes_file, "w", encoding="utf-8") as f:
        json.dump([measured_outcome.model_dump()], f, indent=2)

    return {
        "impact_results": [i.model_dump() for i in impact_results],
        "prioritized_backlog": [b.model_dump() for b in backlog],
        "interventions": [inv.model_dump() for inv in interventions],
        "simulation_results": [simulation.model_dump()],
        "outcomes": [measured_outcome.model_dump()],
    }


if __name__ == "__main__":
    results = generate_all_deliverables()
    print("Successfully generated all 5 Member 3 deliverables:")
    print("1. data/deliverables/impact_results.json")
    print("2. data/deliverables/prioritized_backlog.json")
    print("3. data/deliverables/interventions.json")
    print("4. data/deliverables/simulation_results.json")
    print("5. data/deliverables/outcomes.json")
