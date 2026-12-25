
import sys
import os
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.rule_gatekeeper import RuleGatekeeper, GatekeeperOutput
from agents.resource_matching_agent import ResourceMatchingAgent
from agents.agent_orchestrator import AgentOrchestrator, OrchestratorOutput, DecisionOutput

# Mock classes for testing
@dataclass
class MockDecisionOutput:
    final_need: str
    secondary_needs: List[str]
    final_quantity: str
    final_location: str
    final_urgency: int
    urgency_breakdown: Dict[str, float]
    escalation_level: str = "none"
    escalation_reason: str = ""
    function_calls: List[Any] = field(default_factory=list)
    confidence: float = 0.9

class MockDecisionAgent:
    def decide(self, semantic_dict, text):
        return MockDecisionOutput(
            final_need="rescue",
            secondary_needs=["medical", "food"],
            final_quantity="5",
            final_location="Tambaram",
            final_urgency=85,
            urgency_breakdown={
                "severity": 90,
                "trend": 80,
                "vulnerability": 80,
                "context": 90
            }
        )

# Test function
def test_multi_need_orchestration():
    print("Testing Multi-Need Logic...")
    
    # 1. Setup Orchestrator with mock Decision Agent
    orchestrator = AgentOrchestrator(api_key="fake_key")
    orchestrator.decision_agent = MockDecisionAgent()
    # Disable other agents for isolation
    orchestrator.semantic_agent = None 
    orchestrator.location_agent = None
    orchestrator.news_agent = None
    orchestrator.poi_agent = None
    orchestrator.advisory_agent = None
    orchestrator.explanation_agent = None
    
    # 2. Run Process
    print("Running orchestrator.process()...")
    result = orchestrator.process(
        text="Flood victims trapped at Tambaram with injuries, need food too.",
        sender_id="test_user"
    )
    
    # 3. Validation
    print("\n--- Results ---")
    print(f"Primary Need: {result.need}")
    print(f"Secondary Needs: {result.secondary_needs}")
    print(f"Urgency: {result.urgency}")
    print(f"Urgency Breakdown: {result.urgency_breakdown}")
    
    # Assertions
    assert result.need == "rescue", f"Expected rescue, got {result.need}"
    assert "medical" in result.secondary_needs, "Missing medical in secondary needs"
    assert "food" in result.secondary_needs, "Missing food in secondary needs"
    assert result.urgency == 85, f"Expected 85, got {result.urgency}"
    assert result.urgency_breakdown['severity'] == 90, "Breakdown mismatch"
    
    print("\n✅ Multi-Need Logic Verified!")

    # 4. Resource Matching (Partial Integration)
    print("\nTesting Resource Matching Integration...")
    # Matches 'rescue', 'medical', 'food' against default registry
    # Ensure resource summary mentions matches for multiple needs?
    # Since we use default resource registry, it might be empty or valid.
    # We'll just print it.
    print(f"Resource Summary: {result.resource_summary}")
    print(f"Matched Resources: {len(result.matched_resources)}")

if __name__ == "__main__":
    test_multi_need_orchestration()
