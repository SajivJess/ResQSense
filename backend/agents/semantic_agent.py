"""
Semantic Extraction Agent - Gemini Text-Only

Purpose:
- Understand meaning and semantics
- Suggest entity CANDIDATES (not finals)
- Handle slang, code-mixing, informal text

Allowed:
- Paraphrase and synonym mapping
- Entity candidate extraction
- Confidence scoring

Forbidden:
- Decide urgency
- Finalize NEED
- Override rules
"""

import os
import json
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
import google.generativeai as genai
from google.generativeai import types


@dataclass
class SemanticCandidate:
    """A candidate entity extracted by semantic analysis."""
    entity_type: str  # need, quantity, location
    value: str
    confidence: float
    source_text: str  # The text that triggered this
    alternatives: List[str] = field(default_factory=list)


@dataclass
class SemanticOutput:
    """Output from the Semantic Agent."""
    candidate_needs: List[SemanticCandidate]
    candidate_quantities: List[SemanticCandidate]
    candidate_locations: List[SemanticCandidate]
    urgency_cues: List[str]
    vulnerable_groups: List[str]
    overall_confidence: float
    raw_text: str
    normalized_text: str


class SemanticAgent:
    """
    Gemini text-only agent for semantic extraction.
    
    This agent SUGGESTS candidates - it does NOT make final decisions.
    All outputs are subject to Rule Gatekeeper validation.
    """
    
    SYSTEM_PROMPT = """You are a semantic extraction agent for emergency response messages.

YOUR ROLE:
- Extract CANDIDATE entities (needs, quantities, locations)
- Identify urgency CUES (not scores)
- Detect vulnerable groups
- Handle slang, code-mixing, and informal language

CRITICAL RULES:
1. You suggest CANDIDATES only - you do NOT finalize
2. You do NOT assign urgency scores - only list cues
3. Every candidate MUST have a confidence score (0.0-1.0)
4. List alternatives when uncertain
5. Be conservative - it's better to say "uncertain" than guess wrong

OUTPUT FORMAT (JSON only):
{
    "candidate_needs": [
        {"value": "water", "confidence": 0.9, "source": "need water", "alternatives": []}
    ],
    "candidate_quantities": [
        {"value": "5 people", "confidence": 0.8, "source": "5 people", "alternatives": ["~5"]}
    ],
    "candidate_locations": [
        {"value": "Tambaram Station", "confidence": 0.85, "source": "at Tambaram Station", "alternatives": []}
    ],
    "urgency_cues": ["urgent", "immediately", "stuck"],
    "vulnerable_groups": ["child", "elderly"],
    "normalized_text": "cleaned version of input"
}

NEED CATEGORIES (suggest from these):
- water, food, medical, rescue, shelter, transport, clothing, sanitation, communication, power

SLANG, TYPO & TANGLISH MAPPINGS:
- "fud", "fod", "sapadu", "sooru" -> food
- "wtr", "watr", "thanni", "tani" -> water
- "need doc", "medcl", "maruthuvar" -> medical
- "stuck", "maatikitom", "kaapaathunga", "help pannunga" -> rescue
- "no power", "current illa", "no light", "blackout" -> power
- "can't reach", "no signal", "network illa" -> communication
- "roof gone", "veedu pochu" -> shelter
- "immeditly", "urgnt", "asap", "seekiram" -> URGENCY CUE
- "ppl", "aalu", "peru" -> people (for quantity)
- "vandi", "vehicle" -> transport

TYPO HANDLING RULES:
1. Treat phonetically similar words as the same (e.g., "wtr" = "water")
2. Missing vowels are common in SMS-style text (e.g., "fud" = "food")
3. If multiple needs are mentioned, extract ALL of them as a LIST
4. Common Indian location typos: "chrompet" = "Chromepet", "eest" = "East"

CONTEXT DISAMBIGUATION (CRITICAL):
1. "in water" + "capsized/drowning/can't swim/sinking" = RESCUE need, NOT water need
2. "need water" / "want drinking water" / "thirsty" = WATER need (drinking)
3. "boat capsized" / "fell in river" / "swept away" = RESCUE need
4. "in water" is NOT a location - it's context for rescue
5. Numbers like "4 ppl", "5 people", "10 passengers" = QUANTITY (extract the number)
6. "water outside X feet" / "water level" / "water lvl" / "flood water" / "water entering" / "water coming" / "water inside" = FLOOD CONTEXT, NOT water need
7. "boat needed" in flood context = RESCUE/TRANSPORT need (evacuation)
8. "heart patient" / "chest pain" / "ptient" = MEDICAL need (vulnerable group)
9. "grandma" / "elderly" / "old person" / "senior" = VULNERABLE GROUP (elderly)
10. "current wire" / "live wire" / "electric wire" = POWER need (danger), NOT water need
11. "fell in water" (object/wire) = DANGER context, NOT water need
12. "metro pillar X" / "pillar number X" = LOCATION (be precise, include the number)
13. "vandi venum" / "need vehicle" = TRANSPORT need

QUANTITY EXTRACTION:
- "4 ppl" -> 4 people
- "X passengers" -> X passengers
- "family of Y" -> Y people
- Always extract numeric quantities when mentioned

9. "by walk" / "walking" is NOT a location
10. If "wire" / "current" is present, IGNORE "water" as a need (unless "drinking" is explicit)

DO NOT:
- Limit to one need. Capture ALL relevant needs (e.g., ["rescue", "medical"]).
- Assign urgency scores (0-100)
- Make final decisions
- Invent information not in the text
- Assume location if vague ("my area" is NOT a location)
- Confuse "in water" (drowning) or "fell in water" (danger) with "need water"
- List "in water", "by walk", "near pillar" (without number) as locations

"""

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-2.5-flash"):
        """
        Initialize the Semantic Agent.
        
        Args:
            api_key: Gemini API key (uses GEMINI_API_KEY env var if not provided)
            model_name: Model to use (default: gemini-2.0-flash)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required. Set GEMINI_API_KEY env var or pass api_key.")
        
        genai.configure(api_key=self.api_key)
        self.model_name = model_name
    
    def extract(self, text: str) -> SemanticOutput:
        """
        Extract semantic candidates from text.
        
        Args:
            text: Input emergency message
            
        Returns:
            SemanticOutput with candidates (NOT finals)
        """
        prompt = f"{self.SYSTEM_PROMPT}\n\nMessage to analyze:\n\"{text}\"\n\nOutput JSON only:"
        
        try:
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.1, "max_output_tokens": 1024}
            )
            
            raw_response = response.text.strip()
            
            # Parse JSON from response
            parsed = self._parse_json_response(raw_response)
            
            return self._build_output(text, parsed)
            
        except Exception as e:
            # Return empty output on error
            return SemanticOutput(
                candidate_needs=[],
                candidate_quantities=[],
                candidate_locations=[],
                urgency_cues=[],
                vulnerable_groups=[],
                overall_confidence=0.0,
                raw_text=text,
                normalized_text=text
            )
    
    def extract_batch(self, texts: List[str]) -> List[SemanticOutput]:
        """
        Extract from multiple texts.
        
        Args:
            texts: List of messages
            
        Returns:
            List of SemanticOutput
        """
        return [self.extract(text) for text in texts]
    
    def _parse_json_response(self, response: str) -> Dict:
        """Parse JSON from LLM response."""
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        return {
            "candidate_needs": [],
            "candidate_quantities": [],
            "candidate_locations": [],
            "urgency_cues": [],
            "vulnerable_groups": [],
            "normalized_text": ""
        }
    
    def _build_output(self, raw_text: str, parsed: Dict) -> SemanticOutput:
        """Build SemanticOutput from parsed response."""
        
        def make_candidate(item: Dict, entity_type: str) -> SemanticCandidate:
            if isinstance(item, dict):
                return SemanticCandidate(
                    entity_type=entity_type,
                    value=item.get('value', ''),
                    confidence=float(item.get('confidence', 0.5)),
                    source_text=item.get('source', ''),
                    alternatives=item.get('alternatives', [])
                )
            else:
                return SemanticCandidate(
                    entity_type=entity_type,
                    value=str(item),
                    confidence=0.5,
                    source_text="",
                    alternatives=[]
                )
        
        candidate_needs = [
            make_candidate(n, 'need') 
            for n in parsed.get('candidate_needs', [])
        ]
        
        candidate_quantities = [
            make_candidate(q, 'quantity')
            for q in parsed.get('candidate_quantities', [])
        ]
        
        candidate_locations = [
            make_candidate(l, 'location')
            for l in parsed.get('candidate_locations', [])
        ]
        
        # Calculate overall confidence
        all_confidences = [c.confidence for c in candidate_needs + candidate_quantities + candidate_locations]
        overall_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        return SemanticOutput(
            candidate_needs=candidate_needs,
            candidate_quantities=candidate_quantities,
            candidate_locations=candidate_locations,
            urgency_cues=parsed.get('urgency_cues', []),
            vulnerable_groups=parsed.get('vulnerable_groups', []),
            overall_confidence=overall_confidence,
            raw_text=raw_text,
            normalized_text=parsed.get('normalized_text', raw_text)
        )
    
    def to_dict(self, output: SemanticOutput) -> Dict:
        """Convert output to dict for JSON serialization."""
        return {
            'candidate_needs': [asdict(c) for c in output.candidate_needs],
            'candidate_quantities': [asdict(c) for c in output.candidate_quantities],
            'candidate_locations': [asdict(c) for c in output.candidate_locations],
            'urgency_cues': output.urgency_cues,
            'vulnerable_groups': output.vulnerable_groups,
            'overall_confidence': output.overall_confidence,
            'raw_text': output.raw_text,
            'normalized_text': output.normalized_text
        }


# Demo
if __name__ == "__main__":
    print("=" * 60)
    print("SEMANTIC AGENT DEMONSTRATION")
    print("=" * 60)
    
    # Note: Requires GEMINI_API_KEY environment variable
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Set GEMINI_API_KEY to run demo")
        exit(1)
    
    agent = SemanticAgent(api_key=api_key)
    
    tests = [
        "Family of 5 stuck at Tambaram Station. Need water urgently!",
        "Elderly couple trapped on roof. No food since 2 days.",
        "Need doc in my area. Child is sick.",
    ]
    
    for text in tests:
        print(f"\nInput: \"{text}\"")
        result = agent.extract(text)
        print(f"Candidate Needs: {[(c.value, c.confidence) for c in result.candidate_needs]}")
        print(f"Candidate Quantities: {[(c.value, c.confidence) for c in result.candidate_quantities]}")
        print(f"Candidate Locations: {[(c.value, c.confidence) for c in result.candidate_locations]}")
        print(f"Urgency Cues: {result.urgency_cues}")
        print(f"Vulnerable Groups: {result.vulnerable_groups}")
