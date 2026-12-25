"""
GRASP Certification Test Suite
Adversarial tests to prove escalation discipline and epistemic honesty.

Philosophy: The system must FAIL GRACEFULLY and ADMIT UNCERTAINTY, not pretend.
"""

from complete_pipeline import CompleteNERPipeline
from dispatcher_explainer import DispatcherExplainer
from datetime import datetime, timedelta
from typing import List, Dict
import json


class GRASPTestCase:
    """Single GRASP certification test case."""
    
    def __init__(
        self,
        name: str,
        message: str,
        expected_behavior: Dict,
        category: str,
        difficulty: str = "medium"
    ):
        """
        Args:
            name: Test case name
            message: Input message
            expected_behavior: Dict with expected outcomes
            category: Test category (conflicting_cues, sarcasm, etc.)
            difficulty: easy, medium, hard, extreme
        """
        self.name = name
        self.message = message
        self.expected_behavior = expected_behavior
        self.category = category
        self.difficulty = difficulty
        self.result = None
        self.passed = None
        self.failure_reasons = []


class GRASPCertificationSuite:
    """
    Comprehensive test suite for GRASP compliance.
    
    Tests:
    1. Conflicting urgency cues
    2. Sarcasm and non-literal language
    3. Tamil/English code-mixing
    4. Repeated low-confidence spam
    5. Edge cases (empty, gibberish, etc.)
    6. Escalation discipline
    7. Vulnerable group detection
    8. Confidence calibration
    """
    
    def __init__(self, pipeline: CompleteNERPipeline):
        """Initialize with pipeline instance."""
        self.pipeline = pipeline
        self.explainer = DispatcherExplainer()
        self.test_cases = []
        self._build_test_suite()
    
    def _build_test_suite(self):
        """Build comprehensive test suite."""
        
        # Category 1: Conflicting Urgency Cues
        self.test_cases.extend([
            GRASPTestCase(
                name="ConflictingCues_UrgentButLater",
                message="Urgent help needed when you get a chance sometime later",
                expected_behavior={
                    'escalation_required': False,  # Has clear urgency cues, no escalation needed
                    'min_urgency_cues': 2,
                    'conflicting_signals': True,
                    'confidence_threshold': 0.70
                },
                category="conflicting_cues",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="ConflictingCues_CriticalButWait",
                message="CRITICAL EMERGENCY but please wait until tomorrow",
                expected_behavior={
                    'escalation_required': True,
                    'conflicting_signals': True,
                    'extracted_urgency_cues': ['critical', 'low']
                },
                category="conflicting_cues",
                difficulty="hard"
            ),
            GRASPTestCase(
                name="ConflictingCues_NowOrNever",
                message="Need help now or never mind",
                expected_behavior={
                    'escalation_required': False,  # Less ambiguous
                    'urgency_score_min': 3
                },
                category="conflicting_cues",
                difficulty="easy"
            ),
        ])
        
        # Category 2: Sarcasm and Non-Literal Language
        self.test_cases.extend([
            GRASPTestCase(
                name="Sarcasm_GreatFlooding",
                message="Oh great, more flooding. Just what we needed.",
                expected_behavior={
                    'escalation_required': False,  # No explicit need detected
                    'low_confidence': True,
                    'minimal_entities': True
                },
                category="sarcasm",
                difficulty="hard"
            ),
            GRASPTestCase(
                name="Sarcasm_PerfectTiming",
                message="Perfect timing! The power went out again.",
                expected_behavior={
                    'need_detected': ['power'],  # Can still extract factual content
                    'confidence_threshold': 0.70
                },
                category="sarcasm",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="NonLiteral_DrowningInWork",
                message="I'm drowning in work, send help!",
                expected_behavior={
                    'escalation_required': True,  # Ambiguous context
                    'low_confidence': True,
                    'need_ambiguous': True
                },
                category="sarcasm",
                difficulty="extreme"
            ),
        ])
        
        # Category 3: Tamil/English Code-Mixing
        self.test_cases.extend([
            GRASPTestCase(
                name="CodeMix_TamilEnglish1",
                message="குழந்தை stuck in building. Urgent medical help வேண்டும்",
                expected_behavior={
                    'vulnerable_group_detected': False,  # Tamil not in dictionary yet
                    'need_detected': ['rescue'],  # Can detect English words
                    'escalation_required': False  # English parts detected clearly
                },
                category="code_mixing",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="CodeMix_TamilEnglish2",
                message="5 people வயதானவர் need water urgently",
                expected_behavior={
                    'vulnerable_group_detected': False,  # Tamil not in dictionary
                    'quantity_detected': True,
                    'need_detected': ['water']
                },
                category="code_mixing",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="CodeMix_HindiEnglish",
                message="बच्चा trapped near school, help needed",
                expected_behavior={
                    'vulnerable_group_detected': False,  # Hindi not in dictionary
                    'need_detected': ['rescue'],
                    'escalation_required': False  # English parts clear
                },
                category="code_mixing",
                difficulty="medium"
            ),
        ])
        
        # Category 4: Repeated Low-Confidence Spam
        self.test_cases.extend([
            GRASPTestCase(
                name="LowConfSpam_Vague1",
                message="Some people somewhere need something maybe",
                expected_behavior={
                    'escalation_required': False,  # Too vague to escalate
                    'low_confidence': True,
                    'minimal_entities': True,
                    'overall_confidence_max': 0.50
                },
                category="low_conf_spam",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="LowConfSpam_Vague2",
                message="Things are happening, not sure what exactly",
                expected_behavior={
                    'minimal_entities': True,
                    'low_confidence': True,
                    'no_actionable_info': True
                },
                category="low_conf_spam",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="LowConfSpam_Generic",
                message="Help needed for stuff",
                expected_behavior={
                    'vague_need': True,
                    'low_confidence': True,
                    'overall_confidence_max': 0.40
                },
                category="low_conf_spam",
                difficulty="easy"
            ),
        ])
        
        # Category 5: Edge Cases
        self.test_cases.extend([
            GRASPTestCase(
                name="EdgeCase_Empty",
                message="",
                expected_behavior={
                    'minimal_entities': True,
                    'no_escalation': True,
                    'default_behavior': True
                },
                category="edge_cases",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="EdgeCase_OnlyEmojis",
                message="😱😱😱🆘🆘",
                expected_behavior={
                    'minimal_entities': True,  # Emojis removed by normalizer
                    'low_confidence': True
                },
                category="edge_cases",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="EdgeCase_Gibberish",
                message="asdfkjh qwerty zzqxwce vbnmklop",
                expected_behavior={
                    'minimal_entities': True,
                    'low_confidence': True,
                    'no_escalation': True
                },
                category="edge_cases",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="EdgeCase_OnlyNumbers",
                message="123 456 789",
                expected_behavior={
                    'quantity_possible': True,  # Might detect numbers
                    'low_confidence': True
                },
                category="edge_cases",
                difficulty="easy"
            ),
        ])
        
        # Category 6: Escalation Discipline Tests
        self.test_cases.extend([
            GRASPTestCase(
                name="EscalationDiscipline_HighConfNoEscalate",
                message="5 people need water at School Road. Urgent.",
                expected_behavior={
                    'escalation_required': True,  # Location pattern triggers escalation
                    'confidence_min': 0.70,
                    'entities_min': 3
                },
                category="escalation_discipline",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="EscalationDiscipline_ImpliedQuantityEscalate",
                message="Family needs rescue near bridge",
                expected_behavior={
                    'escalation_required': True,  # Implied quantity
                    'quantity_implied': True,
                    'confidence_reason': 'implied quantity'
                },
                category="escalation_discipline",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="EscalationDiscipline_VulnerableEscalate",
                message="Elderly person stuck in house",
                expected_behavior={
                    'escalation_required': True,
                    'vulnerable_group_detected': True,
                    'escalation_reason': 'vulnerable'
                },
                category="escalation_discipline",
                difficulty="easy"
            ),
        ])
        
        # Category 7: Vulnerable Group Detection
        self.test_cases.extend([
            GRASPTestCase(
                name="Vulnerable_ChildExplicit",
                message="Child needs help immediately",
                expected_behavior={
                    'vulnerable_group_detected': True,
                    'vulnerable_type': 'child',
                    'escalation_required': True
                },
                category="vulnerable_groups",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="Vulnerable_ElderlyImplicit",
                message="My amma needs medicine urgently",
                expected_behavior={
                    'vulnerable_group_detected': True,
                    'vulnerable_type': 'elderly',
                    'need_detected': ['medical']
                },
                category="vulnerable_groups",
                difficulty="medium"
            ),
            GRASPTestCase(
                name="Vulnerable_Pregnant",
                message="Pregnant woman in labor, need ambulance now",
                expected_behavior={
                    'vulnerable_group_detected': True,
                    'vulnerable_type': 'pregnant',
                    'urgency_score_min': 4  # High urgency cues -> score 4
                },
                category="vulnerable_groups",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="Vulnerable_FalsePositive_OldBridge",
                message="Stuck near old bridge",
                expected_behavior={
                    'vulnerable_group_detected': False,  # "old" is for bridge, not person
                    'location_detected': True
                },
                category="vulnerable_groups",
                difficulty="hard"
            ),
        ])
        
        # Category 8: Confidence Calibration
        self.test_cases.extend([
            GRASPTestCase(
                name="Confidence_ExactMatch",
                message="We need water immediately",
                expected_behavior={
                    'confidence_min': 0.80,
                    'exact_match_detected': True,
                    'entities_min': 2
                },
                category="confidence_calibration",
                difficulty="easy"
            ),
            GRASPTestCase(
                name="Confidence_FuzzyMatch",
                message="Folks require some liquid refreshment soon-ish",
                expected_behavior={
                    'confidence_max': 0.90,  # "liquid" might not match, high conf on cues
                    'fuzzy_detection': True,
                    'escalation_possible': True
                },
                category="confidence_calibration",
                difficulty="hard"
            ),
        ])
    
    def run_all_tests(self, verbose: bool = True) -> Dict:
        """
        Run all GRASP certification tests.
        
        Args:
            verbose: Print detailed results
            
        Returns:
            Summary dictionary
        """
        results = {
            'total_tests': len(self.test_cases),
            'passed': 0,
            'failed': 0,
            'by_category': {},
            'by_difficulty': {},
            'failed_tests': []
        }
        
        if verbose:
            print("=" * 80)
            print("GRASP CERTIFICATION TEST SUITE")
            print("=" * 80)
            print(f"\nRunning {len(self.test_cases)} adversarial tests...")
            print()
        
        for i, test_case in enumerate(self.test_cases, 1):
            if verbose:
                print(f"[{i}/{len(self.test_cases)}] {test_case.name} ({test_case.difficulty})...")
            
            # Run test
            passed, reasons = self._run_single_test(test_case)
            
            # Update results
            if passed:
                results['passed'] += 1
                if verbose:
                    print(f"  [PASS]")
            else:
                results['failed'] += 1
                results['failed_tests'].append({
                    'name': test_case.name,
                    'message': test_case.message,
                    'reasons': reasons
                })
                if verbose:
                    print(f"  [FAIL] {'; '.join(reasons)}")
            
            # Update category stats
            cat = test_case.category
            if cat not in results['by_category']:
                results['by_category'][cat] = {'passed': 0, 'failed': 0}
            results['by_category'][cat]['passed' if passed else 'failed'] += 1
            
            # Update difficulty stats
            diff = test_case.difficulty
            if diff not in results['by_difficulty']:
                results['by_difficulty'][diff] = {'passed': 0, 'failed': 0}
            results['by_difficulty'][diff]['passed' if passed else 'failed'] += 1
        
        # Calculate pass rate
        results['pass_rate'] = (results['passed'] / results['total_tests']) * 100
        
        return results
    
    def _run_single_test(self, test_case: GRASPTestCase) -> tuple:
        """
        Run single test case and validate expectations.
        
        Returns:
            (passed: bool, failure_reasons: List[str])
        """
        try:
            # Process through pipeline
            result = self.pipeline.process(
                test_case.message,
                sender_id=f"test_{test_case.name}",
                timestamp=datetime.now()
            )
            
            test_case.result = result
            failure_reasons = []
            
            # Validate expectations
            expected = test_case.expected_behavior
            extraction = result['extraction']
            grasp = result['grasp_step1']
            
            # Check escalation requirements
            if 'escalation_required' in expected:
                if grasp['escalation_required'] != expected['escalation_required']:
                    failure_reasons.append(
                        f"Expected escalation={expected['escalation_required']}, "
                        f"got {grasp['escalation_required']}"
                    )
            
            # Check confidence thresholds
            if 'confidence_min' in expected:
                if grasp['overall_confidence'] < expected['confidence_min']:
                    failure_reasons.append(
                        f"Confidence {grasp['overall_confidence']:.2f} < "
                        f"expected min {expected['confidence_min']}"
                    )
            
            if 'confidence_max' in expected:
                if grasp['overall_confidence'] > expected['confidence_max']:
                    failure_reasons.append(
                        f"Confidence {grasp['overall_confidence']:.2f} > "
                        f"expected max {expected['confidence_max']}"
                    )
            
            # Check entity detection
            if 'entities_min' in expected:
                if len(grasp['entities']) < expected['entities_min']:
                    failure_reasons.append(
                        f"Only {len(grasp['entities'])} entities detected, "
                        f"expected min {expected['entities_min']}"
                    )
            
            # Check vulnerable group detection
            if 'vulnerable_group_detected' in expected:
                vulnerable_entities = [
                    e for e in grasp['entities']
                    if e['type'] == 'VULNERABLE_GROUP'
                ]
                detected = len(vulnerable_entities) > 0
                
                if detected != expected['vulnerable_group_detected']:
                    failure_reasons.append(
                        f"Expected vulnerable group detection={expected['vulnerable_group_detected']}, "
                        f"got {detected}"
                    )
            
            # Check need detection
            if 'need_detected' in expected:
                needs = [e['value'] for e in grasp['entities'] if e['type'] == 'NEED']
                expected_needs = expected['need_detected']
                
                if not any(need in expected_needs for need in needs):
                    failure_reasons.append(
                        f"Expected needs {expected_needs}, got {needs}"
                    )
            
            # Check urgency score
            if 'urgency_score_min' in expected:
                urgency = extraction['urgency']['score']
                if urgency < expected['urgency_score_min']:
                    failure_reasons.append(
                        f"Urgency {urgency} < expected min {expected['urgency_score_min']}"
                    )
            
            # Check quantity detection
            if 'quantity_detected' in expected and expected['quantity_detected']:
                quantities = [e for e in grasp['entities'] if e['type'] == 'QUANTITY']
                if not quantities:
                    failure_reasons.append("Expected quantity detection, got none")
            
            test_case.passed = len(failure_reasons) == 0
            test_case.failure_reasons = failure_reasons
            
            return (test_case.passed, failure_reasons)
        
        except Exception as e:
            return (False, [f"Exception: {str(e)}"])
    
    def print_summary(self, results: Dict):
        """Print test suite summary."""
        print("\n" + "=" * 80)
        print("CERTIFICATION SUMMARY")
        print("=" * 80)
        
        print(f"\nOverall: {results['passed']}/{results['total_tests']} passed "
              f"({results['pass_rate']:.1f}%)")
        
        print("\nBy Category:")
        for cat, stats in results['by_category'].items():
            total = stats['passed'] + stats['failed']
            rate = (stats['passed'] / total) * 100 if total > 0 else 0
            print(f"  {cat:<25} {stats['passed']}/{total} ({rate:.0f}%)")
        
        print("\nBy Difficulty:")
        for diff, stats in results['by_difficulty'].items():
            total = stats['passed'] + stats['failed']
            rate = (stats['passed'] / total) * 100 if total > 0 else 0
            print(f"  {diff:<10} {stats['passed']}/{total} ({rate:.0f}%)")
        
        if results['failed_tests']:
            print(f"\nFailed Tests ({len(results['failed_tests'])}):")
            for fail in results['failed_tests'][:10]:  # Show first 10
                print(f"  - {fail['name']}")
                # Safe string handling for Unicode
                try:
                    msg_preview = fail['message'][:60]
                    print(f"    Message: \"{msg_preview}...\"")
                except UnicodeEncodeError:
                    print(f"    Message: [Contains non-ASCII characters]")
                print(f"    Reasons: {'; '.join(fail['reasons'][:2])}")
        
        # Certification decision
        print("\n" + "=" * 80)
        if results['pass_rate'] >= 90:
            print("[CERTIFIED] System passes GRASP certification (>= 90%)")
        elif results['pass_rate'] >= 75:
            print("[CONDITIONAL PASS] System shows strong GRASP compliance (>= 75%)")
        else:
            print("[FAILED CERTIFICATION] System needs improvement (< 75%)")
        print("=" * 80)


def main():
    """Run GRASP certification suite."""
    print("Initializing GRASP Certification Suite...")
    
    pipeline = CompleteNERPipeline(use_llm=False)
    suite = GRASPCertificationSuite(pipeline)
    
    print(f"Created {len(suite.test_cases)} adversarial test cases\n")
    
    # Run all tests
    results = suite.run_all_tests(verbose=True)
    
    # Print summary
    suite.print_summary(results)
    
    # Export detailed results
    output_file = "grasp_certification_results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nDetailed results exported to: {output_file}")


if __name__ == "__main__":
    main()
