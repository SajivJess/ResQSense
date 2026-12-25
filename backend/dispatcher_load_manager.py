"""
Dispatcher Load Manager - Decision Friction Scoring System
Prevents cognitive overload by managing alert volume and clustering similar incidents.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib


@dataclass
class Alert:
    """Individual alert record."""
    alert_id: str
    message_text: str
    urgency: float
    location: str
    needs: List[str]
    timestamp: datetime
    cluster_id: Optional[str] = None
    displayed: bool = False
    merged_into: Optional[str] = None


@dataclass
class AlertCluster:
    """Clustered group of similar alerts."""
    cluster_id: str
    representative_alert: Alert
    merged_alerts: List[Alert]
    total_urgency: float
    location_group: str
    need_type: str
    timestamp_range: Tuple[datetime, datetime]
    affected_count: int = 0


@dataclass
class LoadManagerResult:
    """Result of load management analysis."""
    alert_group: str
    alerts_merged: int
    displayed_as: int
    total_suppressed: int
    reason: str
    cluster_details: List[Dict] = field(default_factory=list)
    cognitive_load_score: float = 0.0
    recommended_action: str = ""


class DispatcherLoadManager:
    """
    Manages dispatcher cognitive load through intelligent alert clustering and staggering.
    
    Features:
    - Caps concurrent critical alerts
    - Clusters similar alerts by location and need
    - Staggers medium-urgency notifications
    - Protects human decision performance
    """
    
    def __init__(
        self,
        max_concurrent_critical: int = 3,
        max_concurrent_high: int = 8,
        similarity_threshold: float = 0.7,
        clustering_window_minutes: int = 15,
        max_cognitive_load: float = 85.0
    ):
        """
        Initialize the dispatcher load manager.
        
        Args:
            max_concurrent_critical: Maximum critical alerts to show simultaneously
            max_concurrent_high: Maximum high-priority alerts to show simultaneously
            similarity_threshold: Similarity threshold for clustering (0-1)
            clustering_window_minutes: Time window for alert clustering
            max_cognitive_load: Maximum cognitive load score (0-100)
        """
        self.max_critical = max_concurrent_critical
        self.max_high = max_concurrent_high
        self.similarity_threshold = similarity_threshold
        self.clustering_window = timedelta(minutes=clustering_window_minutes)
        self.max_load = max_cognitive_load
        
        # Alert storage
        self.alerts: List[Alert] = []
        self.clusters: Dict[str, AlertCluster] = {}
        
        # Dispatcher capacity tracking
        self.active_critical_count = 0
        self.active_high_count = 0
        
        # Load calculation weights
        self.load_weights = {
            'critical': 15.0,
            'high': 8.0,
            'medium': 4.0,
            'low': 2.0
        }
    
    def _generate_alert_id(self, message_text: str, timestamp: datetime) -> str:
        """
        Generate unique alert ID.
        
        Args:
            message_text: Alert message
            timestamp: Alert timestamp
            
        Returns:
            Alert ID string
        """
        content = f"{message_text[:100]}_{timestamp.isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def _calculate_similarity(self, alert1: Alert, alert2: Alert) -> float:
        """
        Calculate similarity between two alerts.
        
        Args:
            alert1: First alert
            alert2: Second alert
            
        Returns:
            Similarity score (0-1)
        """
        score = 0.0
        factors = 0
        
        # 1. Location similarity (30% weight)
        if alert1.location != 'unknown' and alert2.location != 'unknown':
            factors += 1
            if alert1.location.lower() == alert2.location.lower():
                score += 0.3
            elif alert1.location.lower() in alert2.location.lower() or \
                 alert2.location.lower() in alert1.location.lower():
                score += 0.15
        
        # 2. Need similarity (40% weight)
        if alert1.needs and alert2.needs:
            factors += 1
            common_needs = set(alert1.needs) & set(alert2.needs)
            total_needs = set(alert1.needs) | set(alert2.needs)
            if total_needs:
                need_overlap = len(common_needs) / len(total_needs)
                score += 0.4 * need_overlap
        
        # 3. Urgency similarity (20% weight)
        factors += 1
        urgency_diff = abs(alert1.urgency - alert2.urgency)
        urgency_similarity = max(0, 1 - (urgency_diff / 100))
        score += 0.2 * urgency_similarity
        
        # 4. Time proximity (10% weight)
        factors += 1
        time_diff = abs((alert1.timestamp - alert2.timestamp).total_seconds())
        time_similarity = max(0, 1 - (time_diff / self.clustering_window.total_seconds()))
        score += 0.1 * time_similarity
        
        return score if factors > 0 else 0.0
    
    def _find_similar_cluster(self, alert: Alert) -> Optional[str]:
        """
        Find existing cluster that alert should belong to.
        
        Args:
            alert: Alert to cluster
            
        Returns:
            Cluster ID if similar cluster found, None otherwise
        """
        best_cluster_id = None
        best_similarity = 0.0
        
        for cluster_id, cluster in self.clusters.items():
            # Check if within time window
            if alert.timestamp < cluster.timestamp_range[1] - self.clustering_window:
                continue
            
            # Calculate similarity to representative alert
            similarity = self._calculate_similarity(alert, cluster.representative_alert)
            
            if similarity >= self.similarity_threshold and similarity > best_similarity:
                best_similarity = similarity
                best_cluster_id = cluster_id
        
        return best_cluster_id
    
    def _create_cluster(self, alert: Alert) -> str:
        """
        Create new alert cluster.
        
        Args:
            alert: Alert to create cluster from
            
        Returns:
            New cluster ID
        """
        cluster_id = f"cluster_{alert.alert_id}"
        
        # Determine location group
        location_group = alert.location if alert.location != 'unknown' else "Unknown Area"
        
        # Determine primary need
        need_type = alert.needs[0] if alert.needs else "General"
        
        cluster = AlertCluster(
            cluster_id=cluster_id,
            representative_alert=alert,
            merged_alerts=[],
            total_urgency=alert.urgency,
            location_group=location_group,
            need_type=need_type.title(),
            timestamp_range=(alert.timestamp, alert.timestamp),
            affected_count=1
        )
        
        self.clusters[cluster_id] = cluster
        alert.cluster_id = cluster_id
        
        return cluster_id
    
    def _add_to_cluster(self, alert: Alert, cluster_id: str):
        """
        Add alert to existing cluster.
        
        Args:
            alert: Alert to add
            cluster_id: Target cluster ID
        """
        cluster = self.clusters[cluster_id]
        
        # Add to cluster
        cluster.merged_alerts.append(alert)
        cluster.total_urgency = max(cluster.total_urgency, alert.urgency)
        cluster.affected_count += 1
        
        # Update timestamp range
        cluster.timestamp_range = (
            min(cluster.timestamp_range[0], alert.timestamp),
            max(cluster.timestamp_range[1], alert.timestamp)
        )
        
        # Mark alert
        alert.cluster_id = cluster_id
        alert.merged_into = cluster_id
    
    def _categorize_urgency(self, urgency: float) -> str:
        """
        Categorize urgency level.
        
        Args:
            urgency: Urgency score (0-100)
            
        Returns:
            Category string
        """
        if urgency >= 90:
            return 'critical'
        elif urgency >= 70:
            return 'high'
        elif urgency >= 50:
            return 'medium'
        else:
            return 'low'
    
    def _calculate_cognitive_load(self) -> float:
        """
        Calculate current cognitive load on dispatcher.
        
        Returns:
            Load score (0-100)
        """
        load = 0.0
        
        # Count alerts by urgency
        urgency_counts = defaultdict(int)
        for alert in self.alerts:
            if alert.displayed and not alert.merged_into:
                category = self._categorize_urgency(alert.urgency)
                urgency_counts[category] += 1
        
        # Calculate weighted load
        for category, count in urgency_counts.items():
            weight = self.load_weights.get(category, 1.0)
            load += count * weight
        
        # Normalize to 0-100 scale (assuming max reasonable load)
        max_theoretical_load = (
            self.max_critical * self.load_weights['critical'] +
            self.max_high * self.load_weights['high'] +
            10 * self.load_weights['medium']
        )
        
        normalized_load = min((load / max_theoretical_load) * 100, 100)
        
        return normalized_load
    
    def add_alert(
        self,
        message_text: str,
        urgency: float,
        location: str = "unknown",
        needs: Optional[List[str]] = None,
        timestamp: Optional[datetime] = None
    ) -> Alert:
        """
        Add new alert to the system.
        
        Args:
            message_text: Alert message text
            urgency: Urgency score (0-100)
            location: Alert location
            needs: List of identified needs
            timestamp: Alert timestamp (defaults to now)
            
        Returns:
            Created Alert object
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        # Ensure timestamp is naive for consistent comparison
        if timestamp.tzinfo:
            timestamp = timestamp.replace(tzinfo=None)
        
        if needs is None:
            needs = []
        
        # Create alert
        alert_id = self._generate_alert_id(message_text, timestamp)
        alert = Alert(
            alert_id=alert_id,
            message_text=message_text,
            urgency=urgency,
            location=location,
            needs=needs,
            timestamp=timestamp
        )
        
        # Try to cluster
        similar_cluster = self._find_similar_cluster(alert)
        
        if similar_cluster:
            self._add_to_cluster(alert, similar_cluster)
        else:
            # Create new cluster
            self._create_cluster(alert)
        
        self.alerts.append(alert)
        
        return alert
    
    def get_display_recommendations(self) -> LoadManagerResult:
        """
        Get recommendations for what alerts to display to dispatcher.
        
        Returns:
            LoadManagerResult with display strategy
        """
        # Categorize all clusters
        critical_clusters = []
        high_clusters = []
        medium_clusters = []
        low_clusters = []
        
        for cluster in self.clusters.values():
            category = self._categorize_urgency(cluster.total_urgency)
            if category == 'critical':
                critical_clusters.append(cluster)
            elif category == 'high':
                high_clusters.append(cluster)
            elif category == 'medium':
                medium_clusters.append(cluster)
            else:
                low_clusters.append(cluster)
        
        # Sort by urgency
        critical_clusters.sort(key=lambda c: c.total_urgency, reverse=True)
        high_clusters.sort(key=lambda c: c.total_urgency, reverse=True)
        medium_clusters.sort(key=lambda c: c.total_urgency, reverse=True)
        
        # Determine what to display
        displayed_critical = critical_clusters[:self.max_critical]
        displayed_high = high_clusters[:self.max_high]
        
        # Calculate cognitive load
        test_displayed = len(displayed_critical) + len(displayed_high)
        cognitive_load = self._calculate_cognitive_load()
        
        # Determine if we can show medium priority
        remaining_capacity = self.max_load - cognitive_load
        medium_capacity = int(remaining_capacity / self.load_weights['medium'])
        displayed_medium = medium_clusters[:medium_capacity]
        
        # Calculate totals
        total_alerts = len(self.alerts)
        total_displayed = len(displayed_critical) + len(displayed_high) + len(displayed_medium)
        total_suppressed = total_alerts - total_displayed
        
        # Build cluster details
        cluster_details = []
        
        for cluster in displayed_critical + displayed_high + displayed_medium:
            cluster_details.append({
                'cluster_id': cluster.cluster_id,
                'location_group': cluster.location_group,
                'need_type': cluster.need_type,
                'urgency': cluster.total_urgency,
                'alerts_merged': cluster.affected_count,
                'time_span_minutes': int(
                    (cluster.timestamp_range[1] - cluster.timestamp_range[0]).total_seconds() / 60
                )
            })
        
        # Mark alerts as displayed
        for cluster in displayed_critical + displayed_high + displayed_medium:
            cluster.representative_alert.displayed = True
        
        # Generate reason
        if total_suppressed == 0:
            reason = "All alerts displayed - load manageable"
        else:
            reason = f"Clustered similar alerts to prevent dispatcher overload ({total_suppressed} merged)"
        
        # Recommended action
        if cognitive_load >= 80:
            action = "CRITICAL: Request additional dispatcher support"
        elif cognitive_load >= 60:
            action = "HIGH LOAD: Prioritize critical incidents only"
        else:
            action = "Normal operations - continue monitoring"
        
        return LoadManagerResult(
            alert_group="All Active Alerts",
            alerts_merged=len(self.clusters),
            displayed_as=total_displayed,
            total_suppressed=total_suppressed,
            reason=reason,
            cluster_details=cluster_details,
            cognitive_load_score=cognitive_load,
            recommended_action=action
        )
    
    def get_cluster_by_location(self, location: str) -> List[AlertCluster]:
        """
        Get all clusters for a specific location.
        
        Args:
            location: Location to filter by
            
        Returns:
            List of clusters in that location
        """
        location_lower = location.lower()
        matching = []
        
        for cluster in self.clusters.values():
            if location_lower in cluster.location_group.lower():
                matching.append(cluster)
        
        return sorted(matching, key=lambda c: c.total_urgency, reverse=True)
    
    def get_high_priority_summary(self) -> Dict:
        """
        Get summary of high-priority alerts for quick briefing.
        
        Returns:
            Summary dictionary
        """
        critical = []
        high = []
        
        for cluster in self.clusters.values():
            if cluster.total_urgency >= 90:
                critical.append({
                    'location': cluster.location_group,
                    'need': cluster.need_type,
                    'urgency': cluster.total_urgency,
                    'affected': cluster.affected_count
                })
            elif cluster.total_urgency >= 70:
                high.append({
                    'location': cluster.location_group,
                    'need': cluster.need_type,
                    'urgency': cluster.total_urgency,
                    'affected': cluster.affected_count
                })
        
        return {
            'critical_alerts': len(critical),
            'high_priority_alerts': len(high),
            'total_people_affected': sum(c['affected'] for c in critical + high),
            'critical_details': critical[:5],  # Top 5
            'high_details': high[:5],
            'cognitive_load': self._calculate_cognitive_load()
        }
    
    def cleanup_old_alerts(self, retention_hours: int = 24):
        """
        Remove old resolved alerts to prevent memory bloat.
        
        Args:
            retention_hours: Hours to retain alert history
        """
        cutoff = datetime.now() - timedelta(hours=retention_hours)
        
        # Remove old alerts
        self.alerts = [a for a in self.alerts if a.timestamp >= cutoff]
        
        # Remove empty clusters
        active_cluster_ids = {a.cluster_id for a in self.alerts if a.cluster_id}
        self.clusters = {
            cid: cluster for cid, cluster in self.clusters.items()
            if cid in active_cluster_ids
        }
