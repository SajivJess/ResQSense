"""
Agent Orchestrator - Coordinates All Agents

Purpose:
- Orchestrate the multi-agent workflow
- Route data between agents
- Ensure Rule Gatekeeper validates all outputs
- Match needs to live resources

Flow:
1. Rule Gatekeeper pre-validation
2. Semantic Agent → candidates
3. Location Agent → resolved location (if landmarks)
4. Decision Agent → function calls → YOUR code executes
5. Advisory Agent → context enrichment (optional)
6. Rule Gatekeeper post-validation
7. Resource Matching Agent → live resource assignment
8. Explanation Agent → narrative
"""

import os
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime

from .rule_gatekeeper import RuleGatekeeper, GatekeeperOutput
from .semantic_agent import SemanticAgent, SemanticOutput
from .location_agent import LocationAgent, LocationResult
from .decision_agent import DecisionAgent, DecisionOutput
from .advisory_agent import AdvisoryAgent, AdvisoryOutput
from .explanation_agent import ExplanationAgent, ExplanationOutput
from .resource_matching_agent import ResourceMatchingAgent, ResourceMatchingOutput
from .poi_analysis_agent import POIAnalysisAgent, POIAnalysisResult
from .news_grounding_agent import NewsGroundingAgent, NewsGroundingResult


@dataclass
class OrchestratorConfig:
    """Configuration for the orchestrator."""
    use_location_grounding: bool = True
    use_advisory_agent: bool = True
    use_explanation_agent: bool = True
    use_resource_matching: bool = True
    max_urgency_without_life_threat: int = 70
    min_confidence_threshold: float = 0.3


@dataclass
class AgentTrace:
    """Trace of what each agent did."""
    agent_name: str
    input_summary: str
    output_summary: str
    duration_ms: float = 0.0
    error: Optional[str] = None


@dataclass  
class OrchestratorOutput:
    """Complete output from the orchestrator."""
    # Final validated outputs
    need: str
    secondary_needs: List[str]
    quantity: str
    location: str
    urgency: int
    urgency_breakdown: Dict[str, float]
    confidence: float
    
    # Escalation
    escalation_level: str
    escalation_reason: str
    
    # Explanations
    dispatcher_summary: str
    full_explanation: str
    uncertainty_notes: List[str]
    
    # Context enrichment
    similar_incidents: List[Dict]
    suggested_checks: List[str]
    
    # Resource matching
    matched_resources: List[Dict]
    resource_summary: str
    assignment_recommendations: List[str]
    
    # Validation
    blocked_inferences: List[str]
    warnings: List[str]
    
    # Tracing
    agent_traces: List[AgentTrace]
    
    # Raw outputs (for debugging)
    raw_semantic: Optional[Dict] = None
    raw_decision: Optional[Dict] = None
    raw_location: Optional[Dict] = None
    raw_poi: Optional[Dict] = None
    raw_news: Optional[Dict] = None


class AgentOrchestrator:
    """
    Orchestrates the multi-agent workflow.
    
    This is the main entry point for the multi-agent system.
    It coordinates all agents and ensures proper data flow.
    """
    
    def __init__(self,
                 api_key: Optional[str] = None,
                 config: Optional[OrchestratorConfig] = None):
        """
        Initialize the orchestrator.
        
        Args:
            api_key: Gemini API key (uses GEMINI_API_KEY env var if not provided)
            config: Orchestrator configuration
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.config = config or OrchestratorConfig()
        
        # Initialize agents
        self.rule_gatekeeper = RuleGatekeeper(
            max_urgency_without_life_threat=self.config.max_urgency_without_life_threat,
            min_confidence_threshold=self.config.min_confidence_threshold
        )
        
        # LLM agents (require API key)
        self.semantic_agent = None
        self.decision_agent = None
        self.location_agent = None
        self.explanation_agent = None
        
        if self.api_key:
            self.semantic_agent = SemanticAgent(api_key=self.api_key)
            self.decision_agent = DecisionAgent(api_key=self.api_key)
            
            if self.config.use_location_grounding:
                self.location_agent = LocationAgent(api_key=self.api_key)
            
            if self.config.use_explanation_agent:
                self.explanation_agent = ExplanationAgent(api_key=self.api_key)
        
        # Advisory agent (uses Gemini for embeddings)
        if self.config.use_advisory_agent:
            self.advisory_agent = AdvisoryAgent(api_key=self.api_key, use_in_memory=True)
            self.advisory_agent.seed_sample_data()  # Seed with samples for demo
        else:
            self.advisory_agent = None
        
        # Resource matching agent (no LLM required)
        if self.config.use_resource_matching:
            self.resource_agent = ResourceMatchingAgent()
        else:
            self.resource_agent = None
        
        # POI Analysis Agent (for temple/landmark prediction)
        self.poi_agent = POIAnalysisAgent(api_key=self.api_key)
        
        # News Grounding Agent (for real-time context)
        self.news_agent = NewsGroundingAgent(api_key=self.api_key)
    
    def process(self, 
                text: str,
                sender_id: Optional[str] = None,
                timestamp: Optional[datetime] = None,
                lat_lng: Optional[Tuple[float, float]] = None) -> OrchestratorOutput:
        """
        Process a message through all agents.
        
        Args:
            text: Input emergency message
            sender_id: Optional sender identifier
            timestamp: Optional message timestamp
            lat_lng: Optional coordinates for resource matching
            
        Returns:
            OrchestratorOutput with complete results
        """
        traces = []
        start_time = datetime.now()
        
        # ==========================================
        # Stage 1: Semantic Extraction
        # ==========================================
        semantic_output = None
        use_fallback = False
        
        if self.semantic_agent:
            try:
                t0 = datetime.now()
                semantic_output = self.semantic_agent.extract(text)
                semantic_dict = self.semantic_agent.to_dict(semantic_output)
                
                # Check if LLM returned empty results (API quota issue)
                if len(semantic_output.candidate_needs) == 0:
                    use_fallback = True
                    traces.append(AgentTrace(
                        agent_name="SemanticAgent",
                        input_summary=text[:50] + "...",
                        output_summary="Empty results, falling back to rules",
                        duration_ms=(datetime.now() - t0).total_seconds() * 1000
                    ))
                else:
                    traces.append(AgentTrace(
                        agent_name="SemanticAgent",
                        input_summary=text[:50] + "...",
                        output_summary=f"{len(semantic_output.candidate_needs)} needs, {len(semantic_output.urgency_cues)} cues",
                        duration_ms=(datetime.now() - t0).total_seconds() * 1000
                    ))
            except Exception as e:
                use_fallback = True
                traces.append(AgentTrace(
                    agent_name="SemanticAgent",
                    input_summary=text[:50] + "...",
                    output_summary="Error, falling back to rules",
                    error=str(e)
                ))
                semantic_dict = {}
        else:
            use_fallback = True
        
        # Use rule-based fallback if needed
        if use_fallback:
            semantic_dict = self._rule_based_extraction(text)
            traces.append(AgentTrace(
                agent_name="RuleBasedFallback",
                input_summary=text[:50] + "...",
                output_summary=f"Rule-based: {len(semantic_dict.get('candidate_needs', []))} needs found"
            ))
        
        # ==========================================
        # Stage 2: Location Grounding & Context
        # ==========================================
        location_result = None
        poi_result = None
        news_result = None
        resolved_lat_lng = lat_lng
        
        # 2a. Location Grounding
        if self.location_agent and semantic_dict.get('candidate_locations'):
            locations = semantic_dict['candidate_locations']
            if locations:
                first_loc = locations[0]
                raw_loc = first_loc.get('value', first_loc) if isinstance(first_loc, dict) else str(first_loc)
                
                if self.location_agent.should_trigger(raw_loc):
                    try:
                        t0 = datetime.now()
                        location_result = self.location_agent.resolve(raw_loc, text)
                        traces.append(AgentTrace(
                            agent_name="LocationAgent",
                            input_summary=raw_loc,
                            output_summary=f"→ {location_result.resolved_area} (conf: {location_result.confidence})",
                            duration_ms=(datetime.now() - t0).total_seconds() * 1000
                        ))
                    except Exception as e:
                        traces.append(AgentTrace(
                            agent_name="LocationAgent",
                            input_summary=raw_loc,
                            output_summary="Error",
                            error=str(e)
                        ))
        
        # Determine best location for context
        current_loc = "unknown"
        if location_result and location_result.confidence > 0.5:
            current_loc = location_result.resolved_area
        elif semantic_dict.get('candidate_locations'):
            # Fallback to extracted location
            locs = semantic_dict['candidate_locations']
            current_loc = locs[0].get('value') if isinstance(locs[0], dict) else str(locs[0])
            
        # 2b. News Grounding (Real-time Context)
        if self.news_agent and current_loc != "unknown":
            try:
                t0 = datetime.now()
                # Determine context from needs
                needs = [n.get('value') if isinstance(n, dict) else n for n in semantic_dict.get('candidate_needs', [])]
                context = f"Needs: {', '.join(needs)}" if needs else "Emergency"
                
                news_result = self.news_agent.ground(current_loc, "flood", context)
                traces.append(AgentTrace(
                    agent_name="NewsGroundingAgent",
                    input_summary=current_loc,
                    output_summary=f"Boost: +{news_result.urgency_boost}, Active: {news_result.is_active_emergency_zone}",
                    duration_ms=(datetime.now() - t0).total_seconds() * 1000
                ))
            except Exception as e:
                traces.append(AgentTrace(
                    agent_name="NewsGroundingAgent",
                    input_summary=current_loc,
                    output_summary="Error",
                    error=str(e)
                ))

        # 2c. POI Analysis (if landmark detected)
        landmark_detected = any(l.get('type') == 'landmark' for l in semantic_dict.get('candidate_locations', []) if isinstance(l, dict))
        if self.poi_agent and landmark_detected and current_loc != "unknown":
             try:
                t0 = datetime.now()
                # Find the landmark phrase
                query = text
                for l in semantic_dict.get('candidate_locations', []):
                    if isinstance(l, dict) and l.get('type') == 'landmark':
                        query = l.get('value')
                        break
                
                poi_result = self.poi_agent.analyze(query, current_loc, text)
                traces.append(AgentTrace(
                    agent_name="POIAnalysisAgent",
                    input_summary=query,
                    output_summary=f"Found {len(poi_result.predictions)} POIs",
                    duration_ms=(datetime.now() - t0).total_seconds() * 1000
                ))
             except Exception as e:
                traces.append(AgentTrace(
                    agent_name="POIAnalysisAgent",
                    input_summary=current_loc,
                    output_summary="Error",
                    error=str(e)
                ))
        
        # ==========================================
        # Stage 3: Decision Agent (Function Calling)
        # ==========================================
        decision_output = None
        if self.decision_agent:
            try:
                t0 = datetime.now()
                # Inject news context into decision
                context_enrichment = ""
                if news_result:
                    context_enrichment = f"\nREAL-TIME CONTEXT: {news_result.recommendation}\nWeather: {news_result.weather_context}"
                
                decision_output = self.decision_agent.decide(semantic_dict, text + context_enrichment)
                
                # Check if LLM returned 'unknown' (API quota issue), fallback to rule-based
                if decision_output.final_need == 'unknown' and semantic_dict.get('candidate_needs'):
                    decision_dict = self._default_decision(semantic_dict, text)
                    traces.append(AgentTrace(
                        agent_name="DecisionAgent",
                        input_summary=f"{len(decision_output.function_calls)} function calls",
                        output_summary=f"LLM returned unknown, falling back to rules: {decision_dict.get('final_need')}",
                        duration_ms=(datetime.now() - t0).total_seconds() * 1000
                    ))
                else:
                    decision_dict = {
                        'final_need': decision_output.final_need,
                        'secondary_needs': decision_output.secondary_needs,
                        'final_quantity': decision_output.final_quantity,
                        'final_location': decision_output.final_location,
                        'final_urgency': decision_output.final_urgency,
                        'urgency_breakdown': decision_output.urgency_breakdown or {},
                        'escalation_level': decision_output.escalation_level,
                        'escalation_reason': decision_output.escalation_reason,
                        'confidence': decision_output.confidence
                    }
                    traces.append(AgentTrace(
                        agent_name="DecisionAgent",
                        input_summary=f"{len(decision_output.function_calls)} function calls",
                        output_summary=f"Need: {decision_output.final_need} + {len(decision_output.secondary_needs)} others, Urgency: {decision_output.final_urgency}",
                        duration_ms=(datetime.now() - t0).total_seconds() * 1000
                    ))
            except Exception as e:
                traces.append(AgentTrace(
                    agent_name="DecisionAgent",
                    input_summary="semantic output",
                    output_summary="Error, falling back to rules",
                    error=str(e)
                ))
                decision_dict = self._default_decision(semantic_dict, text)
        else:
            decision_dict = self._default_decision(semantic_dict, text)
            traces.append(AgentTrace(
                agent_name="RuleBasedDecision",
                input_summary="No LLM",
                output_summary=f"Rule-based: Need={decision_dict.get('final_need')}, Urgency={decision_dict.get('final_urgency')}"
            ))
        
        # Override location if grounded
        if location_result and location_result.confidence > 0.5:
            decision_dict['final_location'] = location_result.resolved_area
        
        # Apply News-based Urgency Boost
        if news_result:
            base_urgency = decision_dict.get('final_urgency', 50)
            boosted_urgency = min(100, base_urgency + news_result.urgency_boost)
            decision_dict['final_urgency'] = boosted_urgency
            if news_result.urgency_boost > 0:
                current_reason = decision_dict.get('escalation_reason', '')
                decision_dict['escalation_reason'] = f"{current_reason}; News: +{news_result.urgency_boost} ({news_result.recommendation})".strip('; ')
                if boosted_urgency > 75:
                    decision_dict['escalation_level'] = 'high'
        
        # ==========================================
        # Stage 4: Rule Gatekeeper Validation
        # ==========================================
        t0 = datetime.now()
        gatekeeper_output = self.rule_gatekeeper.enforce_all_rules(
            extraction={
                'need': decision_dict.get('final_need', 'unknown'),
                'secondary_needs': decision_dict.get('secondary_needs', []),
                'quantity': decision_dict.get('final_quantity', 'unknown'),
                'location': decision_dict.get('final_location', 'unknown'),
                'urgency': decision_dict.get('final_urgency', 50),
                'confidence': decision_dict.get('confidence', 0.5)
            },
            original_text=text
        )
        traces.append(AgentTrace(
            agent_name="RuleGatekeeper",
            input_summary="Decision output",
            output_summary=f"Blocked: {len(gatekeeper_output.blocked_inferences)}, Warnings: {len(gatekeeper_output.warnings)}",
            duration_ms=(datetime.now() - t0).total_seconds() * 1000
        ))
        
        # ==========================================
        # Stage 5: Advisory Agent (Optional)
        # ==========================================
        advisory_output = None
        if self.advisory_agent:
            try:
                t0 = datetime.now()
                advisory_output = self.advisory_agent.advise(text, semantic_dict)
                traces.append(AgentTrace(
                    agent_name="AdvisoryAgent",
                    input_summary=text[:30] + "...",
                    output_summary=f"{len(advisory_output.similar_incidents)} similar incidents",
                    duration_ms=(datetime.now() - t0).total_seconds() * 1000
                ))
            except Exception as e:
                traces.append(AgentTrace(
                    agent_name="AdvisoryAgent",
                    input_summary=text[:30] + "...",
                    output_summary="Error",
                    error=str(e)
                ))
        
        # ==========================================
        # Stage 6: Resource Matching
        # ==========================================
        resource_output = None
        if self.resource_agent:
            try:
                t0 = datetime.now()
                
                # Combine needs for matching
                all_needs = [gatekeeper_output.need] + gatekeeper_output.secondary_needs
                all_needs = [n for n in all_needs if n != "unknown"]
                
                resource_output = self.resource_agent.match_resources(
                    needs=all_needs,
                    location=gatekeeper_output.location,
                    lat_lng=resolved_lat_lng,
                    quantity=self._parse_quantity(gatekeeper_output.quantity)
                )
                traces.append(AgentTrace(
                    agent_name="ResourceMatchingAgent",
                    input_summary=f"{all_needs} at {gatekeeper_output.location}",
                    output_summary=f"{resource_output.total_available} resources, {resource_output.coverage_status}",
                    duration_ms=(datetime.now() - t0).total_seconds() * 1000
                ))
            except Exception as e:
                traces.append(AgentTrace(
                    agent_name="ResourceMatchingAgent",
                    input_summary=f"{gatekeeper_output.need}",
                    output_summary="Error",
                    error=str(e)
                ))
        
        # ==========================================
        # Stage 7: Explanation Agent (Optional)
        # ==========================================
        explanation_output = None
        if self.explanation_agent:
            try:
                t0 = datetime.now()
                function_calls = []
                if decision_output:
                    function_calls = [asdict(fc) for fc in decision_output.function_calls]
                
                # Add context to explanation
                context_info = {}
                if news_result:
                    context_info['news'] = news_result.recommendation
                if poi_result:
                    context_info['poi'] = f"Potential locations: {', '.join([p.poi_name for p in poi_result.predictions[:3]])}"
                
                explanation_output = self.explanation_agent.explain(
                    decision_dict, text + f"\nContext: {str(context_info)}", function_calls
                )
                traces.append(AgentTrace(
                    agent_name="ExplanationAgent",
                    input_summary="Decision output",
                    output_summary=explanation_output.dispatcher_summary[:50] + "...",
                    duration_ms=(datetime.now() - t0).total_seconds() * 1000
                ))
            except Exception as e:
                traces.append(AgentTrace(
                    agent_name="ExplanationAgent",
                    input_summary="Decision output",
                    output_summary="Error",
                    error=str(e)
                ))
        
        # ==========================================
        # Build Final Output
        # ==========================================
        return OrchestratorOutput(
            # Final validated outputs
            need=gatekeeper_output.need,
            secondary_needs=gatekeeper_output.secondary_needs,
            quantity=gatekeeper_output.quantity,
            location=gatekeeper_output.location,
            urgency=gatekeeper_output.urgency,
            urgency_breakdown=decision_dict.get('urgency_breakdown', {}),
            confidence=gatekeeper_output.confidence,
            
            # Escalation
            escalation_level=decision_dict.get('escalation_level', 'none'),
            escalation_reason=decision_dict.get('escalation_reason', ''),
            
            # Explanations
            dispatcher_summary=explanation_output.dispatcher_summary if explanation_output else f"{gatekeeper_output.need.upper()} - Urgency {gatekeeper_output.urgency}/100",
            full_explanation=explanation_output.full_narrative if explanation_output else "",
            uncertainty_notes=explanation_output.uncertainty_notes if explanation_output else [],
            
            # Context enrichment
            similar_incidents=[asdict(s) for s in advisory_output.similar_incidents] if advisory_output else [],
            suggested_checks=advisory_output.suggested_checks if advisory_output else [],
            
            # Resource matching
            matched_resources=self.resource_agent.to_dict(resource_output)['matched_resources'] if resource_output else [],
            resource_summary=resource_output.dispatcher_summary if resource_output else "No resources matched",
            assignment_recommendations=resource_output.assignment_recommendations if resource_output else [],
            
            # Validation
            blocked_inferences=gatekeeper_output.blocked_inferences,
            warnings=gatekeeper_output.warnings,
            
            # Tracing
            agent_traces=traces,
            
            # Raw outputs
            raw_semantic=semantic_dict,
            raw_decision=decision_dict,
            raw_location=self.location_agent.to_dict(location_result) if location_result else None,
            raw_poi=self.poi_agent.to_dict(poi_result) if poi_result else None,
            raw_news=self.news_agent.to_dict(news_result) if news_result else None
        )
    
    def _parse_quantity(self, quantity_str: str) -> int:
        """Parse quantity string to integer."""
        import re
        # Extract numbers
        numbers = re.findall(r'\d+', quantity_str)
        if numbers:
            return int(numbers[0])
        # Common word mappings
        mappings = {'family': 4, 'couple': 2, 'group': 5, 'several': 5}
        for word, val in mappings.items():
            if word in quantity_str.lower():
                return val
        return 1
    
    def _rule_based_extraction(self, text: str) -> Dict:
        """Fallback rule-based extraction when no LLM available."""
        import re
        text_lower = text.lower()
        
        # ==========================================
        # NEED EXTRACTION (priority-ordered)
        # ==========================================
        needs = []
        
        # High-priority needs first (rescue > medical > shelter > food/water)
        # Expanded rescue keywords to handle typos and variations
        rescue_keywords = [
            'rescue', 'stuck', 'trapped', 'stranded', 'drowning', 'sinking', 
            'blocked', 'cut off', 'surrounded', 'help', 'save', 
            'stuk', 'stuked', 'standard'  # Common typos
        ]
        
        # Check for regex patterns for "stuck" approximations
        stuck_pattern = r'\b(st[ua]ck|stuk(?:ed)?|blok(?:ed)?|block(?:ed)?)\b'
        
        if any(w in text_lower for w in rescue_keywords) or re.search(stuck_pattern, text_lower):
            needs.append({'value': 'rescue', 'confidence': 0.9})
            
        if any(w in text_lower for w in ['medical', 'doctor', 'hospital', 'injured', 'sick', 'medicine', 'ambulance']):
            needs.append({'value': 'medical', 'confidence': 0.85})
        if any(w in text_lower for w in ['shelter', 'roof', 'homeless', 'evacuate', 'evacuation']):
            needs.append({'value': 'shelter', 'confidence': 0.8})
        if any(w in text_lower for w in ['food', 'hungry', 'eat', 'starving']):
            needs.append({'value': 'food', 'confidence': 0.7})
        if any(w in text_lower for w in ['water', 'drink', 'thirsty']) and 'flood' not in text_lower:
            # Only add water if not talking about flood water
            needs.append({'value': 'water', 'confidence': 0.7})
        if any(w in text_lower for w in ['boat', 'raft']):
            needs.append({'value': 'boat', 'confidence': 0.85})
        
        # ==========================================
        # LOCATION EXTRACTION
        # ==========================================
        locations = []
        
        # Pattern 1: "in <Place>" - captures Indian place names
        in_pattern = r'\bin\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        in_matches = re.findall(in_pattern, text)
        for match in in_matches:
            if match.lower() not in ['flood', 'water', 'house', 'home', 'need']:
                locations.append({'value': match, 'confidence': 0.75, 'type': 'area'})
        
        # Pattern 2: "at <Place>"
        at_pattern = r'\bat\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        at_matches = re.findall(at_pattern, text)
        for match in at_matches:
            if match.lower() not in ['home', 'house']:
                locations.append({'value': match, 'confidence': 0.7, 'type': 'area'})
        
        # Pattern 3: "near <landmark>" - triggers POI analysis
        near_pattern = r'\bnear\s+(?:the\s+)?([a-z]+(?:\s+[a-z]+)*)'
        near_matches = re.findall(near_pattern, text_lower)
        for match in near_matches:
            locations.append({'value': f'near {match}', 'confidence': 0.6, 'type': 'landmark'})
        
        # Custom Landmark Mappings
        landmark_map = {
            'vr mall': 'Anna Nagar',
            'phoenix mall': 'Velachery',
            'central station': 'Central',
            'marina beach': 'Marina',
            'iit': 'IIT Madras'
        }
        for landmark, area in landmark_map.items():
            if landmark in text_lower:
                locations.append({'value': area, 'confidence': 0.9, 'type': 'area'})
        
        # Pattern 4: Common Tamil Nadu places (direct mention)
        tn_places = ['chennai', 'thandalam', 'velachery', 'tambaram', 'adyar', 'mylapore', 
                     'kodambakkam', 't nagar', 'anna nagar', 'porur', 'sholinganallur',
                     'perungudi', 'kelambakkam', 'madipakkam', 'chromepet', 'pallavaram']
        for place in tn_places:
            if place in text_lower:
                # Capitalize properly
                proper_name = place.title().replace('T Nagar', 'T. Nagar')
                locations.append({'value': proper_name, 'confidence': 0.85, 'type': 'area'})
        
        # ==========================================
        # QUANTITY EXTRACTION (number of people)
        # ==========================================
        quantities = []
        
        # Pattern: digits + people/persons/members
        qty_pattern = r'(\d+)\s*(?:people|persons|members|ppl|of\s+us|family)'
        qty_matches = re.findall(qty_pattern, text_lower)
        for match in qty_matches:
            quantities.append({'value': int(match), 'confidence': 0.9})
        
        # Pattern: "family of X"
        family_pattern = r'family\s+of\s+(\d+)'
        family_matches = re.findall(family_pattern, text_lower)
        for match in family_matches:
            quantities.append({'value': int(match), 'confidence': 0.85})
        
        # Word-based quantities
        word_quantities = {
            'alone': 1, 'single': 1, 'myself': 1,
            'couple': 2, 'two': 2, 'both': 2,
            'three': 3, 'four': 4, 'five': 5,
            'family': 4, 'many': 10, 'several': 5
        }
        for word, count in word_quantities.items():
            if word in text_lower:
                quantities.append({'value': count, 'confidence': 0.7})
        
        # ==========================================
        # URGENCY CUES
        # ==========================================
        urgency_cues = []
        high_urgency = ['dying', 'drowning', 'critical', 'emergency', 'life threatening', 'urgent']
        medium_urgency = ['help', 'please', 'immediately', 'quickly', 'asap', 'fast']
        
        for cue in high_urgency:
            if cue in text_lower:
                urgency_cues.append({'cue': cue, 'weight': 'high'})
        for cue in medium_urgency:
            if cue in text_lower:
                urgency_cues.append({'cue': cue, 'weight': 'medium'})
        
        # ==========================================
        # VULNERABLE GROUPS
        # ==========================================
        vulnerable = []
        vulnerable_map = {
            'child': 'children', 'children': 'children', 'kids': 'children', 'baby': 'infant',
            'infant': 'infant', 'elderly': 'elderly', 'old': 'elderly', 'senior': 'elderly',
            'pregnant': 'pregnant', 'disabled': 'disabled', 'wheelchair': 'disabled'
        }
        for keyword, group in vulnerable_map.items():
            if keyword in text_lower and group not in vulnerable:
                vulnerable.append(group)
        
        return {
            'candidate_needs': needs,
            'candidate_quantities': quantities,
            'candidate_locations': locations,
            'urgency_cues': urgency_cues,
            'vulnerable_groups': vulnerable,
            'overall_confidence': 0.7 if locations else 0.6
        }
    
    def _default_decision(self, semantic_dict: Dict, text: str) -> Dict:
        """Default decision when no LLM available."""
        needs = semantic_dict.get('candidate_needs', [])
        primary_need = 'unknown'
        if needs:
            first = needs[0]
            primary_need = first.get('value', first) if isinstance(first, dict) else str(first)
        
        # Extract location from semantic_dict
        locations = semantic_dict.get('candidate_locations', [])
        primary_location = 'unknown'
        if locations:
            first_loc = locations[0]
            primary_location = first_loc.get('value', first_loc) if isinstance(first_loc, dict) else str(first_loc)
        
        # Extract quantity from semantic_dict
        quantities = semantic_dict.get('candidate_quantities', [])
        primary_quantity = 'unknown'
        if quantities:
            first_qty = quantities[0]
            qty_val = first_qty.get('value', first_qty) if isinstance(first_qty, dict) else first_qty
            primary_quantity = f"{qty_val} people"
        
        # Compute urgency via gatekeeper
        urgency = self.rule_gatekeeper.compute_urgency(text)
        
        # Boost urgency based on vulnerable groups
        vulnerable = semantic_dict.get('vulnerable_groups', [])
        if vulnerable:
            urgency = min(100, urgency + 10 * len(vulnerable))
        
        # Boost urgency for high-urgency cues
        urgency_cues = semantic_dict.get('urgency_cues', [])
        cue_reasons = []
        for cue in urgency_cues:
            if isinstance(cue, dict):
                weight = cue.get('weight')
                text_cue = cue.get('cue', '')
                if weight == 'high':
                    urgency = min(100, urgency + 15)
                    cue_reasons.append(f"High urgency cue '{text_cue}'")
                elif weight == 'medium':
                    urgency = min(100, urgency + 5)
                    cue_reasons.append(f"Urgency cue '{text_cue}'")
        
        # Build explanation
        reasons = []
        if vulnerable:
            reasons.append(f"Vulnerable groups detected: {', '.join(vulnerable)}")
        if cue_reasons:
            reasons.extend(cue_reasons)
        
        reasoning_str = "; ".join(reasons) if reasons else "Routine incident based on available keywords"

        return {
            'final_need': primary_need,
            'secondary_needs': [],
            'final_quantity': primary_quantity,
            'final_location': primary_location,
            'final_urgency': urgency,
            'urgency_breakdown': {'total': urgency, 'reason': 'rule_based'},
            'escalation_level': 'high' if urgency >= 75 else ('medium' if urgency >= 50 else 'low'),
            'escalation_reason': reasoning_str if urgency >= 50 else '',
            'reasoning': reasoning_str,
            'confidence': 0.7 if locations else 0.5
        }
    
    def to_dict(self, output: OrchestratorOutput) -> Dict:
        """Convert output to dict for JSON serialization."""
        return {
            'need': output.need,
            'secondary_needs': output.secondary_needs,
            'quantity': output.quantity,
            'location': output.location,
            'urgency': output.urgency,
            'urgency_breakdown': output.urgency_breakdown,
            'confidence': output.confidence,
            'escalation_level': output.escalation_level,
            'escalation_reason': output.escalation_reason,
            'dispatcher_summary': output.dispatcher_summary,
            'full_explanation': output.full_explanation,
            'uncertainty_notes': output.uncertainty_notes,
            'similar_incidents': output.similar_incidents,
            'suggested_checks': output.suggested_checks,
            'matched_resources': output.matched_resources,
            'resource_summary': output.resource_summary,
            'assignment_recommendations': output.assignment_recommendations,
            'blocked_inferences': output.blocked_inferences,
            'warnings': output.warnings,
            'agent_traces': [asdict(t) for t in output.agent_traces],
            
            # Raw outputs
            'raw_semantic': output.raw_semantic,
            'raw_decision': output.raw_decision,
            'raw_location': output.raw_location,
            'raw_poi': output.raw_poi,
            'raw_news': output.raw_news
        }


# Demo
if __name__ == "__main__":
    print("=" * 70)
    print("AGENT ORCHESTRATOR DEMONSTRATION")
    print("=" * 70)
    
    api_key = os.getenv("GEMINI_API_KEY")
    
    # Create orchestrator
    orchestrator = AgentOrchestrator(api_key=api_key)
    
    tests = [
        "Family of 5 trapped at Tambaram Railway Station. Need rescue urgently!",
        "Elderly couple need water near IIT Madras. Running out.",
        "Child sick at school in Velachery. Need medical help immediately!",
    ]
    
    for text in tests:
        print(f"\n{'='*70}")
        print(f"Input: \"{text}\"")
        print("="*70)
        
        result = orchestrator.process(text)
        
        print(f"\n📋 EXTRACTION:")
        print(f"  Need: {result.need}")
        print(f"  Quantity: {result.quantity}")
        print(f"  Location: {result.location}")
        print(f"  Urgency: {result.urgency}/100")
        print(f"  Escalation: {result.escalation_level}")
        
        print(f"\n📍 RESOURCES:")
        print(result.resource_summary)
        
        if result.assignment_recommendations:
            print(f"\n📋 RECOMMENDATIONS:")
            for rec in result.assignment_recommendations:
                print(f"   {rec}")
        
        print(f"\n💬 Dispatcher Summary: {result.dispatcher_summary}")
        
        if result.blocked_inferences:
            print(f"\n⚠️ Blocked: {result.blocked_inferences}")
        if result.warnings:
            print(f"⚠️ Warnings: {result.warnings}")
        
        print(f"\n🔍 Agent Traces:")
        for trace in result.agent_traces:
            status = "✓" if not trace.error else "✗"
            print(f"  {status} {trace.agent_name}: {trace.output_summary}")
