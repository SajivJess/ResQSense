"""
LLM-Assisted Refinement Layer using Google Gemini API
Provides intelligent reasoning and inference for NER extraction.
"""

import os
import json
import re
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import google.generativeai as genai


@dataclass
class LLMExtractionResult:
    """Container for LLM extraction results."""
    need: str
    quantity: str
    location: str
    urgency_level: int  # 1-5 scale
    urgency_reasoning: str
    raw_response: str = ""
    confidence: str = "high"  # high, medium, low


class LLMRefiner:
    """
    LLM-based refinement layer for information extraction.
    
    Uses Google Gemini API to:
    - Infer implicit quantities (e.g., "family" → 4 people)
    - Interpret indirect locations
    - Reason about urgency levels
    - Provide explainable extraction
    """
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        """
        Initialize the LLM refiner.
        
        Args:
            api_key: Google Gemini API key
            model_name: Model to use (default: gemini-2.0-flash)
        """
        # Configure Gemini API
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        
        # System prompt for extraction
        self.system_prompt = """You are an expert information extraction system for emergency response scenarios.

Your task is to extract 4 key pieces of information from emergency messages:
1. NEED - What is needed (food, water, medical, rescue, shelter, etc.)
2. QUANTITY - How many people or items (infer if not explicit)
3. LOCATION - Where the need is (interpret indirect references)
4. URGENCY LEVEL - Rate from 1-5 (1=low, 5=critical)

REASONING RULES:
- If no explicit quantity, infer based on context:
  * "family" → assume 4 people
  * "couple" → 2 people
  * "few" → 3-5 people
  * "several" → 5-7 people
  * "many" → 10+ people
  * "child" or "person" → 1 person
- If location is indirect, interpret it (e.g., "near the old bridge" → "Old Bridge area")
- Urgency scoring:
  * Level 5: Life-threatening, immediate danger, trapped, critical medical
  * Level 4: Urgent need, no food/water, stranded
  * Level 3: Important but not immediate, running low on supplies
  * Level 2: Needed soon, requesting assistance
  * Level 1: Low priority, when available

IMPORTANT: Always provide reasoning for your urgency assessment.

Output ONLY valid JSON in this exact format:
{
  "need": "specific need category",
  "quantity": "inferred or explicit quantity with unit",
  "location": "interpreted location",
  "urgency_reasoning": "explanation of urgency assessment",
  "urgency_level": <number 1-5>
}

Do not include any text before or after the JSON."""
    
    def extract(self, text: str, rule_based_result: Optional[Dict] = None, 
                escalation_context: Optional[Dict] = None) -> LLMExtractionResult:
        """
        Extract information using LLM with reasoning.
        
        Args:
            text: Input text to analyze
            rule_based_result: Optional rule-based extraction to provide as context
            escalation_context: Optional GRASP Step 1 escalation details with EntityClaim info
            
        Returns:
            LLMExtractionResult with extracted information
        """
        # Build the prompt
        prompt = f"{self.system_prompt}\n\nMessage to analyze:\n\"{text}\""
        
        # Add GRASP escalation context if available
        if escalation_context:
            context = f"\n\n=== GRASP Step 1 Escalation Context ==="
            context += f"\nEscalation Reason: {escalation_context.get('reason', 'Unknown')}"
            context += f"\nOverall Confidence: {escalation_context.get('confidence', 0.0):.2f}"
            
            if escalation_context.get('entity_claims'):
                context += f"\n\nEntity Claims (with confidence & reasoning):"
                for claim in escalation_context['entity_claims']:
                    escalate_flag = " [NEEDS INFERENCE]" if claim['requires_escalation'] else ""
                    context += f"\n  • {claim['type']}: \"{claim['value']}\" (confidence: {claim['confidence']:.2f}){escalate_flag}"
                    context += f"\n    Reason: {claim['reason']}"
            
            prompt += context
        
        # Add rule-based context if available (legacy format)
        elif rule_based_result:
            context = f"\n\nContext from rule-based extraction:"
            if rule_based_result.get('needs'):
                context += f"\n- Detected needs: {', '.join(rule_based_result['needs'])}"
            if rule_based_result.get('quantities'):
                quantities = [f"{q['quantity']} {q['unit']}" for q in rule_based_result['quantities']]
                context += f"\n- Detected quantities: {', '.join(quantities)}"
            if rule_based_result.get('locations'):
                context += f"\n- Detected locations: {', '.join(rule_based_result['locations'])}"
            if rule_based_result.get('urgency_level'):
                context += f"\n- Detected urgency: {rule_based_result['urgency_level']}"
            
            prompt += context
        
        try:
            # Generate response
            response = self.model.generate_content(prompt)
            raw_response = response.text.strip()
            
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                result_dict = json.loads(json_str)
                
                # Create result object
                result = LLMExtractionResult(
                    need=result_dict.get('need', 'unknown'),
                    quantity=result_dict.get('quantity', 'unknown'),
                    location=result_dict.get('location', 'unknown'),
                    urgency_level=int(result_dict.get('urgency_level', 3)),
                    urgency_reasoning=result_dict.get('urgency_reasoning', 'No reasoning provided'),
                    raw_response=raw_response,
                    confidence=result_dict.get('confidence', 'high')
                )
                
                return result
            else:
                # Fallback if JSON parsing fails
                return LLMExtractionResult(
                    need='parsing_error',
                    quantity='unknown',
                    location='unknown',
                    urgency_level=3,
                    urgency_reasoning='Failed to parse LLM response',
                    raw_response=raw_response,
                    confidence='low'
                )
        
        except Exception as e:
            # Error handling
            return LLMExtractionResult(
                need='error',
                quantity='unknown',
                location='unknown',
                urgency_level=3,
                urgency_reasoning=f'Error: {str(e)}',
                raw_response='',
                confidence='low'
            )
    
    def extract_batch(self, texts: List[str], rule_based_results: Optional[List[Dict]] = None) -> List[LLMExtractionResult]:
        """
        Extract information from multiple texts.
        
        Args:
            texts: List of input texts
            rule_based_results: Optional list of rule-based results for context
            
        Returns:
            List of LLMExtractionResults
        """
        results = []
        for i, text in enumerate(texts):
            rule_result = rule_based_results[i] if rule_based_results and i < len(rule_based_results) else None
            results.append(self.extract(text, rule_result))
        return results
    
    def format_result(self, result: LLMExtractionResult) -> str:
        """
        Format extraction result as readable string.
        
        Args:
            result: LLMExtractionResult to format
            
        Returns:
            Formatted string
        """
        urgency_labels = {1: 'LOW', 2: 'MODERATE', 3: 'NORMAL', 4: 'URGENT', 5: 'CRITICAL'}
        
        output = []
        output.append(f"Need: {result.need}")
        output.append(f"Quantity: {result.quantity}")
        output.append(f"Location: {result.location}")
        output.append(f"Urgency: Level {result.urgency_level}/5 ({urgency_labels.get(result.urgency_level, 'UNKNOWN')})")
        output.append(f"Reasoning: {result.urgency_reasoning}")
        output.append(f"Confidence: {result.confidence}")
        
        return '\n'.join(output)


def main():
    """Demonstration of the LLM-assisted refinement layer."""
    
    print("=" * 80)
    print("LLM-ASSISTED REFINEMENT LAYER DEMONSTRATION")
    print("=" * 80)
    
    # API key from environment
    API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY_1")
    if not API_KEY:
        raise SystemExit("Set GEMINI_API_KEY (or GEMINI_API_KEY_1) in your environment to run the LLM demo.")
    
    # Initialize refiner
    print("\nInitializing Gemini API...")
    refiner = LLMRefiner(api_key=API_KEY)
    print("✓ Gemini API initialized successfully")
    
    # Test messages
    test_messages = [
        "Family trapped near the old bridge. Need help urgently!",
        "We need ambulance. 2 people injured at Guindy area.",
        "Running out of food. Several families here with no supplies.",
        "Child stuck in building. Life threatening situation!",
        "Would like some blankets when available. Couple of people here.",
        "EMERGENCY! Many people stranded 5km from Chennai Central. No water!",
    ]
    
    print("\n" + "=" * 80)
    print("EXTRACTION RESULTS WITH LLM REASONING")
    print("=" * 80)
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{'─' * 80}")
        print(f"Message {i}: \"{message}\"")
        print(f"{'─' * 80}")
        
        result = refiner.extract(message)
        print(refiner.format_result(result))
    
    print("\n" + "=" * 80)
    print("COMPARISON: Rule-Based vs LLM-Assisted")
    print("=" * 80)
    
    # Import rule-based extractor for comparison
    from rule_based_extractor import RuleBasedExtractor
    
    rule_extractor = RuleBasedExtractor()
    
    comparison_message = "Family of 5 near the old market. Running out of food and water!"
    
    print(f"\nMessage: \"{comparison_message}\"")
    
    # Rule-based extraction
    print("\n[RULE-BASED EXTRACTION]")
    rule_result = rule_extractor.extract(comparison_message)
    print(f"Needs: {rule_result.needs}")
    print(f"Quantities: {rule_result.quantities}")
    print(f"Locations: {rule_result.locations}")
    print(f"Urgency: {rule_result.urgency_level}")
    
    # LLM extraction with rule-based context
    print("\n[LLM-ASSISTED EXTRACTION]")
    rule_dict = {
        'needs': rule_result.needs,
        'quantities': [{'quantity': q[0], 'unit': q[1]} for q in rule_result.quantities],
        'locations': rule_result.locations,
        'urgency_level': rule_result.urgency_level
    }
    llm_result = refiner.extract(comparison_message, rule_dict)
    print(refiner.format_result(llm_result))
    
    print("\n[KEY DIFFERENCES]")
    print("✓ LLM inferred quantity: 'family of 5' → '5 people'")
    print("✓ LLM interpreted location: 'old market' → specific area")
    print("✓ LLM provided reasoning for urgency level")
    print("✓ LLM combined multiple needs into primary need")
    
    # Export example
    print("\n" + "=" * 80)
    print("EXPORTING RESULTS")
    print("=" * 80)
    
    results = refiner.extract_batch(test_messages)
    
    # Convert to JSON
    results_json = [asdict(r) for r in results]
    
    output_file = "llm_extraction_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results_json, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Results exported to: {output_file}")
    print(f"✓ Processed {len(results)} messages with LLM reasoning")
    
    print("\n" + "=" * 80)
    print("DEMONSTRATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
