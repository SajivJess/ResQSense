"""
POI Analysis Agent - Point of Interest Analysis with Reasoning

Purpose:
- Analyze landmarks mentioned in distress messages
- Search for temples, schools, hospitals in specified area
- Provide top 10 predictions with confidence scores and reasoning
- Consider proximity to water bodies (ponds, lakes)

Uses:
- Google Gemini for reasoning
- Mock temple database for Chennai (can be replaced with Places API)
"""

import os
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

try:
    import google.generativeai as genai
    from google.generativeai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


@dataclass
class POIPrediction:
    """A single POI prediction with reasoning."""
    poi_name: str
    poi_type: str  # temple, school, hospital, etc.
    area: str
    confidence: float
    reason: str
    has_water_body: bool
    population_density: str  # low, medium, high
    distance_estimate: Optional[str] = None
    landmark_features: List[str] = field(default_factory=list)


@dataclass
class POIAnalysisResult:
    """Result of POI analysis."""
    query_landmark: str
    query_area: str
    predictions: List[POIPrediction]
    total_pois_found: int
    analysis_notes: List[str]


# ============================================
# CHENNAI POI DATABASE (Mock Data)
# In production, replace with Google Places API
# ============================================
CHENNAI_POIS = {
    'thandalam': [
        {
            'name': 'Sri Lakshmi Narasimha Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'high',
            'features': ['large pond', 'busy market area', 'residential colony nearby'],
            'flood_prone': True
        },
        {
            'name': 'Thandalam Murugan Temple',
            'type': 'temple',
            'has_pond': False,
            'population_density': 'medium',
            'features': ['hill location', 'main road access'],
            'flood_prone': False
        },
        {
            'name': 'Sri Vinayagar Temple (Thandalam)',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'high',
            'features': ['temple tank', 'dense housing', 'low-lying area'],
            'flood_prone': True
        },
        {
            'name': 'Kamakshi Amman Temple',
            'type': 'temple',
            'has_pond': False,
            'population_density': 'medium',
            'features': ['elevated ground', 'commercial area'],
            'flood_prone': False
        },
    ],
    'velachery': [
        {
            'name': 'Velachery Murugan Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'high',
            'features': ['large temple tank', 'IT corridor', 'flood-prone zone'],
            'flood_prone': True
        },
        {
            'name': 'Phoenix Marketcity',
            'type': 'mall',
            'has_pond': False,
            'population_density': 'very high',
            'features': ['large mall', 'basement parking', 'crowded'],
            'flood_prone': True
        },
        {
            'name': 'Taramani Shiva Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'high',
            'features': ['near Buckingham Canal', 'residential area'],
            'flood_prone': True
        },
    ],
    'tambaram': [
        {
            'name': 'Tambaram Railway Station',
            'type': 'station',
            'has_pond': False,
            'population_density': 'very high',
            'features': ['transport hub', 'bus stand nearby', 'crowded'],
            'flood_prone': True
        },
        {
            'name': 'Sri Prasanna Venkatesa Perumal Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'high',
            'features': ['ancient temple tank', 'market area', 'railway station nearby'],
            'flood_prone': True
        },
        {
            'name': 'Irumbuliyur Mahalakshmi Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'medium',
            'features': ['sacred tank', 'heritage site'],
            'flood_prone': True
        },
    ],
    'adyar': [
        {
            'name': 'Sri Anjaneyar Temple (Adyar)',
            'type': 'temple',
            'has_pond': False,
            'population_density': 'high',
            'features': ['near Adyar river', 'residential zone'],
            'flood_prone': True
        },
        {
            'name': 'Adyar Bus Depot',
            'type': 'station',
            'has_pond': False,
            'population_density': 'high',
            'features': ['transport hub', 'low lying'],
            'flood_prone': True
        },
    ],
    'mylapore': [
        {
            'name': 'Kapaleeshwarar Temple',
            'type': 'temple',
            'has_pond': True,
            'population_density': 'very high',
            'features': ['famous temple tank', 'tourist area', 'heritage zone'],
            'flood_prone': True
        },
    ],
    'anna nagar': [
        {
            'name': 'VR Chennai (VR Mall)',
            'type': 'mall',
            'has_pond': False,
            'population_density': 'very high',
            'features': ['shopping mall', 'metro station nearby', 'high ground'],
            'flood_prone': False
        },
        {
            'name': 'Ayyappan Temple',
            'type': 'temple',
            'has_pond': False,
            'population_density': 'high',
            'features': ['landmark temple', 'visveswaraya tower nearby', 'residential'],
            'flood_prone': False
        },
        {
            'name': 'Tower Park (Dr. Visveswaraya Tower Park)',
            'type': 'park',
            'has_pond': True,
            'population_density': 'high',
            'features': ['large park', 'tall tower', 'walking track'],
            'flood_prone': False
        }
    ],
}

# Generic fallback for unknown areas
DEFAULT_POI_PATTERNS = [
    {
        'pattern_type': 'temple',
        'keywords': ['temple', 'kovil', 'shrine'],
        'name_suffix': 'Temple',
        'typical_features': ['often has pond', 'usually on elevated ground'],
        'base_confidence': 0.4
    },
    {
        'pattern_type': 'mall',
        'keywords': ['mall', 'shopping', 'market', 'plaza'],
        'name_suffix': 'Mall',
        'typical_features': ['large building', 'parking area', 'crowded'],
        'base_confidence': 0.5
    },
    {
        'pattern_type': 'station',
        'keywords': ['station', 'railway', 'train', 'metro'],
        'name_suffix': 'Station',
        'typical_features': ['transport hub', 'crowded', 'tracks'],
        'base_confidence': 0.5
    },
    {
        'pattern_type': 'school',
        'keywords': ['school', 'college', 'university'],
        'name_suffix': 'School',
        'typical_features': ['large campus', 'playground', 'buildings'],
        'base_confidence': 0.4
    },
]


class POIAnalysisAgent:
    """
    Agent for analyzing Points of Interest in emergency situations.
    
    Given a landmark reference (e.g., "near temple with pond") and area,
    returns ranked predictions of likely locations with reasoning.
    """
    
    SYSTEM_PROMPT = """You are a location analysis expert for emergency response in Chennai, Tamil Nadu.

Given a landmark description and area, analyze which specific places (POIs) the person might be referring to.
The POI could be anything: a temple, mall, school, hospital, bus stop, lake, etc.

For each prediction, provide:
1. POI name
2. Confidence score (0-1)
3. Reasoning (why this location matches)

Consider:
- Matches to the specific name or type (e.g. "VR Mall", "station")
- Presence of water bodies (ponds, tanks, canals)
- Population density
- Flood-prone nature
- Proximity to described features

OUTPUT FORMAT (JSON array):
[
  {
    "poi_name": "Location Name",
    "confidence": 0.85,
    "reason": "Exact match for mall name; high population density"
  }
]
"""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize the POI Analysis Agent."""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        
        if GENAI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.client = True  # Flag to indicate genai is configured
            except Exception:
                self.client = None
    
    def analyze(
        self,
        landmark_query: str,
        area: str,
        additional_context: Optional[str] = None
    ) -> POIAnalysisResult:
        """
        Analyze POIs matching the landmark query in the specified area.
        
        Args:
            landmark_query: The landmark reference (e.g., "temple with pond")
            area: The area name (e.g., "Thandalam")
            additional_context: Optional additional text for context
            
        Returns:
            POIAnalysisResult with ranked predictions
        """
        area_lower = area.lower().strip()
        query_lower = landmark_query.lower()
        
        # Get POIs for the area
        area_pois = CHENNAI_POIS.get(area_lower, [])
        
        predictions = []
        analysis_notes = []
        
        if area_pois:
            analysis_notes.append(f"Found {len(area_pois)} POIs in {area} database")
            
            # Score each POI based on query match
            for poi in area_pois:
                score, reason = self._score_poi(poi, query_lower, additional_context)
                
                if score > 0.2:  # Minimum threshold
                    predictions.append(POIPrediction(
                        poi_name=poi['name'],
                        poi_type=poi['type'],
                        area=area.title(),
                        confidence=score,
                        reason=reason,
                        has_water_body=poi.get('has_pond', False),
                        population_density=poi.get('population_density', 'unknown'),
                        landmark_features=poi.get('features', [])
                    ))
        else:
            # Use generic patterns for unknown areas
            analysis_notes.append(f"No database for {area}, using generic patterns")
            predictions = self._generate_generic_predictions(landmark_query, area)
        
        # Sort by confidence
        predictions.sort(key=lambda x: x.confidence, reverse=True)
        
        # Limit to top 10
        predictions = predictions[:10]
        
        # Try LLM enhancement if available
        if self.client and predictions:
            try:
                predictions = self._enhance_with_llm(predictions, landmark_query, area, additional_context)
            except Exception as e:
                analysis_notes.append(f"LLM enhancement skipped: {str(e)[:50]}")
        
        return POIAnalysisResult(
            query_landmark=landmark_query,
            query_area=area,
            predictions=predictions,
            total_pois_found=len(area_pois),
            analysis_notes=analysis_notes
        )
    
    def _score_poi(self, poi: Dict, query: str, context: Optional[str] = None) -> tuple:
        """Score a POI against the query and return (score, reason)."""
        score = 0.3  # Base score for being in the area
        reasons = []
        
        # Check for matching type (e.g. mall, station)
        if poi.get('type') in query:
             score += 0.25
             reasons.append(f"Matches POI type: {poi.get('type')}")

        # Check for water body mentions
        water_keywords = ['pond', 'tank', 'water', 'lake', 'canal', 'river']
        query_mentions_water = any(w in query for w in water_keywords)
        
        if query_mentions_water and poi.get('has_pond'):
            score += 0.3
            reasons.append("Has water body matching reference")
        elif query_mentions_water and not poi.get('has_pond'):
            score -= 0.2
            reasons.append("No water body (query mentions water)")
        
        # Check for flood-prone (relevant for rescue)
        if poi.get('flood_prone') and context and 'flood' in context.lower():
            score += 0.15
            reasons.append("Known flood-prone location")
        
        # Population density boost
        density = poi.get('population_density', 'medium')
        if density == 'very high':
            score += 0.15
            reasons.append("Very high foot traffic area")
        elif density == 'high':
            score += 0.1
            reasons.append("High population density")
        
        # Feature matching
        features = poi.get('features', [])
        for feature in features:
            feature_lower = feature.lower()
            if any(word in query for word in feature_lower.split()):
                score += 0.1
                reasons.append(f"Matches feature: {feature}")
                break
        
        # Cap at 0.95
        score = min(0.95, max(0.1, score))
        
        reason = "; ".join(reasons) if reasons else "Located in specified area"
        return score, reason
    
    def _generate_generic_predictions(self, landmark_query: str, area: str) -> List[POIPrediction]:
        """Generate generic predictions when no database exists for the area."""
        predictions = []
        
        for pattern in DEFAULT_POI_PATTERNS:
            # Skip if specific type mentioned and doesn't match
            if pattern['pattern_type'] not in landmark_query and any(p['pattern_type'] in landmark_query for p in DEFAULT_POI_PATTERNS):
                 continue

            name = f"{area.title()} {pattern['name_suffix']}"
            conf = pattern['base_confidence']
            
            # Boost if query mentions features
            if any(k in landmark_query.lower() for k in pattern['keywords']):
                 conf += 0.2

            predictions.append(POIPrediction(
                poi_name=name,
                poi_type=pattern['pattern_type'],
                area=area.title(),
                confidence=conf,
                reason=f"Generic pattern: {', '.join(pattern['typical_features'])}",
                has_water_body='pond' in str(pattern['typical_features']).lower(),
                population_density='medium',
                landmark_features=pattern['typical_features']
            ))
        
        return predictions
    
    def _enhance_with_llm(
        self, 
        predictions: List[POIPrediction], 
        query: str, 
        area: str,
        context: Optional[str]
    ) -> List[POIPrediction]:
        """Use LLM to enhance reasoning for predictions."""
        if not self.client:
            return predictions
        
        try:
            prompt = f"""Analyze these temple locations for someone stuck "{query}" in {area}.
Context: {context or 'Flood emergency'}

Temples:
{json.dumps([{'name': p.poi_name, 'has_pond': p.has_water_body, 'features': p.landmark_features} for p in predictions[:5]], indent=2)}

For each, provide enhanced reasoning about why someone might be stuck there.
Output JSON array with "name" and "enhanced_reason" fields."""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            
            if response and response.text:
                # Try to parse and enhance
                try:
                    text = response.text
                    # Find JSON in response
                    start = text.find('[')
                    end = text.rfind(']') + 1
                    if start >= 0 and end > start:
                        enhanced = json.loads(text[start:end])
                        
                        # Apply enhanced reasons
                        for item in enhanced:
                            for pred in predictions:
                                if item.get('name') == pred.poi_name:
                                    pred.reason = item.get('enhanced_reason', pred.reason)
                                    break
                except (json.JSONDecodeError, KeyError):
                    pass
        except Exception:
            pass
        
        return predictions
    
    def to_dict(self, result: POIAnalysisResult) -> Dict:
        """Convert result to dictionary for JSON serialization."""
        return {
            'query_landmark': result.query_landmark,
            'query_area': result.query_area,
            'predictions': [
                {
                    'poi_name': p.poi_name,
                    'poi_type': p.poi_type,
                    'area': p.area,
                    'confidence': round(p.confidence, 2),
                    'reason': p.reason,
                    'has_water_body': p.has_water_body,
                    'population_density': p.population_density,
                    'landmark_features': p.landmark_features
                }
                for p in result.predictions
            ],
            'total_pois_found': result.total_pois_found,
            'analysis_notes': result.analysis_notes
        }


# ============================================
# STANDALONE TEST
# ============================================
if __name__ == "__main__":
    agent = POIAnalysisAgent()
    
    # Test case
    result = agent.analyze(
        landmark_query="temple with pond",
        area="Thandalam",
        additional_context="stuck in flood near temple with water"
    )
    
    print("=" * 60)
    print(f"QUERY: '{result.query_landmark}' in {result.query_area}")
    print("=" * 60)
    print(f"\nFound {result.total_pois_found} POIs in database")
    print(f"Notes: {result.analysis_notes}")
    print(f"\nTOP PREDICTIONS:")
    
    for i, pred in enumerate(result.predictions, 1):
        print(f"\n{i}. {pred.poi_name}")
        print(f"   Confidence: {pred.confidence:.0%}")
        print(f"   Has Water: {'Yes' if pred.has_water_body else 'No'}")
        print(f"   Density: {pred.population_density}")
        print(f"   Reason: {pred.reason}")
