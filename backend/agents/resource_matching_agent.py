"""
Resource Matching Agent - Live Resource Registry

Purpose:
- Maintain a dynamic registry of verified resources
- Match extracted needs to available resources
- Provide dispatcher-ready assignments

Key Features:
- Real-time resource availability
- Distance-based matching
- Capacity tracking
- Dispatcher-ready output
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum
import math


class ResourceType(Enum):
    """Types of resources available."""
    RESCUE_BOAT = "rescue_boat"
    WATER_TANKER = "water_tanker"
    MEDICAL_TEAM = "medical_team"
    FOOD_SUPPLY = "food_supply"
    SHELTER = "shelter"
    TRANSPORT = "transport"
    POWER_GENERATOR = "power_generator"
    COMMUNICATION = "communication"
    CLOTHING = "clothing"
    SANITATION = "sanitation"


# Mapping from NEED category to resource types
NEED_TO_RESOURCE = {
    "rescue": [ResourceType.RESCUE_BOAT, ResourceType.TRANSPORT],
    "water": [ResourceType.WATER_TANKER],
    "medical": [ResourceType.MEDICAL_TEAM],
    "food": [ResourceType.FOOD_SUPPLY],
    "shelter": [ResourceType.SHELTER],
    "transport": [ResourceType.TRANSPORT],
    "power": [ResourceType.POWER_GENERATOR],
    "communication": [ResourceType.COMMUNICATION],
    "clothing": [ResourceType.CLOTHING],
    "sanitation": [ResourceType.SANITATION],
}


@dataclass
class Resource:
    """A single resource in the registry."""
    resource_id: str
    resource_type: ResourceType
    name: str
    location: str
    lat_lng: Tuple[float, float]  # (lat, lng)
    capacity: int  # How many people/units can serve
    available_capacity: int
    status: str  # available, deployed, maintenance
    contact: str
    eta_minutes: Optional[int] = None
    last_updated: str = ""
    
    def __post_init__(self):
        if not self.last_updated:
            self.last_updated = datetime.now().isoformat()


@dataclass
class ResourceMatch:
    """A matched resource for a request."""
    resource: Resource
    distance_km: float
    eta_minutes: int
    match_score: float  # 0-1 based on distance, capacity, availability
    assignment_status: str  # suggested, confirmed, deployed


@dataclass
class ResourceMatchingOutput:
    """Output from the Resource Matching Agent."""
    matched_resources: List[ResourceMatch]
    total_available: int
    nearest_distance_km: float
    dispatcher_summary: str
    assignment_recommendations: List[str]
    coverage_status: str  # full, partial, none


class ResourceMatchingAgent:
    """
    Live Resource Registry and Matching Agent.
    
    Maintains a dynamic registry of verified resources and
    matches extracted needs to available resources.
    
    Features:
    - Real-time availability tracking
    - Distance-based matching using coordinates
    - Capacity-aware assignments
    - Dispatcher-ready recommendations
    """
    
    # Default Chennai coordinates
    DEFAULT_LAT_LNG = (13.0827, 80.2707)
    
    def __init__(self, registry_file: Optional[str] = None):
        """
        Initialize the Resource Matching Agent.
        
        Args:
            registry_file: Optional JSON file to persist registry
        """
        self.registry: Dict[str, Resource] = {}
        self.registry_file = registry_file
        
        # Load from file if exists
        if registry_file and os.path.exists(registry_file):
            self._load_registry()
        else:
            # Seed with sample data
            self._seed_sample_resources()
    
    def _seed_sample_resources(self):
        """Seed registry with sample resources for testing."""
        samples = [
            Resource(
                resource_id="RB001",
                resource_type=ResourceType.RESCUE_BOAT,
                name="NDRF Rescue Boat Team 1",
                location="Tambaram Fire Station",
                lat_lng=(12.9249, 80.1000),
                capacity=10,
                available_capacity=10,
                status="available",
                contact="NDRF Control: 1078"
            ),
            Resource(
                resource_id="RB002",
                resource_type=ResourceType.RESCUE_BOAT,
                name="Navy Rescue Unit",
                location="Chennai Port",
                lat_lng=(13.0878, 80.2915),
                capacity=20,
                available_capacity=15,
                status="available",
                contact="Navy Helpline: 1800-123-4567"
            ),
            Resource(
                resource_id="WT001",
                resource_type=ResourceType.WATER_TANKER,
                name="Metro Water Tanker 1",
                location="Velachery Depot",
                lat_lng=(12.9815, 80.2180),
                capacity=5000,  # liters
                available_capacity=5000,
                status="available",
                contact="Metro Water: 044-2538-4520"
            ),
            Resource(
                resource_id="WT002",
                resource_type=ResourceType.WATER_TANKER,
                name="Metro Water Tanker 2",
                location="T. Nagar Depot",
                lat_lng=(13.0418, 80.2341),
                capacity=5000,
                available_capacity=3000,
                status="available",
                contact="Metro Water: 044-2538-4520"
            ),
            Resource(
                resource_id="MT001",
                resource_type=ResourceType.MEDICAL_TEAM,
                name="108 Ambulance Unit A",
                location="GH Hospital",
                lat_lng=(13.0614, 80.2626),
                capacity=4,
                available_capacity=4,
                status="available",
                contact="108 Emergency"
            ),
            Resource(
                resource_id="MT002",
                resource_type=ResourceType.MEDICAL_TEAM,
                name="Mobile Medical Van",
                location="Apollo Hospital",
                lat_lng=(13.0113, 80.2267),
                capacity=10,
                available_capacity=8,
                status="available",
                contact="Apollo Emergency: 044-2829-3333"
            ),
            Resource(
                resource_id="FS001",
                resource_type=ResourceType.FOOD_SUPPLY,
                name="Community Kitchen 1",
                location="Marina Beach Relief Camp",
                lat_lng=(13.0499, 80.2824),
                capacity=500,  # meals
                available_capacity=500,
                status="available",
                contact="Relief Coordinator: 9876543210"
            ),
            Resource(
                resource_id="SH001",
                resource_type=ResourceType.SHELTER,
                name="Relief Camp - Govt School",
                location="Mylapore Govt School",
                lat_lng=(13.0339, 80.2676),
                capacity=200,
                available_capacity=150,
                status="available",
                contact="Camp Manager: 9876543211"
            ),
            Resource(
                resource_id="TR001",
                resource_type=ResourceType.TRANSPORT,
                name="Evacuation Bus 1",
                location="Koyambedu Bus Stand",
                lat_lng=(13.0694, 80.1948),
                capacity=50,
                available_capacity=50,
                status="available",
                contact="Transport Control: 044-2479-1234"
            ),
        ]
        
        for resource in samples:
            self.registry[resource.resource_id] = resource
    
    def _haversine_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate distance between two points in km."""
        R = 6371  # Earth's radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def _estimate_eta(self, distance_km: float, resource_type: ResourceType) -> int:
        """Estimate ETA in minutes based on distance and resource type."""
        # Average speeds (km/h) by resource type
        speeds = {
            ResourceType.RESCUE_BOAT: 20,
            ResourceType.WATER_TANKER: 30,
            ResourceType.MEDICAL_TEAM: 40,
            ResourceType.TRANSPORT: 35,
            ResourceType.FOOD_SUPPLY: 30,
            ResourceType.SHELTER: 0,  # Fixed location
            ResourceType.POWER_GENERATOR: 25,
            ResourceType.COMMUNICATION: 40,
            ResourceType.CLOTHING: 30,
            ResourceType.SANITATION: 25,
        }
        
        speed = speeds.get(resource_type, 30)
        if speed == 0:
            return 0
        
        # Add 10 min prep time
        return int((distance_km / speed) * 60) + 10
    
    def add_resource(self, resource: Resource) -> str:
        """Add a resource to the registry."""
        resource.last_updated = datetime.now().isoformat()
        self.registry[resource.resource_id] = resource
        self._save_registry()
        return resource.resource_id
    
    def update_status(self, resource_id: str, status: str, available_capacity: Optional[int] = None):
        """Update resource status."""
        if resource_id in self.registry:
            self.registry[resource_id].status = status
            if available_capacity is not None:
                self.registry[resource_id].available_capacity = available_capacity
            self.registry[resource_id].last_updated = datetime.now().isoformat()
            self._save_registry()
    
    def deploy_resource(self, resource_id: str, capacity_used: int = 0):
        """Mark a resource as deployed."""
        if resource_id in self.registry:
            resource = self.registry[resource_id]
            resource.status = "deployed"
            resource.available_capacity = max(0, resource.available_capacity - capacity_used)
            resource.last_updated = datetime.now().isoformat()
            self._save_registry()
    
    def release_resource(self, resource_id: str):
        """Release a deployed resource back to available."""
        if resource_id in self.registry:
            resource = self.registry[resource_id]
            resource.status = "available"
            resource.available_capacity = resource.capacity
            resource.last_updated = datetime.now().isoformat()
            self._save_registry()
    
    def match_resources(self,
                        needs: List[str],
                        location: str,
                        lat_lng: Optional[Tuple[float, float]] = None,
                        quantity: int = 1,
                        max_distance_km: float = 50.0,
                        n_results: int = 5) -> ResourceMatchingOutput:
        """
        Match needs to available resources (support multiple needs).
        
        Args:
            needs: List of Need categories (e.g. ['rescue', 'medical'])
            location: Location text (for display)
            lat_lng: Optional coordinates for distance calculation
            quantity: Number of people/units needed
            max_distance_km: Maximum search radius
            n_results: Maximum results to return per need
            
        Returns:
            ResourceMatchingOutput with matched resources
        """
        all_matches = []
        dispatcher_summaries = []
        coverage_statuses = []
        
        # Use default coordinates if not provided
        target_lat_lng = lat_lng or self.DEFAULT_LAT_LNG
        
        for need in needs:
            # Get resource types for this need
            resource_types = NEED_TO_RESOURCE.get(need.lower(), [])
            if not resource_types:
                dispatcher_summaries.append(f"⚠️ NO CONFIG for {need.upper()}")
                continue
            
            # Find matching resources for this need
            need_matches = []
            for resource in self.registry.values():
                # Check type match
                if resource.resource_type not in resource_types:
                    continue
                
                # Check availability
                if resource.status != "available" or resource.available_capacity <= 0:
                    continue
                
                # Calculate distance
                distance = self._haversine_distance(
                    target_lat_lng[0], target_lat_lng[1],
                    resource.lat_lng[0], resource.lat_lng[1]
                )
                
                if distance > max_distance_km:
                    continue
                
                # Calculate ETA
                eta = self._estimate_eta(distance, resource.resource_type)
                
                # Calculate match score (0-1)
                distance_score = max(0, 1 - (distance / max_distance_km))
                capacity_score = min(1, resource.available_capacity / max(quantity, 1))
                match_score = (distance_score * 0.6) + (capacity_score * 0.4)
                
                need_matches.append(ResourceMatch(
                    resource=resource,
                    distance_km=round(distance, 1),
                    eta_minutes=eta,
                    match_score=round(match_score, 2),
                    assignment_status="suggested"
                ))
            
            # Sort and filter
            need_matches.sort(key=lambda x: x.match_score, reverse=True)
            top_matches = need_matches[:n_results]
            all_matches.extend(top_matches)
            
            # Coverage for this need
            total_capacity = sum(m.resource.available_capacity for m in top_matches)
            if total_capacity >= quantity:
                coverage_statuses.append("full")
            elif total_capacity > 0:
                coverage_statuses.append("partial")
            else:
                coverage_statuses.append("none")
                
            # Summary for this need
            summary = self._generate_dispatcher_summary(need, location, top_matches, quantity)
            dispatcher_summaries.append(summary)
            
        # Deduplicate matches (by resource_id) - unlikely but possible if resource serves multiple needs
        unique_matches = []
        seen_ids = set()
        for m in all_matches:
            if m.resource.resource_id not in seen_ids:
                unique_matches.append(m)
                seen_ids.add(m.resource.resource_id)
        
        # Aggregate logic
        final_coverage = "none"
        if all(c == "full" for c in coverage_statuses):
            final_coverage = "full"
        elif "full" in coverage_statuses or "partial" in coverage_statuses:
            final_coverage = "partial"
            
        # Join summaries
        final_summary = "\n\n".join(dispatcher_summaries)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(unique_matches, quantity, final_coverage)
        
        return ResourceMatchingOutput(
            matched_resources=unique_matches,
            total_available=len(unique_matches),
            nearest_distance_km=unique_matches[0].distance_km if unique_matches else float('inf'),
            dispatcher_summary=final_summary,
            assignment_recommendations=recommendations,
            coverage_status=final_coverage
        )
    
    def _generate_dispatcher_summary(self, 
                                      need: str, 
                                      location: str, 
                                      matches: List[ResourceMatch],
                                      quantity: int) -> str:
        """Generate dispatcher-ready summary."""
        if not matches:
            return f"⚠️ NO {need.upper()} resources available near {location}"
        
        nearest = matches[0]
        emoji_map = {
            "rescue": "🚤",
            "water": "💧",
            "medical": "🏥",
            "food": "🍲",
            "shelter": "🏠",
            "transport": "🚌",
            "power": "⚡",
            "communication": "📡",
        }
        emoji = emoji_map.get(need.lower(), "📦")
        
        summary = f"{emoji} {len(matches)} {need.upper()} resource(s) available\n"
        summary += f"  Nearest: {nearest.resource.name} ({nearest.distance_km}km, ETA {nearest.eta_minutes}min)\n"
        summary += f"  Location: {nearest.resource.location}\n"
        summary += f"  Contact: {nearest.resource.contact}"
        
        return summary
    
    def _generate_recommendations(self,
                                   matches: List[ResourceMatch],
                                   quantity: int,
                                   coverage_status: str) -> List[str]:
        """Generate assignment recommendations."""
        recommendations = []
        
        if not matches:
            recommendations.append("REQUEST MUTUAL AID from neighboring districts")
            recommendations.append("Alert state emergency control")
            return recommendations
        
        if coverage_status == "full":
            recommendations.append(f"✅ DEPLOY: {matches[0].resource.name}")
            recommendations.append(f"   Contact: {matches[0].resource.contact}")
            if len(matches) > 1:
                recommendations.append(f"   Backup: {matches[1].resource.name}")
        elif coverage_status == "partial":
            recommendations.append("⚠️ PARTIAL COVERAGE - Deploy multiple resources:")
            for i, match in enumerate(matches[:3], 1):
                recommendations.append(f"   {i}. {match.resource.name} (capacity: {match.resource.available_capacity})")
            recommendations.append("   Consider requesting additional resources")
        
        return recommendations
    
    def get_all_available(self, resource_type: Optional[ResourceType] = None) -> List[Resource]:
        """Get all available resources, optionally filtered by type."""
        available = []
        for resource in self.registry.values():
            if resource.status == "available" and resource.available_capacity > 0:
                if resource_type is None or resource.resource_type == resource_type:
                    available.append(resource)
        return available
    
    def get_dashboard_summary(self) -> Dict[str, Any]:
        """Get summary for dispatcher dashboard."""
        summary = {
            "total_resources": len(self.registry),
            "available": 0,
            "deployed": 0,
            "maintenance": 0,
            "by_type": {}
        }
        
        for resource in self.registry.values():
            if resource.status == "available":
                summary["available"] += 1
            elif resource.status == "deployed":
                summary["deployed"] += 1
            else:
                summary["maintenance"] += 1
            
            type_name = resource.resource_type.value
            if type_name not in summary["by_type"]:
                summary["by_type"][type_name] = {"available": 0, "total": 0}
            summary["by_type"][type_name]["total"] += 1
            if resource.status == "available":
                summary["by_type"][type_name]["available"] += 1
        
        return summary
    
    def _save_registry(self):
        """Save registry to file."""
        if not self.registry_file:
            return
        
        data = {
            rid: {
                **asdict(r),
                "resource_type": r.resource_type.value
            }
            for rid, r in self.registry.items()
        }
        
        with open(self.registry_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _load_registry(self):
        """Load registry from file."""
        if not self.registry_file or not os.path.exists(self.registry_file):
            return
        
        with open(self.registry_file, 'r') as f:
            data = json.load(f)
        
        for rid, rdata in data.items():
            rdata['resource_type'] = ResourceType(rdata['resource_type'])
            rdata['lat_lng'] = tuple(rdata['lat_lng'])
            self.registry[rid] = Resource(**rdata)
    
    def to_dict(self, output: ResourceMatchingOutput) -> Dict:
        """Convert output to dict for JSON serialization."""
        return {
            "matched_resources": [
                {
                    "resource_id": m.resource.resource_id,
                    "name": m.resource.name,
                    "type": m.resource.resource_type.value,
                    "location": m.resource.location,
                    "distance_km": m.distance_km,
                    "eta_minutes": m.eta_minutes,
                    "match_score": m.match_score,
                    "capacity": m.resource.available_capacity,
                    "contact": m.resource.contact
                }
                for m in output.matched_resources
            ],
            "total_available": output.total_available,
            "nearest_distance_km": output.nearest_distance_km,
            "dispatcher_summary": output.dispatcher_summary,
            "assignment_recommendations": output.assignment_recommendations,
            "coverage_status": output.coverage_status
        }


# Demo
if __name__ == "__main__":
    print("=" * 70)
    print("RESOURCE MATCHING AGENT DEMONSTRATION")
    print("=" * 70)
    
    agent = ResourceMatchingAgent()
    
    # Show dashboard
    dashboard = agent.get_dashboard_summary()
    print(f"\n📊 RESOURCE DASHBOARD")
    print(f"   Total: {dashboard['total_resources']}")
    print(f"   Available: {dashboard['available']}")
    print(f"   Deployed: {dashboard['deployed']}")
    print(f"\n   By Type:")
    for rtype, counts in dashboard['by_type'].items():
        print(f"     {rtype}: {counts['available']}/{counts['total']} available")
    
    # Test matching
    test_cases = [
        {"need": "rescue", "location": "Tambaram Railway Station", "lat_lng": (12.9249, 80.1278)},
        {"need": "water", "location": "IIT Madras", "lat_lng": (12.9916, 80.2336)},
        {"need": "medical", "location": "Marina Beach", "lat_lng": (13.0499, 80.2824)},
    ]
    
    for test in test_cases:
        print(f"\n{'='*70}")
        print(f"REQUEST: {test['need'].upper()} at {test['location']}")
        print("=" * 70)
        
        result = agent.match_resources(
            need=test['need'],
            location=test['location'],
            lat_lng=test['lat_lng']
        )
        
        print(f"\n{result.dispatcher_summary}")
        print(f"\n📋 RECOMMENDATIONS:")
        for rec in result.assignment_recommendations:
            print(f"   {rec}")
        print(f"\n   Coverage: {result.coverage_status.upper()}")
