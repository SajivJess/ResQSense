"""
Silent Area Monitor - Negative Signal Awareness System
Detects high-risk areas with suspiciously low message activity.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict


@dataclass
class AreaProfile:
    """Profile of an area with risk and activity metrics."""
    area_name: str
    hazard_level: str  # low, medium, high, critical
    population_density: str  # low, medium, high
    expected_reports_per_hour: float
    baseline_activity: float = 1.0  # Historical baseline


@dataclass
class SilentAreaResult:
    """Result of silent area analysis."""
    area: str
    hazard_context: str
    expected_reports: float
    actual_reports: int
    report_density: str  # very_low, low, normal, high
    silence_score: float  # 0-100, higher = more suspicious
    status: str
    recommended_action: str
    risk_level: str  # low, medium, high, critical
    contributing_factors: List[str] = field(default_factory=list)


class SilentAreaMonitor:
    """
    Monitors areas for suspicious silence indicating potential communication breakdown.
    
    Features:
    - Tracks message density by area
    - Compares against expected activity baseline
    - Flags silent high-risk zones
    - Distinguishes between "safe quiet" and "dangerous quiet"
    """
    
    def __init__(
        self,
        time_window_minutes: int = 60,
        silence_threshold: float = 0.3,  # actual/expected ratio
        high_risk_boost: float = 2.0
    ):
        """
        Initialize the silent area monitor.
        
        Args:
            time_window_minutes: Time window for activity analysis
            silence_threshold: Ratio below which area is flagged (0-1)
            high_risk_boost: Multiplier for high-risk area expectations
        """
        self.time_window = timedelta(minutes=time_window_minutes)
        self.silence_threshold = silence_threshold
        self.high_risk_boost = high_risk_boost
        
        # Area profiles (can be loaded from config/database)
        self.area_profiles: Dict[str, AreaProfile] = {}
        
        # Message activity tracking
        self.area_messages: Dict[str, List[Tuple[datetime, str]]] = defaultdict(list)
        
        # Hazard context tracking
        self.active_hazards: Dict[str, str] = {}  # area -> hazard description
        
        self._initialize_default_profiles()
    
    def _initialize_default_profiles(self):
        """Initialize default area profiles (can be customized)."""
        # Example profiles for Indian cities/areas (can be expanded)
        default_profiles = [
            AreaProfile("Saidapet", "high", "high", 4.0),
            AreaProfile("Tambaram", "high", "high", 3.5),
            AreaProfile("Velachery", "high", "high", 3.8),
            AreaProfile("Adyar", "medium", "high", 2.5),
            AreaProfile("T Nagar", "low", "high", 2.0),
            AreaProfile("Kodambakkam", "medium", "medium", 2.0),
            AreaProfile("Anna Nagar", "low", "medium", 1.5),
            AreaProfile("Nungambakkam", "low", "high", 1.8),
            AreaProfile("Chromepet", "high", "medium", 3.0),
            AreaProfile("Pallavaram", "high", "medium", 3.2),
        ]
        
        for profile in default_profiles:
            self.area_profiles[profile.area_name.lower()] = profile
    
    def add_area_profile(
        self,
        area_name: str,
        hazard_level: str,
        population_density: str,
        expected_reports_per_hour: float
    ):
        """
        Add or update an area profile.
        
        Args:
            area_name: Area name
            hazard_level: Risk level (low, medium, high, critical)
            population_density: Population density
            expected_reports_per_hour: Expected messages per hour
        """
        profile = AreaProfile(
            area_name=area_name,
            hazard_level=hazard_level,
            population_density=population_density,
            expected_reports_per_hour=expected_reports_per_hour
        )
        self.area_profiles[area_name.lower()] = profile
    
    def set_hazard_context(self, area: str, hazard_description: str):
        """
        Set active hazard context for an area.
        
        Args:
            area: Area name
            hazard_description: Description of hazard (e.g., "Heavy rainfall", "Flood warning")
        """
        self.active_hazards[area.lower()] = hazard_description
    
    def record_message(self, area: str, timestamp: Optional[datetime] = None, message_text: str = ""):
        """
        Record a message from an area.
        
        Args:
            area: Area name
            timestamp: Message timestamp (defaults to now)
            message_text: Message text for analysis
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        area_key = area.lower()
        self.area_messages[area_key].append((timestamp, message_text))
    
    def _normalize_area_name(self, area: str) -> str:
        """
        Normalize area name for matching.
        
        Args:
            area: Raw area name
            
        Returns:
            Normalized area name
        """
        # Simple normalization (can be enhanced with fuzzy matching)
        area_lower = area.lower().strip()
        
        # Check for partial matches in known profiles
        for known_area in self.area_profiles.keys():
            if known_area in area_lower or area_lower in known_area:
                return known_area
        
        return area_lower
    
    def _get_recent_messages(self, area: str, current_time: datetime) -> List[Tuple[datetime, str]]:
        """
        Get recent messages for an area within time window.
        
        Args:
            area: Area name
            current_time: Current timestamp
            
        Returns:
            List of recent messages
        """
        area_key = self._normalize_area_name(area)
        cutoff_time = current_time - self.time_window
        
        if area_key not in self.area_messages:
            return []
        
        return [
            (ts, msg) for ts, msg in self.area_messages[area_key]
            if ts >= cutoff_time
        ]
    
    def _calculate_expected_reports(
        self,
        profile: AreaProfile,
        has_hazard: bool,
        time_window_hours: float
    ) -> float:
        """
        Calculate expected number of reports for the time window.
        
        Args:
            profile: Area profile
            has_hazard: Whether area has active hazard
            time_window_hours: Time window in hours
            
        Returns:
            Expected number of reports
        """
        base_expected = profile.expected_reports_per_hour * time_window_hours
        
        # Boost for high-risk areas
        if profile.hazard_level in ['high', 'critical']:
            base_expected *= self.high_risk_boost
        
        # Further boost if active hazard
        if has_hazard:
            base_expected *= 1.5
        
        return base_expected
    
    def _determine_report_density(self, actual: int, expected: float) -> str:
        """
        Determine report density category.
        
        Args:
            actual: Actual report count
            expected: Expected report count
            
        Returns:
            Density category string
        """
        if expected == 0:
            return "normal"
        
        ratio = actual / expected
        
        if ratio >= 1.5:
            return "high"
        elif ratio >= 0.7:
            return "normal"
        elif ratio >= 0.3:
            return "low"
        else:
            return "very_low"
    
    def _calculate_silence_score(
        self,
        actual: int,
        expected: float,
        hazard_level: str,
        has_hazard: bool
    ) -> float:
        """
        Calculate silence suspicion score (0-100).
        
        Args:
            actual: Actual report count
            expected: Expected report count
            hazard_level: Area hazard level
            has_hazard: Whether area has active hazard
            
        Returns:
            Silence score (higher = more suspicious)
        """
        if expected == 0:
            return 0.0
        
        # Base score from deviation
        ratio = actual / expected
        deviation_score = max(0, (1 - ratio) * 100)
        
        # Boost for high-risk areas
        risk_multiplier = {
            'low': 0.5,
            'medium': 0.8,
            'high': 1.2,
            'critical': 1.5
        }.get(hazard_level, 1.0)
        
        score = deviation_score * risk_multiplier
        
        # Additional boost if active hazard
        if has_hazard and ratio < self.silence_threshold:
            score *= 1.3
        
        return min(score, 100.0)
    
    def _determine_status_and_action(
        self,
        silence_score: float,
        hazard_level: str,
        has_hazard: bool,
        report_density: str
    ) -> Tuple[str, str, str]:
        """
        Determine area status and recommended action.
        
        Args:
            silence_score: Calculated silence score
            hazard_level: Area hazard level
            has_hazard: Whether area has active hazard
            report_density: Report density category
            
        Returns:
            Tuple of (status, recommended_action, risk_level)
        """
        # Determine status
        if silence_score >= 70 and hazard_level in ['high', 'critical']:
            status = "Silent Risk Zone"
            risk_level = "critical"
            action = "Immediate ground verification / Send patrol / Check communication infrastructure"
        elif silence_score >= 50:
            status = "Suspicious Silence"
            risk_level = "high"
            action = "Ground verification / Contact local authorities"
        elif silence_score >= 30:
            status = "Low Activity"
            risk_level = "medium"
            action = "Monitor closely / Verify with nearby areas"
        elif report_density == "high":
            status = "High Activity"
            risk_level = "high"
            action = "Active crisis management / Deploy resources"
        else:
            status = "Normal Activity"
            risk_level = "low"
            action = "Continue monitoring"
        
        return status, action, risk_level
    
    def analyze_area(
        self,
        area: str,
        current_time: Optional[datetime] = None
    ) -> Optional[SilentAreaResult]:
        """
        Analyze an area for suspicious silence.
        
        Args:
            area: Area name to analyze
            current_time: Current timestamp (defaults to now)
            
        Returns:
            SilentAreaResult or None if area not tracked
        """
        if current_time is None:
            current_time = datetime.now()
        
        area_key = self._normalize_area_name(area)
        
        # Get or create profile
        if area_key not in self.area_profiles:
            # Create default profile for unknown area
            profile = AreaProfile(
                area_name=area,
                hazard_level="medium",
                population_density="medium",
                expected_reports_per_hour=2.0
            )
        else:
            profile = self.area_profiles[area_key]
        
        # Get recent messages
        recent_messages = self._get_recent_messages(area, current_time)
        actual_count = len(recent_messages)
        
        # Check for active hazard
        has_hazard = area_key in self.active_hazards
        hazard_context = self.active_hazards.get(area_key, "No active hazard")
        
        # Calculate expected reports
        time_window_hours = self.time_window.total_seconds() / 3600
        expected_count = self._calculate_expected_reports(
            profile, has_hazard, time_window_hours
        )
        
        # Determine report density
        report_density = self._determine_report_density(actual_count, expected_count)
        
        # Calculate silence score
        silence_score = self._calculate_silence_score(
            actual_count, expected_count, profile.hazard_level, has_hazard
        )
        
        # Determine status and action
        status, action, risk_level = self._determine_status_and_action(
            silence_score, profile.hazard_level, has_hazard, report_density
        )
        
        # Build contributing factors
        factors = []
        if silence_score >= 30:
            ratio = actual_count / expected_count if expected_count > 0 else 1.0
            factors.append(f"Activity {int(ratio * 100)}% of expected baseline")
        
        if profile.hazard_level in ['high', 'critical']:
            factors.append(f"Known {profile.hazard_level}-risk area")
        
        if has_hazard:
            factors.append(f"Active hazard: {hazard_context}")
        
        if actual_count == 0 and expected_count > 1:
            factors.append("Zero reports despite expected activity")
        
        return SilentAreaResult(
            area=area,
            hazard_context=hazard_context,
            expected_reports=expected_count,
            actual_reports=actual_count,
            report_density=report_density,
            silence_score=silence_score,
            status=status,
            recommended_action=action,
            risk_level=risk_level,
            contributing_factors=factors
        )
    
    def analyze_all_areas(
        self,
        current_time: Optional[datetime] = None
    ) -> List[SilentAreaResult]:
        """
        Analyze all tracked areas.
        
        Args:
            current_time: Current timestamp (defaults to now)
            
        Returns:
            List of analysis results sorted by silence score
        """
        results = []
        
        # Analyze all known areas
        analyzed_areas = set()
        
        # 1. Analyze areas with profiles
        for area_name in self.area_profiles.keys():
            result = self.analyze_area(area_name, current_time)
            if result:
                results.append(result)
                analyzed_areas.add(area_name)
        
        # 2. Analyze areas with messages but no profile
        for area_name in self.area_messages.keys():
            if area_name not in analyzed_areas:
                result = self.analyze_area(area_name, current_time)
                if result:
                    results.append(result)
        
        # Sort by silence score (highest first)
        results.sort(key=lambda r: r.silence_score, reverse=True)
        
        return results
    
    def get_critical_silent_zones(
        self,
        current_time: Optional[datetime] = None
    ) -> List[SilentAreaResult]:
        """
        Get only critical silent risk zones.
        
        Args:
            current_time: Current timestamp (defaults to now)
            
        Returns:
            List of critical silent zones
        """
        all_results = self.analyze_all_areas(current_time)
        return [
            r for r in all_results
            if r.status == "Silent Risk Zone" and r.silence_score >= 50
        ]
    
    def cleanup_old_messages(self, retention_hours: int = 24):
        """
        Remove old message records to prevent memory bloat.
        
        Args:
            retention_hours: Hours to retain message history
        """
        cutoff = datetime.now() - timedelta(hours=retention_hours)
        
        for area_key in list(self.area_messages.keys()):
            self.area_messages[area_key] = [
                (ts, msg) for ts, msg in self.area_messages[area_key]
                if ts >= cutoff
            ]
            
            # Remove empty entries
            if not self.area_messages[area_key]:
                del self.area_messages[area_key]
