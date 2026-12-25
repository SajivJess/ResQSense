"""
Explanation Agent - Gemini Narrative Generation

Purpose:
- Generate human-readable explanations
- Explain WHY decisions were made
- Provide dispatcher-friendly summaries

Allowed:
- Generate narrative explanations
- Summarize decision reasoning
- Highlight uncertainties

Forbidden:
- Modify scores
- Change NEED
- Trigger actions
"""

import os
import json
import re
from typing import Dict, List, Optional
from dataclasses import dataclass
import google.generativeai as genai
from google.generativeai import types


@dataclass
class ExplanationOutput:
    """Output from the Explanation Agent."""
    urgency_explanation: str
    need_explanation: str
    location_explanation: str
    quantity_explanation: str
    escalation_explanation: str
    uncertainty_notes: List[str]
    dispatcher_summary: str
    full_narrative: str


class ExplanationAgent:
    """
    Gemini agent for generating narrative explanations.
    
    This agent is PURELY narrative - it cannot modify decisions.
    It explains WHY the system made certain decisions.
    """
    
    SYSTEM_PROMPT = """You are an explanation agent for emergency response decisions.

YOUR ROLE:
- Explain WHY certain decisions were made
- Provide clear, dispatcher-friendly summaries
- Highlight any uncertainties

RULES:
1. You CANNOT modify any scores or decisions
2. You only EXPLAIN existing decisions
3. Be concise but comprehensive
4. Highlight uncertainties clearly

OUTPUT FORMAT (JSON):
{
    "urgency_explanation": "Why urgency is [score]",
    "need_explanation": "Why need is [category]",
    "location_explanation": "Location details",
    "quantity_explanation": "How quantity was determined",
    "escalation_explanation": "Why escalation is needed (if any)",
    "uncertainty_notes": ["list of uncertain aspects"],
    "dispatcher_summary": "One-line summary for dispatcher",
    "full_narrative": "Complete explanation paragraph"
}
"""

    def __init__(self, 
                 api_key: Optional[str] = None,
                 model_name: str = "gemini-2.0-flash"):
        """
        Initialize the Explanation Agent.
        
        Args:
            api_key: Gemini API key
            model_name: Model to use
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required")
        
        genai.configure(api_key=self.api_key)
        self.model_name = model_name
    
    def explain(self,
                decision_output: Dict,
                original_text: str,
                function_calls: Optional[List[Dict]] = None) -> ExplanationOutput:
        """
        Generate explanation for decisions.
        
        Args:
            decision_output: Output from DecisionAgent
            original_text: Original message text
            function_calls: List of function calls made
            
        Returns:
            ExplanationOutput with narratives
        """
        # Build context
        context = f"""
Original Message: "{original_text}"

Decisions Made:
- Need: {decision_output.get('final_need', 'unknown')}
- Quantity: {decision_output.get('final_quantity', 'unknown')}
- Location: {decision_output.get('final_location', 'unknown')}
- Urgency: {decision_output.get('final_urgency', 50)}/100
- Escalation: {decision_output.get('escalation_level', 'none')}
- Escalation Reason: {decision_output.get('escalation_reason', '')}
- Confidence: {decision_output.get('confidence', 0.5)}
"""
        
        if function_calls:
            context += "\nFunction Calls Made:\n"
            for fc in function_calls:
                name = fc.get('function_name', fc.get('name', 'unknown'))
                context += f"- {name}\n"
        
        prompt = f"{self.SYSTEM_PROMPT}\n\n{context}\n\nGenerate explanations (JSON only):"
        
        try:
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.3, "max_output_tokens": 1024}
            )
            
            return self._parse_response(response.text, decision_output)
            
        except Exception as e:
            return self._default_explanation(decision_output, str(e))
    
    def _parse_response(self, text: str, decision_output: Dict) -> ExplanationOutput:
        """Parse the response into ExplanationOutput."""
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                return ExplanationOutput(
                    urgency_explanation=data.get('urgency_explanation', ''),
                    need_explanation=data.get('need_explanation', ''),
                    location_explanation=data.get('location_explanation', ''),
                    quantity_explanation=data.get('quantity_explanation', ''),
                    escalation_explanation=data.get('escalation_explanation', ''),
                    uncertainty_notes=data.get('uncertainty_notes', []),
                    dispatcher_summary=data.get('dispatcher_summary', ''),
                    full_narrative=data.get('full_narrative', '')
                )
            except json.JSONDecodeError:
                pass
        
        return self._default_explanation(decision_output, "Parse error")
    
    def _default_explanation(self, decision_output: Dict, error: str = "") -> ExplanationOutput:
        """Generate default explanation."""
        urgency = decision_output.get('final_urgency', 50)
        need = decision_output.get('final_need', 'unknown')
        
        urgency_level = "critical" if urgency >= 80 else "high" if urgency >= 60 else "moderate" if urgency >= 40 else "low"
        
        return ExplanationOutput(
            urgency_explanation=f"Urgency is {urgency_level} ({urgency}/100)",
            need_explanation=f"Primary need identified as {need}",
            location_explanation=f"Location: {decision_output.get('final_location', 'unknown')}",
            quantity_explanation=f"Quantity: {decision_output.get('final_quantity', 'unknown')}",
            escalation_explanation=decision_output.get('escalation_reason', 'No escalation'),
            uncertainty_notes=[error] if error else [],
            dispatcher_summary=f"{need.upper()} request - {urgency_level} urgency",
            full_narrative=f"This is a {urgency_level} urgency {need} request."
        )


# Demo
if __name__ == "__main__":
    print("=" * 60)
    print("EXPLANATION AGENT DEMONSTRATION")
    print("=" * 60)
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Set GEMINI_API_KEY to run demo")
        exit(1)
    
    agent = ExplanationAgent(api_key=api_key)
    
    decision = {
        'final_need': 'rescue',
        'final_quantity': '~4 people (family)',
        'final_location': 'Tambaram Railway Station',
        'final_urgency': 85,
        'escalation_level': 'high',
        'escalation_reason': 'Vulnerable group (child) detected',
        'confidence': 0.8
    }
    
    text = "Family with child stuck at Tambaram Station. Need rescue urgently!"
    
    print(f"\nInput: \"{text}\"")
    result = agent.explain(decision, text)
    
    print(f"\nExplanations:")
    print(f"  Urgency: {result.urgency_explanation}")
    print(f"  Need: {result.need_explanation}")
    print(f"  Location: {result.location_explanation}")
    print(f"  Dispatcher Summary: {result.dispatcher_summary}")
    print(f"\nFull Narrative:\n{result.full_narrative}")
