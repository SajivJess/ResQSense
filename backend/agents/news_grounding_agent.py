"""
News Grounding Agent - Real-Time Context from News/Search

Purpose:
- Check Google Search/News for real-time flood/emergency context
- Determine if area is in active emergency zone
- Boost urgency based on confirmed news reports
- Provide real-time context to dispatchers

Uses:
- Gemini with Google Search grounding
- Fallback to keyword-based mock data
"""

import os
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta

try:
    import google.generativeai as genai
    from google.generativeai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


@dataclass
class NewsContext:
    """A news/context item related to the emergency."""
    headline: str
    source: str
    relevance_score: float
    timestamp: Optional[str]
    summary: str
    is_active_emergency: bool


@dataclass
class NewsGroundingResult:
    """Result of news grounding analysis."""
    area: str
    is_active_emergency_zone: bool
    urgency_boost: int  # Points to add to urgency (0-30)
    news_items: List[NewsContext]
    weather_context: Optional[str]
    recommendation: str
    grounding_notes: List[str]


# ============================================
# MOCK NEWS DATABASE (For demo without API)
# Simulates real-time news for Chennai areas
# ============================================
MOCK_NEWS_DATABASE = {
    'thandalam': [
        {
            'headline': 'Heavy flooding reported in Thandalam, 200+ families affected',
            'source': 'The Hindu',
            'hours_ago': 2,
            'summary': 'Water levels rising in Thandalam area. Several localities submerged.',
            'is_emergency': True
        },
        {
            'headline': 'NDRF teams deployed to Thandalam for rescue operations',
            'source': 'Times of India',
            'hours_ago': 1,
            'summary': 'National Disaster Response Force conducting rescue operations.',
            'is_emergency': True
        },
    ],
    'velachery': [
        {
            'headline': 'Velachery lake overflows, IT corridor areas flooded',
            'source': 'Indian Express',
            'hours_ago': 3,
            'summary': 'Major waterlogging reported. Traffic disrupted on OMR.',
            'is_emergency': True
        },
    ],
    'tambaram': [
        {
            'headline': 'Water released from Chembarambakkam, Tambaram on alert',
            'source': 'News18',
            'hours_ago': 4,
            'summary': 'Low-lying areas advised to evacuate. Water levels expected to rise.',
            'is_emergency': True
        },
    ],
    'adyar': [
        {
            'headline': 'Adyar river water level crosses danger mark',
            'source': 'NDTV',
            'hours_ago': 1,
            'summary': 'Residents along Adyar river banks asked to move to safety.',
            'is_emergency': True
        },
    ],
    'chennai': [
        {
            'headline': 'Red Alert declared for Chennai city',
            'source': 'The Hindu',
            'hours_ago': 2,
            'summary': 'Heavy rains lash the city. Schools and colleges closed.',
            'is_emergency': True
        },
        {
            'headline': 'City-wide flooding reported in low lying areas',
            'source': 'Times of India',
            'hours_ago': 3,
            'summary': 'Corporation specifically monitoring subways and underpasses.',
            'is_emergency': True
        }
    ]
}

# Weather context mock
MOCK_WEATHER = {
    'chennai': {
        'condition': 'Heavy Rain',
        'rainfall_mm': 45,
        'wind_speed': 35,
        'alert_level': 'Red',
        'forecast': 'Continued heavy rainfall expected for next 12 hours'
    },
    'default': {
        'condition': 'Moderate Rain',
        'rainfall_mm': 15,
        'wind_speed': 20,
        'alert_level': 'Orange',
        'forecast': 'Intermittent showers expected'
    }
}


class NewsGroundingAgent:
    """
    Agent for real-time news and context grounding.
    
    Uses Google Search grounding (when available) or mock data
    to provide real-time context about emergency situations.
    """
    
    SYSTEM_PROMPT = """You are a real-time news analyst for emergency response.

Given an area and emergency type, search for:
1. Recent news about flooding/emergencies in that area
2. Weather conditions
3. Official alerts or advisories

OUTPUT FORMAT (JSON):
{
    "is_active_emergency": true/false,
    "urgency_boost": 0-30,
    "news_items": [
        {
            "headline": "...",
            "source": "...",
            "relevance": 0.9,
            "summary": "..."
        }
    ],
    "weather": "Heavy rain, 45mm in last 3 hours",
    "recommendation": "Priority dispatch recommended"
}
"""

    def __init__(self, api_key: Optional[str] = None, use_grounding: bool = True):
        """
        Initialize the News Grounding Agent.
        
        Args:
            api_key: Gemini API key
            use_grounding: Whether to use Google Search grounding
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        self.use_grounding = use_grounding
        
        if GENAI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.client = True  # Flag to indicate genai is configured
            except Exception:
                self.client = None
    
    def ground(
        self,
        area: str,
        emergency_type: str = "flood",
        additional_context: Optional[str] = None
    ) -> NewsGroundingResult:
        """
        Get real-time news context for an area.
        
        Args:
            area: The area to check (e.g., "Thandalam")
            emergency_type: Type of emergency (flood, fire, etc.)
            additional_context: Optional additional search context
            
        Returns:
            NewsGroundingResult with news items and recommendations
        """
        area_lower = area.lower().strip()
        grounding_notes = []
        
        # Try LLM with Search grounding first
        if self.client and self.use_grounding:
            try:
                result = self._ground_with_llm(area, emergency_type, additional_context)
                if result:
                    grounding_notes.append("Used Google Search grounding")
                    return result
            except Exception as e:
                grounding_notes.append(f"LLM grounding failed: {str(e)[:30]}")
        
        # Fallback to mock data
        grounding_notes.append("Using mock news database")
        return self._ground_with_mock_data(area_lower, emergency_type, grounding_notes)
    
    def _ground_with_llm(
        self,
        area: str,
        emergency_type: str,
        context: Optional[str]
    ) -> Optional[NewsGroundingResult]:
        """Use Gemini with Google Search grounding."""
        if not self.client:
            return None
        
        try:
            prompt = f"""Search for recent news about {emergency_type} in {area}, Chennai, Tamil Nadu, India.

Find:
1. Any current flooding or emergency reports
2. Weather conditions
3. Official alerts

Context: {context or 'Emergency rescue request received'}

Return JSON with is_active_emergency, urgency_boost (0-30), news_items array, weather, and recommendation."""

            model = genai.GenerativeModel("gemini-2.0-flash", tools=[{"google_search": {}}])
            response = model.generate_content(prompt)
            
            if response and response.text:
                return self._parse_llm_response(response.text, area)
        except Exception:
            pass
        
        return None
    
    def _parse_llm_response(self, text: str, area: str) -> Optional[NewsGroundingResult]:
        """Parse LLM response into NewsGroundingResult."""
        try:
            # Find JSON in response
            start = text.find('{')
            end = text.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(text[start:end])
                
                news_items = []
                for item in data.get('news_items', []):
                    news_items.append(NewsContext(
                        headline=item.get('headline', ''),
                        source=item.get('source', 'Unknown'),
                        relevance_score=item.get('relevance', 0.5),
                        timestamp=item.get('timestamp'),
                        summary=item.get('summary', ''),
                        is_active_emergency=True
                    ))
                
                return NewsGroundingResult(
                    area=area,
                    is_active_emergency_zone=data.get('is_active_emergency', False),
                    urgency_boost=min(30, data.get('urgency_boost', 0)),
                    news_items=news_items,
                    weather_context=data.get('weather'),
                    recommendation=data.get('recommendation', ''),
                    grounding_notes=['Parsed from LLM with Search grounding']
                )
        except (json.JSONDecodeError, KeyError):
            pass
        
        return None
    
    def _ground_with_mock_data(
        self,
        area: str,
        emergency_type: str,
        notes: List[str]
    ) -> NewsGroundingResult:
        """Use mock data for grounding."""
        # 1. Get specific area news
        area_news = MOCK_NEWS_DATABASE.get(area, [])
        
        # 2. Get city-wide news (Chennai) regardless of area
        city_news = MOCK_NEWS_DATABASE.get('chennai', [])
        
        # Combine distinct news items
        all_news = area_news + [n for n in city_news if n not in area_news]
        
        weather = MOCK_WEATHER.get('chennai', MOCK_WEATHER['default'])
        
        news_items = []
        is_active = False
        
        for item in all_news:
            is_active = is_active or item.get('is_emergency', False)
            
            hours_ago = item.get('hours_ago', 24)
            timestamp = (datetime.now() - timedelta(hours=hours_ago)).isoformat()
            
            news_items.append(NewsContext(
                headline=item['headline'],
                source=item['source'],
                relevance_score=0.9 if hours_ago < 3 else 0.7,
                timestamp=timestamp,
                summary=item['summary'],
                is_active_emergency=item.get('is_emergency', False)
            ))
        
        # Calculate urgency boost
        urgency_boost = 0
        if is_active:
            urgency_boost = 20
        if weather['alert_level'] == 'Red':
            urgency_boost += 10
        elif weather['alert_level'] == 'Orange':
            urgency_boost += 5
        
        urgency_boost = min(30, urgency_boost)
        
        # Generate recommendation
        if is_active and urgency_boost >= 20:
            recommendation = "PRIORITY: Active emergency zone confirmed. Immediate dispatch recommended."
        elif is_active:
            recommendation = "ELEVATED: Emergency reports in area. Expedited response advised."
        elif weather['alert_level'] == 'Red':
            recommendation = "CAUTION: Severe weather alert. Monitor situation closely."
        else:
            recommendation = "NORMAL: No active emergency reports. Standard response protocol."
        
        weather_context = f"{weather['condition']}, {weather['rainfall_mm']}mm rainfall, Wind {weather['wind_speed']}km/h, Alert: {weather['alert_level']}"
        
        if not area_news:
            notes.append(f"No specific news for {area}, using general weather data")
        
        return NewsGroundingResult(
            area=area.title(),
            is_active_emergency_zone=is_active,
            urgency_boost=urgency_boost,
            news_items=news_items,
            weather_context=weather_context,
            recommendation=recommendation,
            grounding_notes=notes
        )
    
    def to_dict(self, result: NewsGroundingResult) -> Dict:
        """Convert result to dictionary for JSON serialization."""
        return {
            'area': result.area,
            'is_active_emergency_zone': result.is_active_emergency_zone,
            'urgency_boost': result.urgency_boost,
            'weather_context': result.weather_context,
            'recommendation': result.recommendation,
            'news_items': [
                {
                    'headline': n.headline,
                    'source': n.source,
                    'relevance_score': round(n.relevance_score, 2),
                    'timestamp': n.timestamp,
                    'summary': n.summary,
                    'is_active_emergency': n.is_active_emergency
                }
                for n in result.news_items
            ],
            'grounding_notes': result.grounding_notes
        }


# ============================================
# STANDALONE TEST
# ============================================
if __name__ == "__main__":
    agent = NewsGroundingAgent()
    
    # Test case
    result = agent.ground(
        area="Thandalam",
        emergency_type="flood",
        additional_context="Person stuck near temple"
    )
    
    print("=" * 60)
    print(f"NEWS GROUNDING: {result.area}")
    print("=" * 60)
    print(f"\nActive Emergency Zone: {'YES' if result.is_active_emergency_zone else 'NO'}")
    print(f"Urgency Boost: +{result.urgency_boost} points")
    print(f"Weather: {result.weather_context}")
    print(f"\nRecommendation: {result.recommendation}")
    
    print(f"\nNEWS ITEMS ({len(result.news_items)}):")
    for i, news in enumerate(result.news_items, 1):
        print(f"\n{i}. {news.headline}")
        print(f"   Source: {news.source} | Relevance: {news.relevance_score:.0%}")
        print(f"   {news.summary}")
    
    print(f"\nNotes: {result.grounding_notes}")
