"""
Fallback Logic Handler for Uncertain Cases
Provides intelligent defaults and reasoning for ambiguous extractions.
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field


@dataclass
class FallbackResult:
    """Container for fallback resolution results."""
    original_value: str
    resolved_value: str
    confidence: float  # 0.0 to 1.0
    reasoning: str
    fallback_applied: bool


class FallbackHandler:
    """
    Handles uncertain cases with intelligent fallback logic.
    
    Features:
    - Need inference from context
    - Quantity defaults and estimation
    - Location fuzzy matching
    - Urgency intensity scoring
    """
    
    def __init__(self):
        """Initialize the fallback handler with defaults and patterns."""
        
        # Default need mappings for uncertain cases
        self.need_inference_patterns = {
            'stuck': 'rescue',
            'trapped': 'rescue',
            'stranded': 'rescue',
            'lost': 'rescue',
            'injured': 'medical',
            'sick': 'medical',
            'hurt': 'medical',
            'bleeding': 'medical',
            'hungry': 'food',
            'starving': 'food',
            'thirsty': 'water',
            'cold': 'shelter',
            'homeless': 'shelter',
            'nowhere to go': 'shelter',
        }
        
        # Default quantity estimates
        self.quantity_defaults = {
            'family': (4, 'people', 'Average family size'),
            'couple': (2, 'people', 'Two people'),
            'person': (1, 'people', 'Single individual'),
            'child': (1, 'people', 'One child'),
            'adult': (1, 'people', 'One adult'),
            'group': (5, 'people', 'Small group estimate'),
            'few': (3, 'people', 'Few typically means 3-5'),
            'several': (6, 'people', 'Several typically means 5-7'),
            'many': (10, 'people', 'Many implies 10+'),
            'crowd': (20, 'people', 'Crowd estimate'),
        }
        
        # Common location landmarks for fuzzy matching
        self.location_landmarks = {
            'river': ['river', 'riverside', 'riverbank'],
            'bridge': ['bridge', 'overpass', 'flyover'],
            'school': ['school', 'college', 'university', 'campus'],
            'hospital': ['hospital', 'clinic', 'medical center', 'health center'],
            'market': ['market', 'bazaar', 'shopping area', 'mall'],
            'station': ['station', 'railway', 'metro', 'bus stand'],
            'temple': ['temple', 'church', 'mosque', 'shrine'],
            'park': ['park', 'garden', 'playground'],
            'beach': ['beach', 'shore', 'coast', 'seaside'],
        }
        
        # Urgency keyword intensity scores (0-10 scale)
        self.urgency_intensity = {
            # Critical (9-10)
            'dying': 10,
            'life threatening': 10,
            'critical': 10,
            'emergency': 9,
            'sos': 10,
            'mayday': 10,
            
            # High (7-8)
            'urgent': 8,
            'immediate': 8,
            'asap': 8,
            'now': 7,
            'trapped': 8,
            'stuck': 7,
            'stranded': 7,
            
            # Medium (4-6)
            'serious': 6,
            'severe': 6,
            'need': 5,
            'require': 5,
            'help': 5,
            'please': 4,
            
            # Low (1-3)
            'want': 3,
            'would like': 2,
            'prefer': 2,
            'if possible': 1,
            'when available': 1,
        }
    
    def infer_need(self, text: str, detected_needs: List[str]) -> FallbackResult:
        """
        Infer need from context when uncertain.
        
        Args:
            text: Input text
            detected_needs: Already detected needs
            
        Returns:
            FallbackResult with inferred need
        """
        if detected_needs:
            # Already have detected needs, high confidence
            return FallbackResult(
                original_value=', '.join(detected_needs),
                resolved_value=detected_needs[0],  # Primary need
                confidence=0.9,
                reasoning=f"Explicitly mentioned: {', '.join(detected_needs)}",
                fallback_applied=False
            )
        
        # Try to infer from patterns
        text_lower = text.lower()
        for pattern, need in self.need_inference_patterns.items():
            if pattern in text_lower:
                return FallbackResult(
                    original_value='unknown',
                    resolved_value=need,
                    confidence=0.6,
                    reasoning=f"Inferred '{need}' from keyword '{pattern}'",
                    fallback_applied=True
                )
        
        # Default fallback
        return FallbackResult(
            original_value='unknown',
            resolved_value='assistance',
            confidence=0.3,
            reasoning="No specific need detected, defaulting to general assistance",
            fallback_applied=True
        )
    
    def estimate_quantity(self, text: str, detected_quantities: List[Tuple]) -> FallbackResult:
        """
        Estimate quantity with defaults when uncertain.
        
        Args:
            text: Input text
            detected_quantities: Already detected quantities (quantity, unit, context)
            
        Returns:
            FallbackResult with estimated quantity
        """
        if detected_quantities:
            # Use first detected quantity
            qty, unit, _ = detected_quantities[0]
            return FallbackResult(
                original_value=f"{qty} {unit}",
                resolved_value=f"{qty} {unit}",
                confidence=0.9,
                reasoning=f"Explicitly stated: {qty} {unit}",
                fallback_applied=False
            )
        
        # Try to find quantity keywords
        text_lower = text.lower()
        for keyword, (default_qty, unit, reason) in self.quantity_defaults.items():
            if keyword in text_lower:
                return FallbackResult(
                    original_value=keyword,
                    resolved_value=f"~{default_qty} {unit}",
                    confidence=0.5,
                    reasoning=f"{reason} (estimated from '{keyword}')",
                    fallback_applied=True
                )
        
        # Default fallback
        return FallbackResult(
            original_value='unknown',
            resolved_value='~1 person',
            confidence=0.3,
            reasoning="No quantity specified, assuming single person",
            fallback_applied=True
        )
    
    def resolve_location(self, text: str, detected_locations: List[str]) -> FallbackResult:
        """
        Resolve location with fuzzy matching when uncertain.
        
        Args:
            text: Input text
            detected_locations: Already detected locations
            
        Returns:
            FallbackResult with resolved location
        """
        if detected_locations:
            # Use first detected location
            return FallbackResult(
                original_value=detected_locations[0],
                resolved_value=detected_locations[0],
                confidence=0.8,
                reasoning=f"Location mentioned: {detected_locations[0]}",
                fallback_applied=False
            )
        
        # Try fuzzy matching with landmarks
        text_lower = text.lower()
        for landmark_type, variations in self.location_landmarks.items():
            for variation in variations:
                if variation in text_lower:
                    # Extract context around the landmark
                    pattern = re.compile(r'(\w+\s+)?' + variation + r'(\s+\w+)?', re.IGNORECASE)
                    match = pattern.search(text)
                    if match:
                        location = match.group(0).strip()
                        return FallbackResult(
                            original_value=variation,
                            resolved_value=f"{location} (near {landmark_type})",
                            confidence=0.5,
                            reasoning=f"Fuzzy matched to {landmark_type} landmark",
                            fallback_applied=True
                        )
        
        # Default fallback
        return FallbackResult(
            original_value='unknown',
            resolved_value='Location not specified',
            confidence=0.1,
            reasoning="No location information found in text",
            fallback_applied=True
        )
    
    def score_urgency(self, text: str, urgency_keywords: List[str]) -> FallbackResult:
        """
        Score urgency using keyword intensity.
        
        Args:
            text: Input text
            urgency_keywords: Detected urgency keywords
            
        Returns:
            FallbackResult with urgency score (1-5 scale)
        """
        if not urgency_keywords:
            return FallbackResult(
                original_value='none',
                resolved_value='3',
                confidence=0.5,
                reasoning="No urgency keywords found, assuming normal priority",
                fallback_applied=True
            )
        
        # Calculate intensity score
        text_lower = text.lower()
        max_intensity = 0
        max_keyword = ''
        
        for keyword in urgency_keywords:
            intensity = self.urgency_intensity.get(keyword, 5)
            if intensity > max_intensity:
                max_intensity = intensity
                max_keyword = keyword
        
        # Convert 0-10 scale to 1-5 scale
        urgency_level = min(5, max(1, (max_intensity + 1) // 2))
        
        intensity_labels = {
            1: 'Low priority',
            2: 'Moderate priority',
            3: 'Normal priority',
            4: 'High priority - urgent',
            5: 'Critical - immediate action required'
        }
        
        return FallbackResult(
            original_value=', '.join(urgency_keywords),
            resolved_value=str(urgency_level),
            confidence=0.8,
            reasoning=f"{intensity_labels[urgency_level]} (keyword '{max_keyword}' intensity: {max_intensity}/10)",
            fallback_applied=False
        )


@dataclass
class FinalNEROutput:
    """Final NER output format with full transparency."""
    need: str
    need_confidence: float
    need_reasoning: str
    
    quantity: str
    quantity_confidence: float
    quantity_reasoning: str
    
    location: str
    location_confidence: float
    location_reasoning: str
    
    urgency_score: int  # 1-5
    urgency_confidence: float
    urgency_reasoning: str
    
    overall_confidence: float
    raw_text: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'need': self.need,
            'need_confidence': self.need_confidence,
            'need_reasoning': self.need_reasoning,
            'quantity': self.quantity,
            'quantity_confidence': self.quantity_confidence,
            'quantity_reasoning': self.quantity_reasoning,
            'location': self.location,
            'location_confidence': self.location_confidence,
            'location_reasoning': self.location_reasoning,
            'urgency': {
                'score': self.urgency_score,
                'confidence': self.urgency_confidence,
                'explanation': self.urgency_reasoning
            },
            'overall_confidence': self.overall_confidence,
            'raw_text': self.raw_text
        }
    
    def format_output(self) -> str:
        """Format as human-readable string."""
        lines = []
        lines.append("=" * 70)
        lines.append("FINAL NER EXTRACTION OUTPUT")
        lines.append("=" * 70)
        lines.append(f"\nNeed: {self.need}")
        lines.append(f"  Confidence: {self.need_confidence * 100:.1f}%")
        lines.append(f"  Reasoning: {self.need_reasoning}")
        
        lines.append(f"\nQuantity: {self.quantity}")
        lines.append(f"  Confidence: {self.quantity_confidence * 100:.1f}%")
        lines.append(f"  Reasoning: {self.quantity_reasoning}")
        
        lines.append(f"\nLocation: {self.location}")
        lines.append(f"  Confidence: {self.location_confidence * 100:.1f}%")
        lines.append(f"  Reasoning: {self.location_reasoning}")
        
        urgency_labels = {1: 'LOW', 2: 'MODERATE', 3: 'NORMAL', 4: 'URGENT', 5: 'CRITICAL'}
        lines.append(f"\nUrgency: Level {self.urgency_score}/5 ({urgency_labels.get(self.urgency_score, 'UNKNOWN')})")
        lines.append(f"  Confidence: {self.urgency_confidence * 100:.1f}%")
        lines.append(f"  Reasoning: {self.urgency_reasoning}")
        
        lines.append(f"\nOverall Confidence: {self.overall_confidence * 100:.1f}%")
        lines.append(f"\nOriginal Text: \"{self.raw_text}\"")
        lines.append("=" * 70)
        
        return '\n'.join(lines)


def main():
    """Demonstration of fallback logic."""
    
    print("=" * 80)
    print("FALLBACK LOGIC HANDLER DEMONSTRATION")
    print("=" * 80)
    
    handler = FallbackHandler()
    
    # Test cases with uncertain information
    test_cases = [
        {
            'text': "We are stuck here!",
            'detected_needs': [],
            'detected_quantities': [],
            'detected_locations': [],
            'urgency_keywords': ['stuck']
        },
        {
            'text': "A family stuck near the river!",
            'detected_needs': [],
            'detected_quantities': [],
            'detected_locations': [],
            'urgency_keywords': ['stuck']
        },
        {
            'text': "Help! Several people injured at the old bridge",
            'detected_needs': [],
            'detected_quantities': [],
            'detected_locations': [],
            'urgency_keywords': ['help']
        },
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{'─' * 80}")
        print(f"Test Case {i}: \"{case['text']}\"")
        print(f"{'─' * 80}")
        
        # Apply fallback logic
        need_result = handler.infer_need(case['text'], case['detected_needs'])
        qty_result = handler.estimate_quantity(case['text'], case['detected_quantities'])
        loc_result = handler.resolve_location(case['text'], case['detected_locations'])
        urg_result = handler.score_urgency(case['text'], case['urgency_keywords'])
        
        # Create final output
        output = FinalNEROutput(
            need=need_result.resolved_value,
            need_confidence=need_result.confidence,
            need_reasoning=need_result.reasoning,
            quantity=qty_result.resolved_value,
            quantity_confidence=qty_result.confidence,
            quantity_reasoning=qty_result.reasoning,
            location=loc_result.resolved_value,
            location_confidence=loc_result.confidence,
            location_reasoning=loc_result.reasoning,
            urgency_score=int(urg_result.resolved_value),
            urgency_confidence=urg_result.confidence,
            urgency_reasoning=urg_result.reasoning,
            overall_confidence=(need_result.confidence + qty_result.confidence + 
                              loc_result.confidence + urg_result.confidence) / 4,
            raw_text=case['text']
        )
        
        print(output.format_output())
    
    print("\n" + "=" * 80)
    print("FALLBACK LOGIC SUMMARY")
    print("=" * 80)
    print("\n✓ Uncertain Need → Inferred from context keywords")
    print("✓ Uncertain Quantity → Applied default estimates")
    print("✓ Uncertain Location → Fuzzy matched to landmarks")
    print("✓ Uncertain Urgency → Scored using keyword intensity")
    print("\nAll outputs include:")
    print("  - Resolved value")
    print("  - Confidence percentage")
    print("  - Human-readable reasoning")
    print("  - Fallback indicator")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
