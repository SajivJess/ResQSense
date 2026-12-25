"""
Decision Agent - Gemini with Function Calling

Purpose:
- Force Gemini to call YOUR predefined functions
- Gemini does NOT decide - it calls decide_urgency(), finalize_need(), etc.
- Your code executes the actual logic

Key Insight:
Gemini is forced to call functions. YOUR code:
- Computes urgency
- Sets escalation
- Finalizes NEED

This preserves full explainability.
"""

import os
import json
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
import google.generativeai as genai
from google.generativeai import types


@dataclass
class FunctionCallResult:
    """Result of a function call execution."""
    function_name: str
    arguments: Dict[str, Any]
    result: Any
    reasoning: str = ""


@dataclass
class DecisionOutput:
    """Output from the Decision Agent."""
    final_need: str
    secondary_needs: List[str]
    final_quantity: str
    final_location: str
    final_urgency: int
    urgency_breakdown: Dict[str, float]  # WAM scores
    escalation_level: str  # none, low, medium, high, critical
    escalation_reason: str
    function_calls: List[FunctionCallResult]
    confidence: float


class DecisionAgent:
    """
    Gemini agent using Function Calling for controlled decisions.
    
    KEY PRINCIPLE: Gemini does NOT decide directly.
    It MUST call predefined functions that YOUR code implements.
    
    Functions:
    - decide_urgency() -> Computes urgency score
    - finalize_need() -> Picks final need from candidates
    - set_escalation() -> Sets escalation level
    - validate_quantity() -> Validates/infers quantity
    """
    
    # Function declarations for Gemini (using dict format for SDK 0.8+)
    FUNCTION_DECLARATIONS = [
        {
            "name": "decide_urgency",
            "description": "Compute urgency score using Weighted Additive Model (WAM).",
            "parameters": {
                "type": "object",
                "properties": {
                    "severity_score": {
                        "type": "number",
                        "description": "Life Threat score (0-100)"
                    },
                    "trend_score": {
                        "type": "number",
                        "description": "Worsening condition score (0-100)"
                    },
                    "vulnerability_score": {
                        "type": "number",
                        "description": "Vulnerable group score (0-100)"
                    },
                    "context_score": {
                        "type": "number",
                        "description": "Active emergency context score (0-100)"
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "Explanation of score calculation"
                    }
                },
                "required": ["severity_score", "trend_score", "vulnerability_score", "context_score", "reasoning"]
            }
        },
        {
            "name": "finalize_needs",
            "description": "Select ALL relevant need categories. Call this to determine what is needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "needs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of all relevant needs (e.g. ['rescue', 'medical'])"
                    },
                    "confidence": {
                        "type": "number",
                        "description": "Confidence in this selection (0.0-1.0)"
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "Why these needs were selected"
                    }
                },
                "required": ["needs", "confidence", "reasoning"]
            }
        },
        {
            "name": "set_escalation",
            "description": "Set the escalation level for this request. Call this when special handling is needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "level": {
                        "type": "string",
                        "enum": ["none", "low", "medium", "high", "critical"],
                        "description": "Escalation level"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Why escalation is needed"
                    },
                    "requires_verification": {
                        "type": "boolean",
                        "description": "True if human verification needed"
                    }
                },
                "required": ["level", "reason"]
            }
        },
        {
            "name": "resolve_quantity",
            "description": "Resolve the quantity from text. Call this to interpret number of people/items.",
            "parameters": {
                "type": "object",
                "properties": {
                    "raw_quantity": {
                        "type": "string",
                        "description": "The raw quantity text from message"
                    },
                    "interpreted_value": {
                        "type": "string",
                        "description": "Interpreted quantity (e.g., 'family' -> '~4 people')"
                    },
                    "is_estimate": {
                        "type": "boolean",
                        "description": "True if this is an estimate, not explicit"
                    },
                    "confidence": {
                        "type": "number",
                        "description": "Confidence in interpretation (0.0-1.0)"
                    }
                },
                "required": ["raw_quantity", "interpreted_value", "is_estimate", "confidence"]
            }
        },
        {
            "name": "resolve_location",
            "description": "Process location information. Call this to validate/interpret location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "raw_location": {
                        "type": "string",
                        "description": "The raw location text"
                    },
                    "is_specific": {
                        "type": "boolean",
                        "description": "True if location is specific enough"
                    },
                    "location_type": {
                        "type": "string",
                        "enum": ["address", "landmark", "area", "poi", "vague", "unknown"],
                        "description": "Type of location reference"
                    },
                    "needs_map_grounding": {
                        "type": "boolean",
                        "description": "True if location should be sent to Location Agent for POI resolution"
                    }
                },
                "required": ["raw_location", "is_specific", "location_type"]
            }
        }
    ]
    
    SYSTEM_PROMPT = """You are a decision support agent for emergency response.

YOUR ROLE:
- Analyze the semantic extraction results
- Call the appropriate functions to make decisions
- You MUST use function calls - do NOT decide directly

AVAILABLE FUNCTIONS:
1. decide_urgency() - Compute urgency score
2. finalize_need() - Select final need category  
3. set_escalation() - Set escalation level
4. resolve_quantity() - Interpret quantity
5. resolve_location() - Validate location

RULES:
1. You MUST call at least: decide_urgency, finalize_needs
2. Call set_escalation if: uncertain, vulnerable groups, or life threat
3. Call resolve_quantity if quantity is not a clear number
4. Call resolve_location if location is vague or landmark-based
5. IF Candidate Needs are provided, you SHOULD select ALL relevant ones (e.g. ["rescue", "medical"]).
6. Do NOT return 'unknown' if the text contains obvious distress signals (e.g. 'stuck' -> rescue).
7. CALCULATE URGENCY using the Weighted Additive Model (WAM):
   Urgency = (Severity * 0.4) + (Trend * 0.3) + (Vulnerability * 0.2) + (Context * 0.1)
   - Severity: Life Threat=100, Critical=80, High=60, Moderate=40, Low=20
   - Trend: Worsening=100, Stable=50, Improving=0
   - Vulnerability: High (elderly/kids)=100, Medium=50, Low=0
   - Context: Active Emergency=100, Warning=50, None=0
"""

    def __init__(self, 
                 api_key: Optional[str] = None, 
                 model_name: str = "gemini-2.5-flash",
                 function_handlers: Optional[Dict[str, Callable]] = None):
        """
        Initialize the Decision Agent.
        
        Args:
            api_key: Gemini API key
            model_name: Model to use
            function_handlers: Custom function handlers (uses defaults if not provided)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required")
        
        genai.configure(api_key=self.api_key)
        self.model_name = model_name
        
        # Default function handlers (YOUR CODE)
        self.function_handlers = function_handlers or {
            "decide_urgency": self._handle_decide_urgency,
            "finalize_needs": self._handle_finalize_needs,
            "set_escalation": self._handle_set_escalation,
            "resolve_quantity": self._handle_resolve_quantity,
            "resolve_location": self._handle_resolve_location,
        }
    
    def decide(self, 
               semantic_output: Dict,
               original_text: str) -> DecisionOutput:
        """
        Make decisions via function calling.
        
        Args:
            semantic_output: Output from SemanticAgent
            original_text: Original message text
            
        Returns:
            DecisionOutput with final decisions
        """
        # Build prompt with semantic context
        context = f"""
Semantic Extraction Results:
- Candidate Needs: {semantic_output.get('candidate_needs', [])}
- Candidate Quantities: {semantic_output.get('candidate_quantities', [])}
- Candidate Locations: {semantic_output.get('candidate_locations', [])}
- Urgency Cues: {semantic_output.get('urgency_cues', [])}
- Vulnerable Groups: {semantic_output.get('vulnerable_groups', [])}

Original Message: "{original_text}"

Call the appropriate functions to make decisions.
"""
        
        prompt = f"{self.SYSTEM_PROMPT}\n\n{context}"
        
        try:
            # Configure with function declarations
            model = genai.GenerativeModel(self.model_name, tools=[{"function_declarations": self.FUNCTION_DECLARATIONS}])
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.1}
            )
            
            # Process function calls
            function_results = self._process_function_calls(response, original_text)
            
            # Build output from function results
            return self._build_output(function_results, semantic_output)
            
        except Exception as e:
            # Return default output on error
            return DecisionOutput(
                final_need="unknown",
                final_quantity="unknown",
                final_location="unknown",
                final_urgency=50,
                escalation_level="high",
                escalation_reason=f"Error in decision agent: {str(e)}",
                function_calls=[],
                confidence=0.0
            )
    
    def _process_function_calls(self, 
                                 response, 
                                 original_text: str) -> List[FunctionCallResult]:
        """Process function calls from Gemini response."""
        results = []
        
        # Check if response has function calls
        if not response.candidates:
            return results
        
        for part in response.candidates[0].content.parts:
            if hasattr(part, 'function_call') and part.function_call:
                fc = part.function_call
                func_name = fc.name
                args = dict(fc.args) if fc.args else {}
                
                # Execute the function (YOUR CODE)
                if func_name in self.function_handlers:
                    handler = self.function_handlers[func_name]
                    result = handler(args, original_text)
                    
                    results.append(FunctionCallResult(
                        function_name=func_name,
                        arguments=args,
                        result=result,
                        reasoning=args.get('reasoning', '')
                    ))
        
        return results
    
    def _build_output(self, 
                      function_results: List[FunctionCallResult],
                      semantic_output: Dict) -> DecisionOutput:
        """Build DecisionOutput from function call results."""
        
        output = DecisionOutput(
            final_need="unknown",
            secondary_needs=[],
            final_quantity="unknown",
            final_location="unknown",
            final_urgency=50,
            urgency_breakdown={},
            escalation_level="none",
            escalation_reason="",
            function_calls=function_results,
            confidence=0.5
        )
        
        for fr in function_results:
            if fr.function_name == "decide_urgency":
                output.final_urgency = fr.result.get('urgency', 50)
                output.urgency_breakdown = fr.result.get('breakdown', {})
            elif fr.function_name == "finalize_needs":
                needs = fr.result.get('needs', [])
                if needs:
                    output.final_need = needs[0]
                    output.secondary_needs = needs[1:]
                output.confidence = fr.result.get('confidence', 0.5)
            elif fr.function_name == "set_escalation":
                output.escalation_level = fr.result.get('level', 'none')
                output.escalation_reason = fr.result.get('reason', '')
            elif fr.function_name == "resolve_quantity":
                output.final_quantity = fr.result.get('quantity', 'unknown')
            elif fr.function_name == "resolve_location":
                output.final_location = fr.result.get('location', 'unknown')
        
        # Fill in from semantic output if not set
        if output.final_location == "unknown" and semantic_output.get('candidate_locations'):
            locs = semantic_output['candidate_locations']
            if locs:
                loc = locs[0] if isinstance(locs[0], str) else locs[0].get('value', 'unknown')
                output.final_location = loc
        
        return output
    
    # ==========================================
    # YOUR FUNCTION HANDLERS (The actual logic)
    # ==========================================
    
    def _handle_decide_urgency(self, args: Dict, original_text: str) -> Dict:
        """
        YOUR CODE: Compute urgency score using Weighted Additive Model (WAM).
        Urgency = (S*0.4) + (T*0.3) + (V*0.2) + (C*0.1)
        """
        s = args.get('severity_score', 0)
        t = args.get('trend_score', 0)
        v = args.get('vulnerability_score', 0)
        c = args.get('context_score', 0)
        
        # WAM Formula
        urgency = (s * 0.4) + (t * 0.3) + (v * 0.2) + (c * 0.1)
        
        return {
            'urgency': int(urgency),
            'breakdown': {
                'severity': s,
                'trend': t,
                'vulnerability': v,
                'context': c
            },
            'reasoning': args.get('reasoning', '')
        }
    
    def _handle_finalize_needs(self, args: Dict, original_text: str) -> Dict:
        """YOUR CODE: Select final needs."""
        return {
            'needs': args.get('needs', []),
            'confidence': args.get('confidence', 0.5),
            'reasoning': args.get('reasoning', '')
        }
    
    def _handle_set_escalation(self, args: Dict, original_text: str) -> Dict:
        """YOUR CODE: Set escalation level."""
        return {
            'level': args.get('level', 'none'),
            'reason': args.get('reason', ''),
            'requires_verification': args.get('requires_verification', False)
        }
    
    def _handle_resolve_quantity(self, args: Dict, original_text: str) -> Dict:
        """YOUR CODE: Resolve quantity."""
        raw = args.get('raw_quantity', '')
        interpreted = args.get('interpreted_value', raw)
        is_estimate = args.get('is_estimate', True)
        
        # Add uncertainty marker if estimate
        if is_estimate and not interpreted.startswith('~'):
            interpreted = f"~{interpreted}"
        
        return {
            'quantity': interpreted,
            'is_estimate': is_estimate,
            'confidence': args.get('confidence', 0.5)
        }
    
    def _handle_resolve_location(self, args: Dict, original_text: str) -> Dict:
        """YOUR CODE: Resolve location."""
        raw = args.get('raw_location', '')
        is_specific = args.get('is_specific', False)
        loc_type = args.get('location_type', 'unknown')
        
        location = raw
        if not is_specific:
            location = f"{raw} (NEEDS_VERIFICATION)"
        
        return {
            'location': location,
            'type': loc_type,
            'needs_map_grounding': args.get('needs_map_grounding', False)
        }


# Demo
if __name__ == "__main__":
    print("=" * 60)
    print("DECISION AGENT DEMONSTRATION (Function Calling)")
    print("=" * 60)
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Set GEMINI_API_KEY to run demo")
        exit(1)
    
    agent = DecisionAgent(api_key=api_key)
    
    # Simulated semantic output
    semantic_output = {
        'candidate_needs': [{'value': 'rescue', 'confidence': 0.9}],
        'candidate_quantities': [{'value': 'family', 'confidence': 0.7}],
        'candidate_locations': [{'value': 'Tambaram Station', 'confidence': 0.85}],
        'urgency_cues': ['stuck', 'urgently'],
        'vulnerable_groups': ['child']
    }
    
    text = "Family with child stuck at Tambaram Station. Need rescue urgently!"
    
    print(f"\nInput: \"{text}\"")
    result = agent.decide(semantic_output, text)
    
    print(f"\nDecisions:")
    print(f"  Final Need: {result.final_need}")
    print(f"  Final Quantity: {result.final_quantity}")
    print(f"  Final Location: {result.final_location}")
    print(f"  Final Urgency: {result.final_urgency}")
    print(f"  Escalation: {result.escalation_level} - {result.escalation_reason}")
    print(f"\nFunction Calls Made: {len(result.function_calls)}")
    for fc in result.function_calls:
        print(f"  - {fc.function_name}({json.dumps(fc.arguments, indent=2)})")
