"""
Location Agent - Gemini with Google Maps Grounding

Purpose:
- Resolve landmark references to actual locations
- Use Google Maps Grounding for POI resolution
- Only triggered when landmarks detected

Allowed:
- Resolve POIs (Point of Interest)
- Map landmarks to areas
- Return bounding boxes/area names

Forbidden:
- Guess GPS coordinates
- Invent locations
- Assign confidence > 0.85 without explicit location
"""

import os
import json
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import google.generativeai as genai
from google.generativeai import types


@dataclass
class LocationResult:
    """Result of location grounding."""
    raw_location: str
    resolved_area: str
    location_type: str  # landmark, poi, address, area, unknown
    poi_name: Optional[str]
    confidence: float
    maps_uri: Optional[str]
    requires_verification: bool


class LocationAgent:
    """
    Gemini + Google Maps Grounding for location resolution.
    
    This agent is triggered ONLY when landmark phrases are detected
    (e.g., "near school", "close to mall", "opposite temple").
    
    Uses Gemini's native Maps Grounding tool.
    """
    
    # Landmark trigger patterns
    LANDMARK_PATTERNS = [
        "near ", "close to ", "opposite ", "behind ", "in front of ",
        "next to ", "beside ", "at ", "around ", "by the ",
        "school", "college", "hospital", "station", "temple",
        "church", "mosque", "mall", "market", "bridge",
        "park", "ground", "stadium", "theater", "cinema",
        "bus stop", "railway", "metro", "airport"
    ]
    
    SYSTEM_PROMPT = """You are a location grounding agent for emergency response.

YOUR ROLE:
- Resolve landmark references to actual locations
- Use Maps data to identify POIs
- Provide area names and confidence scores

RULES:
1. Only provide locations you can verify via Maps
2. If location is vague, mark confidence < 0.5
3. Never invent GPS coordinates
4. If unsure, set requires_verification to true

OUTPUT FORMAT (JSON):
{
    "resolved_area": "area name",
    "location_type": "landmark|poi|address|area|unknown",
    "poi_name": "specific place name if applicable",
    "confidence": 0.8,
    "requires_verification": false
}
"""

    def __init__(self, 
                 api_key: Optional[str] = None,
                 model_name: str = "gemini-2.5-flash",
                 default_lat_lng: Optional[tuple] = None):
        """
        Initialize the Location Agent.
        
        Args:
            api_key: Gemini API key
            model_name: Model to use (must support Maps grounding)
            default_lat_lng: Default (lat, lng) for location context
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required")
        
        genai.configure(api_key=self.api_key)
        self.model_name = model_name
        
        # Default to Chennai, India (common disaster response area)
        self.default_lat_lng = default_lat_lng or (13.0827, 80.2707)
    
    def should_trigger(self, text: str) -> bool:
        """
        Check if location grounding should be triggered.
        
        Args:
            text: Input text
            
        Returns:
            True if landmark patterns detected
        """
        text_lower = text.lower()
        return any(pattern in text_lower for pattern in self.LANDMARK_PATTERNS)
    
    def resolve(self, 
                raw_location: str,
                context_text: Optional[str] = None,
                lat_lng: Optional[tuple] = None) -> LocationResult:
        """
        Resolve a location using Maps Grounding.
        
        Args:
            raw_location: The raw location text to resolve
            context_text: Additional context from the message
            lat_lng: Optional (lat, lng) for location context
            
        Returns:
            LocationResult with resolved location
        """
        # Use provided or default lat/lng
        location_context = lat_lng or self.default_lat_lng
        
        prompt = f"""{self.SYSTEM_PROMPT}

Location to resolve: "{raw_location}"
{f'Additional context: "{context_text}"' if context_text else ''}

Resolve this location using Maps data and provide JSON output.
"""
        
        try:
            # Configure with Maps Grounding
            model = genai.GenerativeModel(self.model_name, tools=[{"google_maps": {}}])
            response = model.generate_content(
                prompt,
                generation_config={"temperature": 0.1}
            )
            
            # Parse response
            result = self._parse_response(response, raw_location)
            return result
            
        except Exception as e:
            # Return unresolved result on error
            return LocationResult(
                raw_location=raw_location,
                resolved_area=raw_location,
                location_type="unknown",
                poi_name=None,
                confidence=0.3,
                maps_uri=None,
                requires_verification=True
            )
    
    def resolve_from_semantic(self, 
                               semantic_locations: List[Dict]) -> List[LocationResult]:
        """
        Resolve locations from semantic agent output.
        
        Args:
            semantic_locations: List of location candidates from SemanticAgent
            
        Returns:
            List of LocationResult
        """
        results = []
        for loc in semantic_locations:
            if isinstance(loc, dict):
                raw = loc.get('value', '')
            else:
                raw = str(loc)
            
            if raw and self.should_trigger(raw):
                result = self.resolve(raw)
                results.append(result)
            else:
                # No grounding needed - pass through
                results.append(LocationResult(
                    raw_location=raw,
                    resolved_area=raw,
                    location_type="area" if raw else "unknown",
                    poi_name=None,
                    confidence=0.7 if raw else 0.0,
                    maps_uri=None,
                    requires_verification=False
                ))
        
        return results
    
    def _parse_response(self, response, raw_location: str) -> LocationResult:
        """Parse the Gemini response with Maps grounding."""
        maps_uri = None
        poi_name = None
        
        # Check for grounding metadata (Maps Grounding returns this)
        if response.candidates and response.candidates[0].grounding_metadata:
            grounding = response.candidates[0].grounding_metadata
            if grounding.grounding_chunks:
                for chunk in grounding.grounding_chunks:
                    if hasattr(chunk, 'maps') and chunk.maps:
                        maps_uri = chunk.maps.uri
                        poi_name = chunk.maps.title if hasattr(chunk.maps, 'title') else None
                        break
        
        # Parse JSON from text response
        text = response.text.strip() if response.text else ""
        
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                return LocationResult(
                    raw_location=raw_location,
                    resolved_area=data.get('resolved_area', raw_location),
                    location_type=data.get('location_type', 'unknown'),
                    poi_name=poi_name or data.get('poi_name'),
                    confidence=float(data.get('confidence', 0.5)),
                    maps_uri=maps_uri,
                    requires_verification=data.get('requires_verification', False)
                )
            except json.JSONDecodeError:
                pass
        
        # Fallback with any grounding data we found
        return LocationResult(
            raw_location=raw_location,
            resolved_area=poi_name if poi_name else raw_location,
            location_type="poi" if poi_name else "unknown",
            poi_name=poi_name,
            confidence=0.7 if poi_name else 0.4,
            maps_uri=maps_uri,
            requires_verification=not bool(poi_name)
        )

    def to_dict(self, result: LocationResult) -> Dict:
        """Convert LocationResult to dictionary."""
        return {
            'raw_location': result.raw_location,
            'resolved_area': result.resolved_area,
            'location_type': result.location_type,
            'poi_name': result.poi_name,
            'confidence': result.confidence,
            'maps_uri': result.maps_uri,
            'requires_verification': result.requires_verification
        }


# Demo
if __name__ == "__main__":
    print("=" * 60)
    print("LOCATION AGENT DEMONSTRATION (Maps Grounding)")
    print("=" * 60)
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Set GEMINI_API_KEY to run demo")
        exit(1)
    
    agent = LocationAgent(api_key=api_key)
    
    test_locations = [
        "near Tambaram Railway Station",
        "close to IIT Madras",
        "opposite to Phoenix Mall",
        "my area",  # Should not trigger
    ]
    
    for loc in test_locations:
        print(f"\nLocation: \"{loc}\"")
        print(f"  Should Trigger: {agent.should_trigger(loc)}")
        
        if agent.should_trigger(loc):
            result = agent.resolve(loc)
            print(f"  Resolved Area: {result.resolved_area}")
            print(f"  Location Type: {result.location_type}")
            print(f"  POI Name: {result.poi_name}")
            print(f"  Confidence: {result.confidence}")
            print(f"  Maps URI: {result.maps_uri}")
