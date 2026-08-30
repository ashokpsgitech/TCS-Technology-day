import json
import pytest
from pathlib import Path
from run_pipeline import run_full_pipeline
from shared.llm_client import BankPulseLLMClient

def test_master_pipeline_execution():
    """Verify that run_full_pipeline executes end-to-end across all 3 members without error."""
    demo_client = BankPulseLLMClient(provider="demo")
    results = run_full_pipeline(num_feedback=50, num_telemetry=50, llm_client=demo_client)
    
    assert "issues" in results
    assert "evidence" in results
    assert "rca" in results
    assert "impacts" in results
    assert "backlog" in results
    assert "interventions" in results
    assert "simulation" in results
    assert "outcome" in results
    
    # Assert counts
    assert len(results["issues"]) > 0
    assert len(results["evidence"]) == len(results["issues"])
    assert len(results["rca"]) == len(results["issues"])
    assert len(results["impacts"]) == len(results["issues"])
    assert len(results["backlog"]) == len(results["issues"])
    assert len(results["interventions"]) == len(results["issues"])
    
    # Assert rank sorting
    backlog = results["backlog"]
    ranks = [b.rank for b in backlog]
    assert ranks == list(range(1, len(backlog) + 1))
    
    # Assert 2D scores exist
    for b in backlog:
        assert b.score_breakdown.problem_priority_score >= 0.0
        assert 0.0 <= b.score_breakdown.decision_confidence_score <= 1.0
        assert b.value_at_risk_inr >= 0.0
    
    # Assert deliverable files exist
    output_dir = Path("data/deliverables")
    assert (output_dir / "impact_results.json").exists()
    assert (output_dir / "prioritized_backlog.json").exists()
    assert (output_dir / "interventions.json").exists()
    assert (output_dir / "simulation_results.json").exists()
    assert (output_dir / "outcomes.json").exists()
