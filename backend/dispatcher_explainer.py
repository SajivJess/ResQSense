"""
Dispatcher-Facing Explanation Generator
Converts technical GRASP extractions into human-trustable explanations.

Philosophy: Dispatchers need to know WHY, WHAT'S UNCERTAIN, and HOW WE KNOW.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class DispatcherExplanation:
    """Human-readable explanation for dispatchers."""
    alert_summary: str
    why_critical: List[str]  # Up to 3 key reasons
    what_is_certain: List[str]
    what_is_uncertain: List[str]
    detected_vs_inferred: Dict[str, List[str]]
    recommended_action: str
    confidence_assessment: str
    escalation_notes: Optional[str] = None


class DispatcherExplainer:
    """
    Generates dispatcher-facing explanations from GRASP pipeline results.
    
    Core Principles:
    1. Lead with actionable summary
    2. Explain critical factors (max 3)
    3. Admit uncertainties clearly
    4. Distinguish detection from inference
    5. Provide confidence context, not just scores
    """
    
    def __init__(self):
        """Initialize the explainer."""
        self.urgency_labels = {
            1: 'LOW PRIORITY',
            2: 'MODERATE',
            3: 'NORMAL',
            4: 'URGENT',
            5: 'CRITICAL'
        }
    
    def explain(self, pipeline_result: Dict) -> DispatcherExplanation:
        """
        Generate dispatcher-facing explanation from pipeline result.
        
        Args:
            pipeline_result: Output from complete_pipeline.process()
            
        Returns:
            DispatcherExplanation with human-readable insights
        """
        extraction = pipeline_result['extraction']
        grasp_step1 = pipeline_result['grasp_step1']
        volatility = pipeline_result.get('volatility', {})
        
        # 1. Generate alert summary
        alert_summary = self._generate_summary(extraction, volatility)
        
        # 2. Determine why this is critical/urgent
        why_critical = self._explain_criticality(
            extraction, grasp_step1, volatility
        )
        
        # 3. What we're certain about
        what_is_certain = self._list_certain_facts(grasp_step1)
        
        # 4. What remains uncertain
        what_is_uncertain = self._list_uncertainties(grasp_step1, extraction)
        
        # 5. Detected vs inferred breakdown
        detected_vs_inferred = self._separate_detection_inference(grasp_step1, extraction)
        
        # 6. Recommended action
        recommended_action = self._recommend_action(extraction, volatility, grasp_step1)
        
        # 7. Confidence assessment (human-readable)
        confidence_assessment = self._assess_confidence(grasp_step1, extraction)
        
        # 8. Escalation notes if applicable
        escalation_notes = self._generate_escalation_notes(grasp_step1, volatility)
        
        return DispatcherExplanation(
            alert_summary=alert_summary,
            why_critical=why_critical,
            what_is_certain=what_is_certain,
            what_is_uncertain=what_is_uncertain,
            detected_vs_inferred=detected_vs_inferred,
            recommended_action=recommended_action,
            confidence_assessment=confidence_assessment,
            escalation_notes=escalation_notes
        )
    
    def _generate_summary(self, extraction: Dict, volatility: Dict) -> str:
        """Generate one-line actionable summary."""
        need = extraction['need']
        location = extraction['location']
        quantity = extraction['quantity']
        urgency_score = extraction['urgency']['score']
        urgency_label = self.urgency_labels.get(urgency_score, 'UNKNOWN')
        
        # Handle unspecified locations
        loc_str = f" at {location}" if location != "Location not specified" else ""
        
        # Handle quantities
        qty_str = f" ({quantity})" if quantity and quantity != "~1 person" else ""
        
        return f"{urgency_label}: {need.upper()} needed{loc_str}{qty_str}"
    
    def _explain_criticality(
        self, extraction: Dict, grasp_step1: Dict, volatility: Dict
    ) -> List[str]:
        """
        Explain WHY this alert is critical (max 3 reasons).
        
        Priority order:
        1. Vulnerable groups
        2. High urgency cues
        3. Temporal escalation
        4. Location risk
        5. Quantity affected
        """
        reasons = []
        
        # Check for vulnerable groups
        vulnerable_entities = [
            e for e in grasp_step1['entities'] 
            if e['type'] == 'VULNERABLE_GROUP'
        ]
        if vulnerable_entities:
            for vuln in vulnerable_entities[:1]:  # Take first
                reasons.append(f"VULNERABLE GROUP: {vuln['value']} detected")
        
        # Check urgency cues
        urgency_cues = [
            e for e in grasp_step1['entities']
            if e['type'] == 'URGENCY_CUE' and e['value'] in ['critical', 'high']
        ]
        if urgency_cues and len(reasons) < 3:
            evidence = [e['evidence'] for e in urgency_cues]
            evidence_str = ', '.join([item for sublist in evidence for item in sublist[:1]])
            reasons.append(f"HIGH URGENCY CUES: {evidence_str}")
        
        # Check temporal escalation
        vol_boost = volatility.get('volatility_boost', 0)
        if vol_boost > 0 and len(reasons) < 3:
            reasons.append(f"TEMPORAL ESCALATION: +{vol_boost:.0f} urgency boost ({volatility.get('reason', 'repeated reports')})")
        
        # Check location risk (if specified and risky)
        location = extraction.get('location', '')
        if location and location != "Location not specified" and len(reasons) < 3:
            loc_conf = extraction.get('location_confidence', 0)
            if loc_conf >= 0.7:
                reasons.append(f"KNOWN LOCATION: {location} (verified)")
        
        # Check quantity if significant
        quantity = extraction.get('quantity', '')
        if quantity and 'people' in quantity.lower() and len(reasons) < 3:
            try:
                # Extract number from quantity string
                num_str = ''.join(filter(str.isdigit, quantity.split()[0]))
                if num_str and int(num_str) >= 5:
                    reasons.append(f"MULTIPLE AFFECTED: {quantity}")
            except:
                pass
        
        # Default if no specific reasons
        if not reasons:
            urgency_score = int(extraction['urgency']['score'])
            label = self.urgency_labels.get(urgency_score, 'UNKNOWN PRIORITY')
            if urgency_score >= 4:
                reasons.append(f"HIGH URGENCY LEVEL: {label}")
            else:
                reasons.append("Standard priority alert")
        
        return reasons[:3]  # Max 3 reasons
    
    def _list_certain_facts(self, grasp_step1: Dict) -> List[str]:
        """List what we're confident about (confidence >= 0.75)."""
        certain_facts = []
        
        high_conf_entities = [
            e for e in grasp_step1['entities']
            if e['confidence'] >= 0.75 and not e['requires_escalation']
        ]
        
        for entity in high_conf_entities:
            fact = f"{entity['type']}: {entity['value']} (confidence: {entity['confidence']:.2f})"
            certain_facts.append(fact)
        
        if not certain_facts:
            certain_facts.append("Limited high-confidence detections")
        
        return certain_facts
    
    def _list_uncertainties(self, grasp_step1: Dict, extraction: Dict) -> List[str]:
        """List what remains uncertain."""
        uncertainties = []
        
        # Check entities flagged for escalation
        uncertain_entities = [
            e for e in grasp_step1['entities']
            if e['requires_escalation'] or e['confidence'] < 0.70
        ]
        
        for entity in uncertain_entities:
            reason = entity.get('reason', 'Unknown')
            uncertainties.append(
                f"{entity['type']}: {entity['value']} - {reason} (conf: {entity['confidence']:.2f})"
            )
        
        # Check for missing critical information
        if extraction.get('location_confidence', 1.0) < 0.3:
            uncertainties.append("LOCATION: Not specified or very uncertain")
        
        if extraction.get('quantity_confidence', 1.0) < 0.5:
            qty = extraction.get('quantity', '')
            if 'implied' in qty.lower() or '~' in qty:
                uncertainties.append(f"QUANTITY: Estimated/inferred ({qty})")
        
        if not uncertainties:
            uncertainties.append("All key information extracted with high confidence")
        
        return uncertainties
    
    def _separate_detection_inference(
        self, grasp_step1: Dict, extraction: Dict
    ) -> Dict[str, List[str]]:
        """Separate what was detected (Step 1) vs inferred (Steps 2-3)."""
        detected = []
        inferred = []
        
        # All GRASP Step 1 entities are "detected"
        for entity in grasp_step1['entities']:
            if not entity['value'].startswith('implied:'):
                detected.append(
                    f"{entity['type']}: {entity['value']} "
                    f"(confidence: {entity['confidence']:.2f}, "
                    f"evidence: {', '.join(entity['evidence'][:2])})"
                )
        
        # Check if extraction values differ from detected (indicates inference)
        detected_needs = [e['value'] for e in grasp_step1['entities'] if e['type'] == 'NEED']
        if extraction['need'] not in detected_needs and detected_needs:
            inferred.append(f"NEED: {extraction['need']} (fallback applied)")
        
        detected_locs = [e['value'] for e in grasp_step1['entities'] if e['type'] == 'LOCATION']
        if extraction['location'] not in detected_locs and extraction['location'] != "Location not specified":
            inferred.append(f"LOCATION: {extraction['location']} (inferred/resolved)")
        
        # Check for quantity inference
        detected_qtys = [e['value'] for e in grasp_step1['entities'] if e['type'] == 'QUANTITY']
        extraction_qty = extraction.get('quantity', '')
        if extraction_qty and not any(qty in extraction_qty for qty in detected_qtys):
            if '~' in extraction_qty or 'estimated' in extraction_qty.lower():
                inferred.append(f"QUANTITY: {extraction_qty} (estimated by fallback)")
        
        return {
            'detected': detected if detected else ["No direct detections (low confidence message)"],
            'inferred': inferred if inferred else ["No inference needed (all detected directly)"]
        }
    
    def _recommend_action(
        self, extraction: Dict, volatility: Dict, grasp_step1: Dict
    ) -> str:
        """Recommend dispatcher action based on extraction quality."""
        urgency_score = extraction['urgency']['score']
        overall_conf = extraction['overall_confidence']
        escalation_required = grasp_step1['escalation_required']
        
        # Critical alerts
        if urgency_score >= 5:
            return "IMMEDIATE DISPATCH: Life-threatening situation - prioritize response"
        
        # High urgency
        if urgency_score >= 4:
            if overall_conf >= 0.7:
                return "URGENT DISPATCH: High confidence alert - allocate resources now"
            else:
                return "URGENT VERIFICATION: High urgency but uncertain details - confirm before dispatch"
        
        # Medium urgency
        if urgency_score == 3:
            if escalation_required:
                return "ASSESS & CLARIFY: Moderate alert with uncertainties - gather more info"
            else:
                return "STANDARD RESPONSE: Normal priority - dispatch when available"
        
        # Low urgency
        if overall_conf < 0.5:
            return "REQUEST CLARIFICATION: Low confidence extraction - verify details before action"
        
        return "MONITOR: Low priority - track situation but no immediate action required"
    
    def _assess_confidence(self, grasp_step1: Dict, extraction: Dict) -> str:
        """Provide human-readable confidence assessment."""
        overall_conf = grasp_step1['overall_confidence']
        escalation_req = grasp_step1['escalation_required']
        
        if overall_conf >= 0.85:
            assessment = "HIGH CONFIDENCE - Rule-based detection with strong signals"
        elif overall_conf >= 0.70:
            assessment = "MODERATE CONFIDENCE - Good detection but some uncertainties"
        elif overall_conf >= 0.55:
            assessment = "LOW CONFIDENCE - Weak signals, inference applied"
        else:
            assessment = "VERY LOW CONFIDENCE - Minimal detections, mostly estimated"
        
        if escalation_req:
            assessment += f" | ESCALATED: {grasp_step1['summary_reason']}"
        
        return assessment
    
    def _generate_escalation_notes(
        self, grasp_step1: Dict, volatility: Dict
    ) -> Optional[str]:
        """Generate notes if escalation occurred."""
        if not grasp_step1['escalation_required']:
            return None
        
        notes = f"Alert escalated to higher reasoning layer. Reason: {grasp_step1['summary_reason']}"
        
        # Add volatility context if applicable
        vol_boost = volatility.get('volatility_boost', 0)
        if vol_boost > 0:
            notes += f" | Temporal boost applied: +{vol_boost:.0f} urgency"
        
        return notes
    
    def format_for_display(self, explanation: DispatcherExplanation) -> str:
        """Format explanation for console/UI display."""
        lines = []
        lines.append("=" * 80)
        lines.append("DISPATCHER BRIEFING")
        lines.append("=" * 80)
        
        lines.append(f"\n[SUMMARY] {explanation.alert_summary}")
        
        lines.append(f"\n[WHY CRITICAL] ({len(explanation.why_critical)} factors)")
        for i, reason in enumerate(explanation.why_critical, 1):
            lines.append(f"  {i}. {reason}")
        
        lines.append(f"\n[CONFIDENCE] {explanation.confidence_assessment}")
        
        lines.append(f"\n[WHAT WE KNOW] ({len(explanation.what_is_certain)} facts)")
        for fact in explanation.what_is_certain[:5]:  # Max 5
            lines.append(f"  - {fact}")
        
        lines.append(f"\n[WHAT'S UNCERTAIN] ({len(explanation.what_is_uncertain)} items)")
        for uncertainty in explanation.what_is_uncertain[:5]:  # Max 5
            lines.append(f"  ? {uncertainty}")
        
        lines.append(f"\n[DETECTED vs INFERRED]")
        lines.append(f"  Detected (Step 1 - Rule-Based):")
        for item in explanation.detected_vs_inferred['detected'][:3]:
            lines.append(f"    + {item}")
        lines.append(f"  Inferred (Steps 2-3 - Reasoning/Fallback):")
        for item in explanation.detected_vs_inferred['inferred'][:3]:
            lines.append(f"    * {item}")
        
        lines.append(f"\n[RECOMMENDED ACTION]")
        lines.append(f"  >> {explanation.recommended_action}")
        
        if explanation.escalation_notes:
            lines.append(f"\n[ESCALATION NOTES]")
            lines.append(f"  ! {explanation.escalation_notes}")
        
        lines.append("\n" + "=" * 80)
        
        return "\n".join(lines)


def main():
    """Demo of dispatcher explainer."""
    from complete_pipeline import CompleteNERPipeline
    from datetime import datetime
    
    print("=" * 80)
    print("DISPATCHER EXPLAINER DEMONSTRATION")
    print("=" * 80)
    
    pipeline = CompleteNERPipeline(use_llm=False)
    explainer = DispatcherExplainer()
    
    # Test cases
    test_messages = [
        "Child trapped on rooftop. Help needed now!",
        "10 people need water at Tambaram Station. Urgent!",
        "Family stranded. Need rescue.",
        "Some folks might need stuff soon."
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST MESSAGE {i}")
        print(f"{'=' * 80}")
        print(f"Raw Input: \"{message}\"")
        print()
        
        # Process through pipeline
        result = pipeline.process(
            message,
            sender_id=f"sender_{i}",
            timestamp=datetime.now()
        )
        
        # Generate explanation
        explanation = explainer.explain(result)
        
        # Display formatted explanation
        print(explainer.format_for_display(explanation))


if __name__ == "__main__":
    main()
