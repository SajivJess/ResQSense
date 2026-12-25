"""
Agent Demo - Demonstrates the Multi-Agent LLM Workflow

Run this script to see all agents working together.
"""

import os
import json
from datetime import datetime

# Add parent to path for imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import AgentOrchestrator


def main():
    print("=" * 70)
    print("GRASP MULTI-AGENT LLM WORKFLOW DEMONSTRATION")
    print("=" * 70)
    print()
    print("Architecture:")
    print("  0. Rule Gatekeeper (Controller - NOT LLM)")
    print("  1. Semantic Agent (Gemini Text)")
    print("  2. Location Agent (Gemini + Maps Grounding)")
    print("  3. Decision Agent (Gemini Function Calling)")
    print("  4. Advisory Agent (RAG/Vector DB)")
    print("  5. Explanation Agent (Gemini Narrative)")
    print()
    
    # Check for API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("⚠️  GEMINI_API_KEY not set. Running in rule-based fallback mode.")
        print("   Set the environment variable for full LLM functionality.")
    else:
        print("✓ Gemini API key detected. Full LLM mode enabled.")
    print()
    
    # Create orchestrator
    orchestrator = AgentOrchestrator(api_key=api_key)
    
    # Test cases
    test_cases = [
        {
            "text": "Family of 5 trapped at Tambaram Railway Station. Need rescue urgently!",
            "description": "High urgency rescue with specific location"
        },
        {
            "text": "Elderly couple need water near IIT Madras. Running out.",
            "description": "Vulnerable group with landmark location"
        },
        {
            "text": "Someone stuck in my area. Help!",
            "description": "Vague location (should be blocked)"
        },
        {
            "text": "Child sick at school, need medical help immediately",
            "description": "Medical emergency with vulnerable group"
        },
        {
            "text": "I'm hungry, need rescue now",
            "description": "Invalid inference (hunger ≠ rescue)"
        }
    ]
    
    results = []
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'='*70}")
        print(f"TEST {i}: {test['description']}")
        print(f"{'='*70}")
        print(f"Input: \"{test['text']}\"")
        print()
        
        # Process
        result = orchestrator.process(test['text'])
        results.append(result)
        
        # Show outputs
        print("FINAL OUTPUTS:")
        print(f"  Need:      {result.need}")
        print(f"  Quantity:  {result.quantity}")
        print(f"  Location:  {result.location}")
        print(f"  Urgency:   {result.urgency}/100")
        print(f"  Escalation: {result.escalation_level}")
        
        print()
        print(f"DISPATCHER SUMMARY: {result.dispatcher_summary}")
        
        if result.blocked_inferences:
            print()
            print(f"🚫 BLOCKED INFERENCES:")
            for blocked in result.blocked_inferences:
                print(f"   - {blocked}")
        
        if result.warnings:
            print()
            print(f"⚠️  WARNINGS:")
            for warning in result.warnings:
                print(f"   - {warning}")
        
        if result.suggested_checks:
            print()
            print(f"📋 SUGGESTED CHECKS:")
            for check in result.suggested_checks[:3]:
                print(f"   - {check}")
        
        print()
        print("AGENT TRACE:")
        for trace in result.agent_traces:
            status = "✓" if not trace.error else "✗"
            time_str = f"({trace.duration_ms:.0f}ms)" if trace.duration_ms > 0 else ""
            print(f"   {status} {trace.agent_name}: {trace.output_summary} {time_str}")
    
    # Summary
    print()
    print("=" * 70)
    print("DEMONSTRATION COMPLETE")
    print("=" * 70)
    print()
    print("Key Principles Demonstrated:")
    print("  ✓ Gemini suggests, YOUR CODE decides")
    print("  ✓ Rule Gatekeeper validates ALL outputs")
    print("  ✓ Function Calling for controlled decisions")
    print("  ✓ Maps Grounding for location resolution")
    print("  ✓ Invalid inferences are BLOCKED")
    print("  ✓ Full explainability at every step")
    
    # Export results
    output_file = "agent_demo_results.json"
    with open(output_file, 'w') as f:
        json.dump([orchestrator.to_dict(r) for r in results], f, indent=2, default=str)
    print()
    print(f"Results exported to: {output_file}")


if __name__ == "__main__":
    main()
