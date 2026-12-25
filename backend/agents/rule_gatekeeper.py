"""
Rule Gatekeeper - Controller Layer (NOT an LLM)

Purpose:
- Enforce hard constraints
- Block invalid inferences
- Cap urgency scores
- Resolve conflicts

Philosophy: Nothing bypasses this layer. All agent outputs must be validated.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class NeedCategory(Enum):
    """Valid need categories for emergency response."""
    WATER = "water"
    FOOD = "food"
    MEDICAL = "medical"
    RESCUE = "rescue"
    SHELTER = "shelter"
    TRANSPORT = "transport"
    CLOTHING = "clothing"
    SANITATION = "sanitation"
    COMMUNICATION = "communication"
    POWER = "power"
    UNKNOWN = "unknown"


@dataclass
class ValidationResult:
    """Result of a validation check."""
    is_valid: bool
    original_value: Any
    corrected_value: Any = None
    reason: str = ""
    rule_applied: str = ""


@dataclass
class GatekeeperOutput:
    """Final output after all validations."""
    need: str
    secondary_needs: List[str]
    quantity: str
    location: str
    urgency: int  # 0-100 scale
    confidence: float
    validations: List[ValidationResult] = field(default_factory=list)
    blocked_inferences: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class RuleGatekeeper:
    """
    Controller that enforces hard constraints on all agent outputs.
    
    This is NOT an LLM - it's pure Python rule enforcement.
    Every decision from Gemini agents must pass through here.
    """
    
    # Invalid need mappings (what should NOT be inferred)
    INVALID_NEED_INFERENCES = {
        "hungry": "rescue",      # hunger ≠ rescue
        "hunger": "rescue",
        "thirsty": "rescue",     # thirst ≠ rescue  
        "tired": "medical",      # tired ≠ medical emergency
        "scared": "rescue",      # scared ≠ needs rescue
        "worried": "medical",
    }
    
    # Invalid location patterns
    INVALID_LOCATION_PATTERNS = [
        "my area",
        "my place", 
        "here",
        "this place",
        "nearby",
        "around here",
        "somewhere",
        "some place",
        "our area",
        "my locality",
        "my neighborhood",
    ]
    
    # Life-threat keywords (allow max urgency)
    LIFE_THREAT_KEYWORDS = [
        "dying", "death", "dead", "critical", "unconscious",
        "drowning", "trapped", "collapsed", "bleeding heavily",
        "heart attack", "stroke", "not breathing", "choking",
        "severe injury", "life threatening", "emergency",
        "child trapped", "baby", "infant", "elderly trapped"
    ]
    
    # Urgency modifier keywords
    URGENCY_BOOSTERS = {
        "immediately": 15,
        "urgent": 10,
        "urgently": 10,
        "asap": 10,
        "now": 8,
        "quickly": 5,
        "fast": 5,
        "hurry": 8,
        "emergency": 15,
        "critical": 20,
        "desperate": 12,
        "please help": 5,
    }
    
    # Vulnerable groups (escalate priority)
    VULNERABLE_GROUPS = [
        "child", "children", "baby", "infant", "toddler",
        "elderly", "old person", "senior", "aged",
        "pregnant", "disabled", "handicapped",
        "sick", "injured", "patient"
    ]
    
    def __init__(self, 
                 max_urgency_without_life_threat: int = 70,
                 min_confidence_threshold: float = 0.3):
        """
        Initialize the Rule Gatekeeper.
        
        Args:
            max_urgency_without_life_threat: Cap urgency if no life-threat detected (default 70)
            min_confidence_threshold: Minimum confidence to accept extraction (default 0.3)
        """
        self.max_urgency_no_threat = max_urgency_without_life_threat
        self.min_confidence = min_confidence_threshold
    
    def validate_need(self, 
                      candidate_need: str, 
                      original_text: str,
                      inferred_from: Optional[str] = None) -> ValidationResult:
        """
        Validate that a need inference is valid.
        
        Rules:
        - Block invalid mappings (hunger ≠ rescue)
        - Ensure need is in valid categories
        
        Args:
            candidate_need: The suggested need category
            original_text: Original message text
            inferred_from: What keyword triggered this inference
            
        Returns:
            ValidationResult with validity and corrections
        """
        candidate_lower = candidate_need.lower().strip()
        
        # Check for invalid inferences
        if inferred_from:
            inferred_lower = inferred_from.lower()
            if inferred_lower in self.INVALID_NEED_INFERENCES:
                invalid_target = self.INVALID_NEED_INFERENCES[inferred_lower]
                if candidate_lower == invalid_target:
                    return ValidationResult(
                        is_valid=False,
                        original_value=candidate_need,
                        corrected_value=None,
                        reason=f"'{inferred_from}' cannot be inferred as '{invalid_target}'",
                        rule_applied="INVALID_NEED_INFERENCE"
                    )
        
        # Check if need is in valid categories
        valid_needs = [n.value for n in NeedCategory]
        if candidate_lower not in valid_needs:
            # Try to map to closest valid need
            closest = self._find_closest_need(candidate_lower)
            return ValidationResult(
                is_valid=True,
                original_value=candidate_need,
                corrected_value=closest,
                reason=f"Mapped '{candidate_need}' to valid category '{closest}'",
                rule_applied="NEED_CATEGORY_MAPPING"
            )
        
        return ValidationResult(
            is_valid=True,
            original_value=candidate_need,
            corrected_value=candidate_need,
            reason="Valid need category",
            rule_applied="NEED_VALIDATION_PASS"
        )
    
    def validate_location(self, 
                          location: str,
                          original_text: str) -> ValidationResult:
        """
        Validate that a location is specific enough.
        
        Rules:
        - Block vague patterns ("my area", "here", etc.)
        - Require some specificity
        
        Args:
            location: The suggested location
            original_text: Original message text
            
        Returns:
            ValidationResult with validity and corrections
        """
        location_lower = location.lower().strip()
        
        # Check for invalid patterns
        for pattern in self.INVALID_LOCATION_PATTERNS:
            if pattern in location_lower or location_lower == pattern:
                return ValidationResult(
                    is_valid=False,
                    original_value=location,
                    corrected_value="LOCATION_UNSPECIFIED",
                    reason=f"'{location}' is too vague - requires specific location",
                    rule_applied="INVALID_LOCATION_PATTERN"
                )
        
        # Check minimum length (very short locations are suspicious)
        if len(location.strip()) < 3:
            return ValidationResult(
                is_valid=False,
                original_value=location,
                corrected_value="LOCATION_UNSPECIFIED",
                reason="Location too short to be meaningful",
                rule_applied="LOCATION_TOO_SHORT"
            )
        
        return ValidationResult(
            is_valid=True,
            original_value=location,
            corrected_value=location,
            reason="Location is sufficiently specific",
            rule_applied="LOCATION_VALIDATION_PASS"
        )
    
    def validate_quantity(self, 
                          quantity: str,
                          original_text: str) -> ValidationResult:
        """
        Validate quantity extraction.
        
        Rules:
        - Must be parseable or flagged uncertain
        - Numeric or known patterns (family, couple, etc.)
        
        Args:
            quantity: The suggested quantity
            original_text: Original message text
            
        Returns:
            ValidationResult with validity
        """
        quantity_lower = quantity.lower().strip()
        
        # Known quantity patterns
        known_patterns = {
            "family": "~4 people",
            "couple": "2 people",
            "few": "3-5 people",
            "several": "5-7 people",
            "many": "10+ people",
            "some": "2-5 people",
            "group": "5-10 people"
        }
        
        # Check if it's a number
        if self._extract_number(quantity) is not None:
            return ValidationResult(
                is_valid=True,
                original_value=quantity,
                corrected_value=quantity,
                reason="Numeric quantity detected",
                rule_applied="QUANTITY_NUMERIC"
            )
        
        # Check known patterns
        for pattern, estimate in known_patterns.items():
            if pattern in quantity_lower:
                return ValidationResult(
                    is_valid=True,
                    original_value=quantity,
                    corrected_value=f"{quantity} ({estimate})",
                    reason=f"Known pattern '{pattern}' mapped to estimate",
                    rule_applied="QUANTITY_PATTERN_MATCH"
                )
        
        # Unknown quantity
        return ValidationResult(
            is_valid=True,
            original_value=quantity,
            corrected_value=f"{quantity} (UNCERTAIN)",
            reason="Quantity not clearly specified",
            rule_applied="QUANTITY_UNCERTAIN"
        )
    
    def cap_urgency(self, 
                    urgency_score: int,
                    original_text: str,
                    has_life_threat: Optional[bool] = None) -> ValidationResult:
        """
        Cap urgency score based on life-threat detection.
        
        Rules:
        - No life-threat keywords → max 70/100
        - Life-threat detected → allow up to 100
        
        Args:
            urgency_score: Proposed urgency (0-100)
            original_text: Original message for keyword detection
            has_life_threat: Override auto-detection if provided
            
        Returns:
            ValidationResult with capped urgency
        """
        # Auto-detect life threat if not provided
        if has_life_threat is None:
            has_life_threat = self._detect_life_threat(original_text)
        
        # Apply cap
        if not has_life_threat and urgency_score > self.max_urgency_no_threat:
            return ValidationResult(
                is_valid=True,
                original_value=urgency_score,
                corrected_value=self.max_urgency_no_threat,
                reason=f"Urgency capped to {self.max_urgency_no_threat} (no life-threat detected)",
                rule_applied="URGENCY_CAP_NO_THREAT"
            )
        
        # Ensure within bounds
        capped = max(0, min(100, urgency_score))
        
        return ValidationResult(
            is_valid=True,
            original_value=urgency_score,
            corrected_value=capped,
            reason="Urgency within valid range" + (" (life-threat detected)" if has_life_threat else ""),
            rule_applied="URGENCY_VALID"
        )
    
    def compute_urgency(self, 
                        original_text: str,
                        base_urgency: int = 50) -> int:
        """
        Compute urgency score from text using rules.
        
        This is called by the Decision Agent via function calling.
        
        Args:
            original_text: Message text
            base_urgency: Starting urgency level
            
        Returns:
            Final urgency score (0-100)
        """
        text_lower = original_text.lower()
        urgency = base_urgency
        
        # Apply boosters
        for keyword, boost in self.URGENCY_BOOSTERS.items():
            if keyword in text_lower:
                urgency += boost
        
        # Check life threat
        has_life_threat = self._detect_life_threat(original_text)
        if has_life_threat:
            urgency = max(urgency, 80)  # Minimum 80 for life threats
        
        # Check vulnerable groups
        for group in self.VULNERABLE_GROUPS:
            if group in text_lower:
                urgency += 10
                break  # Only add once
        
        # Apply cap
        result = self.cap_urgency(urgency, original_text, has_life_threat)
        return result.corrected_value
    
    def resolve_conflicts(self, entities: List[Dict]) -> List[Dict]:
        """
        Resolve conflicts between multiple entity extractions.
        
        Args:
            entities: List of extracted entities with confidence scores
            
        Returns:
            Resolved list with conflicts handled
        """
        resolved = []
        seen_types = {}
        
        for entity in sorted(entities, key=lambda x: x.get('confidence', 0), reverse=True):
            entity_type = entity.get('type', 'unknown')
            
            if entity_type not in seen_types:
                seen_types[entity_type] = entity
                resolved.append(entity)
            else:
                # Conflict - keep higher confidence one
                existing = seen_types[entity_type]
                if entity.get('confidence', 0) > existing.get('confidence', 0) + 0.2:
                    # Significantly higher confidence - replace
                    resolved.remove(existing)
                    resolved.append(entity)
                    seen_types[entity_type] = entity
        
        return resolved
    
    def enforce_all_rules(self,
                          extraction: Dict,
                          original_text: str) -> GatekeeperOutput:
        """
        Master validation - apply all rules to an extraction result.
        
        Args:
            extraction: Dict with need, secondary_needs, quantity, location, urgency
            original_text: Original message text
            
        Returns:
            GatekeeperOutput with validated/corrected values
        """
        validations = []
        blocked = []
        warnings = []
        
        # Validate primary need
        need_result = self.validate_need(
            extraction.get('need', 'unknown'),
            original_text,
            extraction.get('need_source')
        )
        validations.append(need_result)
        if not need_result.is_valid:
            blocked.append(f"Need: {need_result.reason}")
            
        # Validate secondary needs
        validated_secondary = []
        raw_secondary = extraction.get('secondary_needs', [])
        for sec_need in raw_secondary:
            sec_result = self.validate_need(sec_need, original_text)
            if sec_result.is_valid:
                validated_secondary.append(sec_result.corrected_value)
            else:
                blocked.append(f"Secondary Need '{sec_need}': {sec_result.reason}")
        
        # Validate location
        location_result = self.validate_location(
            extraction.get('location', 'unknown'),
            original_text
        )
        validations.append(location_result)
        if not location_result.is_valid:
            warnings.append(f"Location: {location_result.reason}")
        
        # Validate quantity
        quantity_result = self.validate_quantity(
            extraction.get('quantity', 'unknown'),
            original_text
        )
        validations.append(quantity_result)
        if "UNCERTAIN" in str(quantity_result.corrected_value):
            warnings.append(f"Quantity: {quantity_result.reason}")
        
        # Validate urgency
        urgency_result = self.cap_urgency(
            extraction.get('urgency', 50),
            original_text
        )
        validations.append(urgency_result)
        
        return GatekeeperOutput(
            need=need_result.corrected_value or "unknown",
            secondary_needs=validated_secondary,
            quantity=quantity_result.corrected_value or "unknown",
            location=location_result.corrected_value if location_result.is_valid else "LOCATION_UNSPECIFIED",
            urgency=urgency_result.corrected_value,
            confidence=extraction.get('confidence', 0.5),
            validations=validations,
            blocked_inferences=blocked,
            warnings=warnings
        )
    
    def _detect_life_threat(self, text: str) -> bool:
        """Check if text contains life-threat keywords."""
        text_lower = text.lower()
        for keyword in self.LIFE_THREAT_KEYWORDS:
            if keyword in text_lower:
                return True
        return False
    
    def _detect_vulnerable_group(self, text: str) -> Optional[str]:
        """Check if text mentions vulnerable groups."""
        text_lower = text.lower()
        for group in self.VULNERABLE_GROUPS:
            if group in text_lower:
                return group
        return None
    
    def _find_closest_need(self, candidate: str) -> str:
        """Map a candidate need to the closest valid category."""
        mappings = {
            "drink": "water",
            "drinks": "water",
            "thirst": "water",
            "hungry": "food",
            "eat": "food",
            "meal": "food",
            "medicine": "medical",
            "doctor": "medical",
            "hospital": "medical",
            "ambulance": "medical",
            "help": "rescue",
            "stuck": "rescue",
            "trapped": "rescue",
            "stranded": "rescue",
            "house": "shelter",
            "roof": "shelter",
            "accommodation": "shelter",
            "vehicle": "transport",
            "car": "transport",
            "bus": "transport",
            "clothes": "clothing",
            "blanket": "clothing",
            "toilet": "sanitation",
            "phone": "communication",
            "electricity": "power",
            "generator": "power",
        }
        
        candidate_lower = candidate.lower()
        for key, value in mappings.items():
            if key in candidate_lower:
                return value
        
        return "unknown"
    
    def _extract_number(self, text: str) -> Optional[int]:
        """Extract a number from text if present."""
        import re
        numbers = re.findall(r'\d+', text)
        if numbers:
            return int(numbers[0])
        return None


# Demo
if __name__ == "__main__":
    gatekeeper = RuleGatekeeper()
    
    print("=" * 60)
    print("RULE GATEKEEPER DEMONSTRATION")
    print("=" * 60)
    
    # Test cases
    tests = [
        {
            "extraction": {"need": "rescue", "quantity": "family", "location": "Tambaram Station", "urgency": 85},
            "text": "Family trapped at Tambaram Station. Need rescue!",
            "expected": "Valid - life threat detected"
        },
        {
            "extraction": {"need": "rescue", "quantity": "1", "location": "my area", "urgency": 90},
            "text": "I'm hungry in my area",
            "expected": "Block - invalid location, cap urgency (no life threat)"
        },
        {
            "extraction": {"need": "water", "quantity": "some people", "location": "near school", "urgency": 60},
            "text": "Some people need water near school",
            "expected": "Valid - uncertain quantity warning"
        },
    ]
    
    for i, test in enumerate(tests, 1):
        print(f"\nTest {i}: {test['expected']}")
        print(f"Text: \"{test['text']}\"")
        
        result = gatekeeper.enforce_all_rules(test['extraction'], test['text'])
        
        print(f"Output:")
        print(f"  Need: {result.need}")
        print(f"  Quantity: {result.quantity}")
        print(f"  Location: {result.location}")
        print(f"  Urgency: {result.urgency}")
        print(f"  Blocked: {result.blocked_inferences}")
        print(f"  Warnings: {result.warnings}")
