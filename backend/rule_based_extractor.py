"""
GRASP Step 1: Rule-Based Entity Extraction with Epistemic Honesty
Precision > Completeness | Explainability > Accuracy Hype | Escalation > Pretending
"""

import re
from typing import List, Optional
from dataclasses import dataclass, field
from enum import Enum
from text_normalizer import TextNormalizer


class EntityType(Enum):
    """Entity types for disaster response NER."""
    NEED = "NEED"
    QUANTITY = "QUANTITY"
    LOCATION = "LOCATION"
    URGENCY_CUE = "URGENCY_CUE"
    VULNERABLE_GROUP = "VULNERABLE_GROUP"
    TIME_CUE = "TIME_CUE"


@dataclass
class EntityClaim:
    """
    A claim about an extracted entity with confidence and reasoning.
    
    GRASP Philosophy:
    - Never return a value without confidence
    - Never claim confidence without reasoning
    - Admit uncertainty early via escalation flag
    """
    type: EntityType
    value: str
    confidence: float  # 0.0 to 1.0
    reason: str  # WHY we believe this
    evidence: List[str] = field(default_factory=list)  # Matched tokens
    source: str = "rule_based"
    requires_escalation: bool = False
    
    def __post_init__(self):
        """Validate confidence is in valid range."""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"Confidence must be 0.0-1.0, got {self.confidence}")


@dataclass
class ExtractionResult:
    """Result of rule-based extraction with epistemic honesty."""
    entities: List[EntityClaim] = field(default_factory=list)
    overall_confidence: float = 0.0
    escalation_required: bool = False
    summary_reason: str = ""
    raw_text: str = ""
    normalized_text: str = ""


class RuleBasedExtractor:
    """
    GRASP Step 1: Deterministic entity extraction with confidence tracking.
    
    Core Principles:
    1. Precision over recall - only extract what we're confident about
    2. Explainability - every extraction includes reasoning
    3. Admit uncertainty - flag ambiguous cases for escalation
    4. No inference - "family" doesn't become "4 people" here
    5. Orthogonal entities - urgency is computed later, not extracted
    """
    
    # Confidence thresholds
    CONFIDENCE_EXACT_MATCH = 0.85
    CONFIDENCE_REGEX_MATCH = 0.75
    CONFIDENCE_PROXIMITY_PATTERN = 0.65
    CONFIDENCE_FUZZY_MATCH = 0.55
    ESCALATION_THRESHOLD = 0.70
    
    def __init__(self):
        """Initialize with high-precision dictionaries and patterns."""
        
        # NEED Dictionary (High Precision)
        self.need_keywords = {
            'rescue': ['stuck', 'trapped', 'stranded', 'cannot move', 'cannot escape', 'drowning', 'sinking'],
            'medical': ['injured', 'bleeding', 'unconscious', 'pain', 'hurt', 'sick', 
                       'ambulance', 'doctor', 'hospital', 'medicine', 'first aid'],
            'water': ['water', 'drinking water', 'no water', 'water shortage'],
            'food': ['food', 'hungry', 'starving', 'meal', 'rice', 'bread', 'ration', 
                     'wants food', 'need food'],
            'shelter': ['shelter', 'roof', 'homeless', 'nowhere to go', 'tent', 'blanket'],
            'transport': ['transport', 'vehicle', 'evacuation', 'boat', 'rescue vehicle'],
            'power': ['electricity', 'power', 'generator', 'battery', 'light'],
            'communication': ['phone', 'network', 'internet', 'signal', 'communication']
        }
        
        # Flatten for quick lookup
        self.all_need_terms = {}
        for category, terms in self.need_keywords.items():
            for term in terms:
                self.all_need_terms[term.lower()] = category
        
        # VULNERABLE GROUP Dictionary (Mandatory Detection)
        self.vulnerable_keywords = {
            'child': ['child', 'children', 'baby', 'infant', 'kid', 'kids', 'toddler',
                     'குழந்தை', 'बच्चा'],
            'elderly': ['elderly', 'old', 'senior', 'aged', 'grandparent',
                       'amma', 'appa', 'வயதானவர்'],
            'pregnant': ['pregnant', 'expecting', 'maternity', 'expectant mother'],
            'disabled': ['disabled', 'wheelchair', 'blind', 'deaf', 'handicapped',
                        'mobility impaired', 'சக்கர நாற்காலி']
        }
        
        # Flatten vulnerable terms
        self.all_vulnerable_terms = {}
        for category, terms in self.vulnerable_keywords.items():
            for term in terms:
                self.all_vulnerable_terms[term.lower()] = category
        
        # URGENCY CUE Dictionary (Refined for Exclusivity)
        self.urgency_cues = {
            # CRITICAL: Imminent loss of life
            'critical': ['dying', 'death', 'critical', 'life threatening', 'drowning', 'unconscious'],
            
            # HIGH: Immediate need but not necessarily dying yet
            'high': ['urgent', 'asap', 'now', 'quickly', 'desperate', 'serious',
                    'trapped', 'collapsing', 'sinking', 'emergency', 'sos', 'mayday', 'help now', 
                    'immediate', 'immediately'],
            
            # MEDIUM: Standard need
            'medium': ['need', 'require', 'help', 'please', 'stuck', 'thirsty', 'hungry'],
            
            # LOW: Preferable / Information
            'low': ['when available', 'if possible', 'would like', 'prefer']
        }
        
        # Flatten urgency cues
        self.all_urgency_terms = {}
        for category, terms in self.urgency_cues.items():
            for term in terms:
                self.all_urgency_terms[term.lower()] = category
        
        # QUANTITY Patterns (Explicit only, no inference)
        self.quantity_pattern = re.compile(
            r'\b(\d+(?:\.\d+)?)\s*(people|person|persons|individual|individuals|'
            r'family|families|child|children|adult|adults|injured|victim|victims|'
            r'bottle|bottles|liter|liters|kg|kilogram|box|boxes|packet|packets|bag|bags)\b',
            re.IGNORECASE
        )
        
        # LOCATION Patterns
        self.proximity_words = ['near', 'at', 'in', 'around', 'by', 'beside', 
                               'behind', 'front of', 'close to', 'next to']
        
        self.landmarks = [
            'school', 'hospital', 'church', 'temple', 'mosque', 'bridge', 'river',
            'market', 'station', 'airport', 'park', 'building', 'road', 'street'
        ]
        
        # Location proximity pattern
        self.location_pattern = re.compile(
            r'\b(' + '|'.join(self.proximity_words) + r')\s+([A-Z][a-zA-Z\s]{2,})',
            re.IGNORECASE
        )
        
        # TIME CUE patterns (optional but useful)
        self.time_cues = ['since morning', 'hours ago', 'yesterday', 'for \d+ hours',
                         'since \d+', 'minutes ago', 'all day', 'all night']
        
        # ADMINISTRATIVE AREAS (Explicit, High Confidence)
        self.administrative_areas = [
            'tambaram', 'chromepet', 'pallavaram', 'guindy', 'velachery', 'adyar',
            'saidapet', 't nagar', 'anna nagar', 'mylapore', 'chennai', 'kanchipuram',
            'chengalpattu', 'thiruvanmiyur', 'perungudi', 'sholinganallur'
        ]

        # Initialize text normalizer
        self.normalizer = TextNormalizer()
    
    def _check_escalation_criteria(self, entities: List[EntityClaim]) -> tuple[bool, str]:
        """
        Determine if extraction requires escalation to Layer 2 (LLM).
        
        Escalation Criteria:
        - Any entity confidence < 0.7
        - Location is vague (proximity words present) AND not an admin area
        - Quantity implied but not explicit
        - Conflicting information that cannot be resolved by rules
        - Vulnerable groups present (priority escalation)
        
        Returns:
            (requires_escalation, reason)
        """
        reasons = []
        
        # Check confidence scores
        low_confidence = [e for e in entities if e.confidence < self.ESCALATION_THRESHOLD]
        if low_confidence:
            reasons.append(f"Low confidence entities: {len(low_confidence)}")
        
        # Check for vague locations
        # ONLY escalate if it is a TRUE vague location (requires interpretation)
        for e in entities:
             if e.type == EntityType.LOCATION and e.requires_escalation:
                 # Double check: is it an administrative area?
                 if any(area in e.value.lower() for area in self.administrative_areas):
                     # False alarm - this is a known area
                     continue
                 reasons.append("Vague location patterns require interpretation")
        
        # Check for vulnerable groups (always escalate for priority)
        vulnerable = [e for e in entities if e.type == EntityType.VULNERABLE_GROUP]
        if vulnerable:
            reasons.append(f"Vulnerable groups detected: {len(vulnerable)}")
        
        # Check if any entity explicitly requests escalation (and verify it's valid)
        explicit_escalation = False
        for e in entities:
            if e.requires_escalation:
                # If it's a location that is actually an admin area, ignore the flag
                if e.type == EntityType.LOCATION and any(area in e.value.lower() for area in self.administrative_areas):
                    continue
                explicit_escalation = True
        
        requires_escalation = len(reasons) > 0 or explicit_escalation
        summary = "; ".join(reasons) if reasons else "High confidence extraction"
        
        return requires_escalation, summary
    
    def extract_needs(self, text: str) -> List[EntityClaim]:
        """
        Extract NEED entities with confidence and reasoning.
        
        Refined Logic (Round 4):
        - "Stuck/Trapped" is a SITUATION, not automatically a "Rescue" need.
        - Only map to "Rescue" if:
            a) Life-threatening keywords present (rising water, injury, etc)
            b) Explicit "rescue" keyword used
            c) No other specific resource (food/water) requested? (Debatable, but user wants separation)
        - "Hunger" -> Food
        - "Thirsty" -> Water
        """
        entities = []
        text_lower = text.lower()
        
        # 1. Detect Life-Threatening Context
        life_threatening_keywords = [
            'rising', 'flowing', 'neck deep', 'drowning', 'sinking', 'collapsed', 
            'buried', 'under debris', 'bleeding', 'unconscious', 'dying', 'chest pain',
            'breathing', 'trapped inside'
        ]
        has_life_threat = any(kw in text_lower for kw in life_threatening_keywords)
        
        # 2. Iterate through dictionaries
        for term, category in self.all_need_terms.items():
            if term in text_lower:
                
                # Special handling for "water" in flood context
                # Special handling for "water" in flood context
                if category == 'water' and term == 'water':
                    # STRICT RULE: "Water in my house" is a CONDITION, not a NEED.
                    # Only allow "water" if it's clearly "drinking water" or "need water"
                    # If the context implies flooding (water inside, water in house), SKIP IT.
                    flood_context_patterns = [
                        "water in my house", "water inside", "flood water", "water entering",
                        "water level", "water surrounding", "water everywhere"
                    ]
                    if any(pat in text_lower for pat in flood_context_patterns):
                         # Unless they explicitly say "drinking water" or "need water" elsewhere?
                         # For now, strict exclusion to fail safe.
                         continue

                # Special handling for "Rescue" category terms that are actually just "Situational"
                
                # Special handling for "Rescue" category terms that are actually just "Situational"
                # e.g. "stuck", "trapped", "stranded"
                situational_terms = ['stuck', 'trapped', 'stranded', 'cannot move', 'cannot escape']
                
                if category == 'rescue' and term in situational_terms:
                    # Only map to RESCUE if life threat is present
                    if has_life_threat:
                         entities.append(EntityClaim(
                            type=EntityType.NEED,
                            value='rescue',
                            confidence=self.CONFIDENCE_EXACT_MATCH,
                            reason=f"Rescue needed due to explicit life threat: '{term}' + context",
                            evidence=[term],
                            requires_escalation=False
                        ))
                    else:
                        # It's just a situation context, effectively. Can be used for boosting urgency later.
                        # Do we output it as a need? User says "Stuck alone does not imply rescue".
                        # But we might need to capture it as a claim for the pipeline to see.
                        # Let's map it to a "situation" entity or just SKIP it as a need?
                        # User said: "Stuck -> CONTEXT, not NEED". 
                        # So we do NOT add it as a NEED entity here.
                        pass
                
                else:
                    # Standard mapping (Food, Water, Medical, explicit 'Rescue' word)
                    entities.append(EntityClaim(
                        type=EntityType.NEED,
                        value=category,
                        confidence=self.CONFIDENCE_EXACT_MATCH,
                        reason=f"Exact match: '{term}' found in NEED dictionary",
                        evidence=[term],
                        requires_escalation=False
                    ))
                
        # Deduplicate
        # If "rescue" was added multiple times, keep one.
        unique_entities = []
        seen_values = set()
        for e in entities:
            if e.value not in seen_values:
                unique_entities.append(e)
                seen_values.add(e.value)
                
        return unique_entities
    
    def extract_quantities(self, text: str) -> List[EntityClaim]:
        """
        Extract QUANTITY entities - explicit numbers only.
        
        GRASP Rule: NO inference here.
        - "5 people" ✅ Extract
        - "family" ❌ Don't guess, escalate
        - "few people" ❌ Don't guess, escalate
        """
        entities = []
        
        matches = self.quantity_pattern.findall(text)
        for number, unit in matches:
            # Only accept explicit numeric quantities
            try:
                numeric_value = float(number)
                
                # High confidence for explicit numbers
                entities.append(EntityClaim(
                    type=EntityType.QUANTITY,
                    value=f"{number} {unit}",
                    confidence=self.CONFIDENCE_REGEX_MATCH,
                    reason=f"Explicit numeric quantity: {number} {unit}",
                    evidence=[number, unit],
                    requires_escalation=False
                ))
            except ValueError:
                # If it's not a clear number, don't extract
                continue
        
        # Check for implied quantities (escalation candidates)
        implied_terms = ['family', 'families', 'group', 'crowd', 'many', 'few', 'several']
        text_lower = text.lower()
        
        for term in implied_terms:
            if term in text_lower:
                # Flag for escalation - LLM can infer
                entities.append(EntityClaim(
                    type=EntityType.QUANTITY,
                    value=f"implied: {term}",
                    confidence=self.CONFIDENCE_FUZZY_MATCH,
                    reason=f"Implied quantity '{term}' requires inference",
                    evidence=[term],
                    requires_escalation=True
                ))
                break
        
        return entities
    
    def extract_locations(self, text: str) -> List[EntityClaim]:
        """
        Extract LOCATION entities with proximity awareness.
        
        Improved Logic:
        - Administrative areas -> High Confidence (No Escalation)
        - POI Patterns (Colleges, Hospitals) -> High Confidence (No Escalation)
        - Vague patterns -> Low Confidence (Escalation)
        """
        entities = []
        text_lower = text.lower()
        
        # Blacklist for invalid locations (context phrases)
        INVALID_LOCATIONS = ["my area", "my house", "my place", "here", "near me", "in my area", "in my house"]
        
        # 1. Check Administrative Areas (Highest Priority)
        for area in self.administrative_areas:
            if area in text_lower:
                entities.append(EntityClaim(
                    type=EntityType.LOCATION,
                    value=area.title(),
                    confidence=self.CONFIDENCE_EXACT_MATCH,
                    reason=f"Explicit administrative area mentioned: '{area.title()}'",
                    evidence=[area],
                    requires_escalation=False
                ))
                return entities

        # 2. Extract proximity patterns
        matches = self.location_pattern.findall(text)
        # Regex might overlap, but let's process matches
        
        # Whitelist suffixes for POIs
        poi_suffixes = ['college', 'school', 'hospital', 'station', 'university', 'temple', 'mall', 'creating']
        
        for proximity_word, location_name in matches:
            location_name = location_name.strip()
            location_lower = location_name.lower()
            
            # Skip invalid locations
            if location_lower in INVALID_LOCATIONS:
                continue
                
            # Check if it's a known landmark
            is_landmark = any(landmark in location_lower for landmark in self.landmarks)
            
            # Check if it's a POI suffix
            is_poi = any(location_lower.endswith(suffix) for suffix in poi_suffixes)
            
            # Check if it's an admin area (just in case regex caught it)
            is_admin = any(area in location_lower for area in self.administrative_areas)
            
            if is_admin or is_poi:
                # High confidence
                confidence = 0.85
                requires_escalation = False
                reason_type = "Administrative area" if is_admin else "Explicit Point of Interest"
                reason = f"{reason_type} detected within proximity pattern: '{location_name}'"
            elif is_landmark:
                confidence = self.CONFIDENCE_REGEX_MATCH
                requires_escalation = False
                reason = f"Proximity pattern with known landmark: '{proximity_word} {location_name}'"
            else:
                confidence = self.CONFIDENCE_PROXIMITY_PATTERN
                requires_escalation = True
                reason = f"Vague proximity pattern: '{proximity_word} {location_name}' needs interpretation"
            
            entities.append(EntityClaim(
                type=EntityType.LOCATION,
                value=f"{proximity_word} {location_name}",
                confidence=confidence,
                reason=reason,
                evidence=[proximity_word, location_name],
                requires_escalation=requires_escalation
            ))
        
        # 3. Extract multi-word capitalized place names (POI Detection)
        # Only if not already captured by proximity (overlap check)
        existing_values = [e.value for e in entities]
        
        place_pattern = re.compile(r'\b([A-Z][a-zA-Z]+\s+[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\b')
        places = place_pattern.findall(text)
        
        for place in places:
            # Avoid duplicates (simple check)
            if any(place in val for val in existing_values):
                continue
                
            if place.lower() in INVALID_LOCATIONS:
                continue
                
            # Check if it looks like a solid POI
            is_poi = any(place.lower().endswith(suffix) for suffix in poi_suffixes)
            
            if is_poi:
                confidence = 0.85 # High confidence for explicit POI
                requires_escalation = False
                reason = f"Explicit Point of Interest detected: '{place}'"
            else:
                confidence = self.CONFIDENCE_PROXIMITY_PATTERN
                requires_escalation = True
                reason = f"Multi-word capitalized pattern: '{place}' (likely location)"

            entities.append(EntityClaim(
                type=EntityType.LOCATION,
                value=place,
                confidence=confidence,
                reason=reason,
                evidence=[place],
                requires_escalation=requires_escalation
            ))
        
        return entities
    
    def extract_urgency_cues(self, text: str) -> List[EntityClaim]:
        """
        Extract URGENCY_CUE entities using Mutually Exclusive Hierarchy.
        
        Rule: CRITICAL > HIGH > MEDIUM > LOW
        If a higher cue is detected, ignore lower ones.
        """
        entities = []
        text_lower = text.lower()
        
        # Check hierarchy
        found_level = None
        detected_term = None
        
        # 1. Check Critical
        for term in self.urgency_cues['critical']:
            if term in text_lower:
                found_level = 'critical'
                detected_term = term
                break
        
        # 2. Check High (only if not critical)
        if not found_level:
            for term in self.urgency_cues['high']:
                if term in text_lower:
                    found_level = 'high'
                    detected_term = term
                    break
                    
        # 3. Check Medium (only if not high/critical)
        if not found_level:
            for term in self.urgency_cues['medium']:
                if term in text_lower:
                    found_level = 'medium'
                    detected_term = term
                    break
        
        # 4. Check Low
        if not found_level:
            for term in self.urgency_cues['low']:
                if term in text_lower:
                    found_level = 'low'
                    detected_term = term
                    break
        
        if found_level:
            entities.append(EntityClaim(
                type=EntityType.URGENCY_CUE,
                value=found_level,
                confidence=0.90, # High confidence in explicit keyword
                reason=f"Direct urgency keyword '{detected_term}' indicates {found_level.upper()}",
                evidence=[detected_term],
                requires_escalation=False
            ))
        
        return entities
    
    def extract_vulnerable_groups(self, text: str) -> List[EntityClaim]:
        """
        Extract VULNERABLE_GROUP entities (MANDATORY).
        
        Critical for disaster response priority.
        Always flagged for escalation to ensure proper handling.
        """
        entities = []
        text_lower = text.lower()
        
        # Context-aware detection to avoid false positives
        # Excluded contexts where vulnerable terms don't mean people
        excluded_contexts = ['old bridge', 'old building', 'old road', 'old house', 
                            'old structure', 'old town', 'old city']
        
        # Check if text contains excluded contexts
        has_excluded_context = any(ctx in text_lower for ctx in excluded_contexts)
        
        for term, category in self.all_vulnerable_terms.items():
            if term in text_lower:
                # Skip if it's in an excluded context (e.g., "old bridge")
                if term == 'old' and has_excluded_context:
                    continue
                
                # Vulnerable group detected - always important
                entities.append(EntityClaim(
                    type=EntityType.VULNERABLE_GROUP,
                    value=category,
                    confidence=self.CONFIDENCE_EXACT_MATCH,
                    reason=f"Vulnerable group detected: '{term}' matches {category}",
                    evidence=[term],
                    requires_escalation=True  # Always escalate for priority handling
                ))
                break  # Take first match
        
        return entities
    
    def extract_time_cues(self, text: str) -> List[EntityClaim]:
        """
        Extract TIME_CUE entities (optional but useful).
        
        Temporal context helps with urgency and situation reasoning.
        """
        entities = []
        text_lower = text.lower()
        
        for cue in self.time_cues:
            # Check if pattern exists
            if re.search(cue, text_lower):
                entities.append(EntityClaim(
                    type=EntityType.TIME_CUE,
                    value=cue,
                    confidence=self.CONFIDENCE_REGEX_MATCH,
                    reason=f"Temporal cue detected: '{cue}'",
                    evidence=[cue],
                    requires_escalation=False
                ))
                break
        
        return entities
    
    def extract(self, text: str, normalize: bool = True) -> ExtractionResult:
        """
        Main extraction method - GRASP Step 1 with epistemic honesty.
        
        Process:
        1. Extract all entity types independently
        2. Compute confidence scores
        3. Determine escalation requirements
        4. Return claims with reasoning
        
        Args:
            text: Input text
            normalize: Whether to normalize text first
            
        Returns:
            ExtractionResult with entities, confidence, and escalation flag
        """
        raw_text = text
        
        # Normalize text if requested
        if normalize:
            normalized_text = self.normalizer.normalize(
                text,
                lowercase=False,  # Keep case for location detection
                remove_urls=True,
                remove_emojis=True,
                remove_special_chars=False,
                normalize_repeated=True
            )
        else:
            normalized_text = text
        
        # Extract all entity types
        all_entities = []
        
        all_entities.extend(self.extract_needs(normalized_text))
        all_entities.extend(self.extract_quantities(normalized_text))
        all_entities.extend(self.extract_locations(normalized_text))
        all_entities.extend(self.extract_urgency_cues(normalized_text))
        all_entities.extend(self.extract_vulnerable_groups(normalized_text))
        all_entities.extend(self.extract_time_cues(normalized_text))
        
        # Compute overall confidence
        if all_entities:
            overall_confidence = sum(e.confidence for e in all_entities) / len(all_entities)
        else:
            overall_confidence = 0.0
        
        # Determine escalation requirements
        escalation_required, summary_reason = self._check_escalation_criteria(all_entities)
        
        return ExtractionResult(
            entities=all_entities,
            overall_confidence=overall_confidence,
            escalation_required=escalation_required,
            summary_reason=summary_reason,
            raw_text=raw_text,
            normalized_text=normalized_text
        )
    
    def format_result(self, result: ExtractionResult) -> str:
        """Format extraction result for human readability."""
        output = []
        output.append("=" * 80)
        output.append("GRASP STEP 1: RULE-BASED EXTRACTION")
        output.append("=" * 80)
        
        output.append(f"\nOverall Confidence: {result.overall_confidence:.2f}")
        output.append(f"Escalation Required: {'YES' if result.escalation_required else 'NO'}")
        output.append(f"Reason: {result.summary_reason}")
        
        output.append(f"\nExtracted Entities: {len(result.entities)}")
        output.append("-" * 80)
        
        for i, entity in enumerate(result.entities, 1):
            output.append(f"\n{i}. {entity.type.value}")
            output.append(f"   Value: {entity.value}")
            output.append(f"   Confidence: {entity.confidence:.2f}")
            output.append(f"   Reason: {entity.reason}")
            output.append(f"   Evidence: {', '.join(entity.evidence)}")
            if entity.requires_escalation:
                output.append(f"   WARNING: Requires Escalation")
        
        output.append("\n" + "=" * 80)
        
        return "\n".join(output)


def main():
    """Demonstration of GRASP Step 1 extraction."""
    
    print("=" * 80)
    print("GRASP STEP 1 DEMONSTRATION")
    print("Rule-Based Extraction with Epistemic Honesty")
    print("=" * 80)
    
    extractor = RuleBasedExtractor()
    
    # Test messages with varying complexity
    test_messages = [
        # High confidence case
        "Need water urgently. 5 people trapped near the old bridge.",
        
        # Vulnerable group case
        "Child stuck in building. Need rescue immediately.",
        
        # Vague location case (should escalate)
        "Family stranded somewhere near the market area.",
        
        # Implied quantity (should escalate)
        "Several families need food and shelter.",
        
        # Conflicting cues
        "Urgent help needed when available near Tambaram.",
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST MESSAGE {i}")
        print(f"{'=' * 80}")
        print(f"Input: \"{message}\"")
        print()
        
        result = extractor.extract(message)
        print(extractor.format_result(result))
        
        # Show escalation decision
        if result.escalation_required:
            print("\nWARNING: ESCALATION TO LAYER 2 (LLM) RECOMMENDED")
            print(f"Reason: {result.summary_reason}")
        else:
            print("\nOK: HIGH CONFIDENCE - CAN USE RULE-BASED RESULTS DIRECTLY")


if __name__ == "__main__":
    main()
