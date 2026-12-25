"""
Urgency Volatility Detection - Time-Based Escalation Engine
Tracks urgency changes over time and applies escalation logic for unresolved situations.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import hashlib


@dataclass
class MessageRecord:
    """Record of a processed message with temporal context."""
    message_id: str
    text: str
    base_urgency: float
    location: str
    sender_id: Optional[str]
    timestamp: datetime
    entities: Dict
    resolved: bool = False
    semantic_cluster: Optional[str] = None


@dataclass
class VolatilityResult:
    """Result of urgency volatility analysis."""
    base_urgency: float
    volatility_boost: float
    final_urgency: float
    reason: str
    contributing_factors: List[str] = field(default_factory=list)
    escalation_level: str = "none"  # none, low, medium, high, critical


class UrgencyVolatilityEngine:
    """
    Temporal urgency escalation engine.
    
    Features:
    - Tracks messages by area, sender, and semantic similarity
    - Detects repeated distress from same source
    - Escalates urgency for unresolved situations
    - Applies time-based boosting
    """
    
    def __init__(
        self,
        repeat_window_minutes: int = 30,
        unresolved_threshold_minutes: int = 60,
        max_volatility_boost: float = 40.0
    ):
        """
        Initialize the volatility engine.
        
        Args:
            repeat_window_minutes: Time window for detecting repeated messages
            unresolved_threshold_minutes: Duration after which unresolved becomes critical
            max_volatility_boost: Maximum urgency boost allowed
        """
        self.repeat_window = timedelta(minutes=repeat_window_minutes)
        self.unresolved_threshold = timedelta(minutes=unresolved_threshold_minutes)
        self.max_boost = max_volatility_boost
        
        # Message history storage
        self.message_history: List[MessageRecord] = []
        
        # Escalation weights
        self.escalation_weights = {
            'repeated_area': 8.0,
            'repeated_sender': 12.0,
            'increasing_severity': 10.0,
            'unresolved_long': 15.0,
            'unresolved_medium': 8.0,
            'semantic_match': 7.0,
            'no_resource': 10.0
        }
        
        # Severity keywords (ordered by intensity)
        self.severity_keywords = [
            ['help', 'need', 'want'],
            ['urgent', 'please', 'quickly'],
            ['desperate', 'serious', 'bad'],
            ['critical', 'emergency', 'dying'],
            ['trapped', 'drowning', 'life-threatening']
        ]
    
    def _generate_semantic_cluster(self, text: str, entities: Dict) -> str:
        """
        Generate semantic cluster ID for grouping similar messages.
        
        Args:
            text: Message text
            entities: Extracted entities
            
        Returns:
            Cluster ID string
        """
        # Combine key elements to create cluster
        needs = entities.get('needs', [])
        need_str = '_'.join(sorted(needs)) if needs else 'unknown'
        
        # Extract key words (simplified clustering)
        key_words = []
        common_distress = ['water', 'flood', 'stuck', 'trapped', 'rescue', 
                          'medical', 'food', 'shelter', 'help']
        text_lower = text.lower()
        for word in common_distress:
            if word in text_lower:
                key_words.append(word)
        
        cluster_key = f"{need_str}_{'-'.join(sorted(key_words))}"
        return cluster_key if key_words else need_str
    
    def _get_severity_level(self, text: str) -> int:
        """
        Determine severity level from keywords (0-4).
        
        Args:
            text: Message text
            
        Returns:
            Severity level (0=lowest, 4=highest)
        """
        text_lower = text.lower()
        for level, keywords in enumerate(self.severity_keywords):
            for keyword in keywords:
                if keyword in text_lower:
                    return level
        return 0
    
    def _find_related_messages(
        self,
        location: str,
        sender_id: Optional[str],
        semantic_cluster: str,
        timestamp: datetime
    ) -> List[MessageRecord]:
        """
        Find related messages within time window.
        
        Args:
            location: Message location
            sender_id: Sender identifier
            semantic_cluster: Semantic cluster ID
            timestamp: Current timestamp
            
        Returns:
            List of related message records
        """
        related = []
        cutoff_time = timestamp - self.repeat_window
        # Make cutoff_time naive if it has timezone info
        if cutoff_time.tzinfo is not None:
            cutoff_time = cutoff_time.replace(tzinfo=None)
        
        for record in self.message_history:
            # Make record timestamp naive if it has timezone info
            record_ts = record.timestamp
            if record_ts.tzinfo is not None:
                record_ts = record_ts.replace(tzinfo=None)
            
            # Skip if outside time window
            if record_ts < cutoff_time:
                continue
            
            # Check for matches
            same_sender = sender_id and record.sender_id == sender_id
            same_location = location != 'unknown' and record.location == location
            same_cluster = record.semantic_cluster == semantic_cluster
            
            if same_sender or same_location or same_cluster:
                related.append(record)
        
        return related
    
    def _calculate_escalation_factors(
        self,
        current_text: str,
        current_urgency: float,
        related_messages: List[MessageRecord],
        timestamp: datetime,
        has_resources: bool = False
    ) -> Tuple[float, List[str]]:
        """
        Calculate urgency boost from escalation factors.
        
        Args:
            current_text: Current message text
            current_urgency: Base urgency score
            related_messages: Related historical messages
            timestamp: Current timestamp
            has_resources: Whether resources have been assigned
            
        Returns:
            Tuple of (boost_value, list_of_reasons)
        """
        if not related_messages:
            return 0.0, []
            
        # STRICT RULE: Volatility boost requires repeated messages
        # If we have related messages but they are just the current one (not added yet? No, this searches history)
        # Verify repetition count
        
        # Factor 1: Repeated distress from same area/sender
        same_location_count = sum(
            1 for r in related_messages 
            if r.location != 'unknown' and r.location == related_messages[0].location
        )
        same_sender_count = sum(
            1 for r in related_messages 
            if r.sender_id and r.sender_id == related_messages[0].sender_id
        )
        
        # Initialize variables
        boost = 0.0
        factors = []
        
        # If no repetition, NO BOOST
        if same_location_count < 2 and same_sender_count < 2:
            return 0.0, []
        
        # Initialize boost and factors
        boost = 0.0
        factors = []

        if same_location_count >= 2:
            boost += self.escalation_weights['repeated_area']
            factors.append(f"Repeated distress from same area ({same_location_count} times)")
        
        if same_sender_count >= 2:
            boost += self.escalation_weights['repeated_sender']
            factors.append(f"Same sender repeated message ({same_sender_count} times)")
        
        # Factor 2: Increasing severity over time
        current_severity = self._get_severity_level(current_text)
        has_increasing_severity = False
        
        for record in sorted(related_messages, key=lambda r: r.timestamp):
            past_severity = self._get_severity_level(record.text)
            if current_severity > past_severity:
                has_increasing_severity = True
                break
        
        if has_increasing_severity:
            boost += self.escalation_weights['increasing_severity']
            factors.append(f"Severity escalation detected (level {current_severity})")
        
        # Factor 3: Long unresolved duration
        oldest_unresolved = None
        for record in related_messages:
            if not record.resolved:
                if oldest_unresolved is None or record.timestamp < oldest_unresolved.timestamp:
                    oldest_unresolved = record
        
        if oldest_unresolved:
            duration = timestamp - oldest_unresolved.timestamp
            if duration >= self.unresolved_threshold:
                boost += self.escalation_weights['unresolved_long']
                minutes = int(duration.total_seconds() / 60)
                factors.append(f"Unresolved for {minutes} minutes")
            elif duration >= self.repeat_window:
                boost += self.escalation_weights['unresolved_medium']
                factors.append(f"Unresolved within repeat window")
        
        # Factor 4: No resource assigned (ONLY if repeated messages exist)
        if not has_resources:
            # We already checked for repetition above
            boost += self.escalation_weights['no_resource']
            factors.append("No resources assigned yet to repeated requests")
        
        # Factor 5: Semantic similarity indicating persistent issue
        same_cluster_count = sum(
            1 for r in related_messages 
            if r.semantic_cluster == related_messages[0].semantic_cluster
        )
        if same_cluster_count >= 3:
            boost += self.escalation_weights['semantic_match']
            factors.append(f"Similar distress pattern repeated ({same_cluster_count} times)")
        
        # Cap the boost
        boost = min(boost, self.max_boost)
        
        return boost, factors
    
    def _determine_escalation_level(self, final_urgency: float) -> str:
        """
        Determine escalation level from final urgency.
        
        Args:
            final_urgency: Final urgency score
            
        Returns:
            Escalation level string
        """
        if final_urgency >= 90:
            return "critical"
        elif final_urgency >= 75:
            return "high"
        elif final_urgency >= 60:
            return "medium"
        elif final_urgency >= 45:
            return "low"
        else:
            return "none"
    
    def analyze_volatility(
        self,
        message_text: str,
        base_urgency: float,
        location: str = "unknown",
        sender_id: Optional[str] = None,
        entities: Optional[Dict] = None,
        timestamp: Optional[datetime] = None,
        has_resources: bool = False
    ) -> VolatilityResult:
        """
        Analyze urgency volatility and apply temporal escalation.
        
        Args:
            message_text: The message text
            base_urgency: Base urgency score (0-100)
            location: Message location
            sender_id: Optional sender identifier
            entities: Extracted entities dictionary
            timestamp: Message timestamp (defaults to now)
            has_resources: Whether resources have been assigned
            
        Returns:
            VolatilityResult with escalated urgency
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        # Ensure timestamp is naive for consistent comparison
        if timestamp.tzinfo:
            timestamp = timestamp.replace(tzinfo=None)
        
        if entities is None:
            entities = {}
        
        # Generate semantic cluster
        semantic_cluster = self._generate_semantic_cluster(message_text, entities)
        
        # Find related messages
        related = self._find_related_messages(
            location, sender_id, semantic_cluster, timestamp
        )
        
        # Calculate escalation
        boost, factors = self._calculate_escalation_factors(
            message_text,
            base_urgency,
            related,
            timestamp,
            has_resources
        )
        
        # Calculate final urgency
        final_urgency = min(base_urgency + boost, 100.0)
        
        # Generate reason
        if not factors:
            reason = "First occurrence, no escalation applied"
        else:
            reason = f"Repeated unresolved distress: {'; '.join(factors[:2])}"
        
        # Determine escalation level
        escalation_level = self._determine_escalation_level(final_urgency)
        
        # Store this message
        message_id = hashlib.md5(
            f"{message_text[:50]}_{timestamp.isoformat()}".encode()
        ).hexdigest()[:12]
        
        # Check for EXACT duplicate (same message ID within short window) to avoid testing artifacts
        # Scan recent history (last 5 mins)
        recent_cutoff = timestamp - timedelta(minutes=5)
        is_duplicate = False
        for record in reversed(self.message_history):
            if record.timestamp < recent_cutoff:
                break
            # Check content similarity or ID (we use content hash for ID relative to time? No, ID includes timestamp)
            # Let's check text & sender & location
            if (record.text == message_text and 
                record.sender_id == sender_id and 
                record.location == location):
                is_duplicate = True
                break
        
        if is_duplicate:
            # Return result without adding to history or boosting
            return VolatilityResult(
                base_urgency=base_urgency,
                volatility_boost=0.0,
                final_urgency=base_urgency, # No boost
                reason="Duplicate message detected - ignored for volatility",
                contributing_factors=[],
                escalation_level=self._determine_escalation_level(base_urgency)
            )

        # Store this message
        # Convert timestamp to naive if needed for consistency
        ts_naive = timestamp.replace(tzinfo=None) if timestamp.tzinfo else timestamp
        
        record = MessageRecord(
            message_id=message_id,
            text=message_text,
            base_urgency=base_urgency,
            location=location,
            sender_id=sender_id,
            timestamp=ts_naive,
            entities=entities,
            semantic_cluster=semantic_cluster
        )
        self.message_history.append(record)
        
        return VolatilityResult(
            base_urgency=base_urgency,
            volatility_boost=boost,
            final_urgency=final_urgency,
            reason=reason,
            contributing_factors=factors,
            escalation_level=escalation_level
        )
    
    def mark_resolved(self, message_id: str):
        """
        Mark a message as resolved to stop escalation.
        
        Args:
            message_id: Message identifier to mark resolved
        """
        for record in self.message_history:
            if record.message_id == message_id:
                record.resolved = True
                break
    
    def get_active_situations(self, location_filter: Optional[str] = None) -> List[Dict]:
        """
        Get all active (unresolved) situations.
        
        Args:
            location_filter: Optional location to filter by
            
        Returns:
            List of active situation summaries
        """
        situations = []
        current_time = datetime.now()
        
        for record in self.message_history:
            if record.resolved:
                continue
            
            if location_filter and record.location != location_filter:
                continue
            
            duration = current_time - record.timestamp
            situations.append({
                'message_id': record.message_id,
                'location': record.location,
                'base_urgency': record.base_urgency,
                'unresolved_duration_minutes': int(duration.total_seconds() / 60),
                'semantic_cluster': record.semantic_cluster,
                'text_preview': record.text[:100]
            })
        
        return sorted(situations, key=lambda x: x['base_urgency'], reverse=True)
    
    def cleanup_old_records(self, retention_hours: int = 24):
        """
        Remove old message records to prevent memory bloat.
        
        Args:
            retention_hours: Hours to retain message history
        """
        cutoff = datetime.now() - timedelta(hours=retention_hours)
        self.message_history = [
            r for r in self.message_history 
            if r.timestamp >= cutoff
        ]
