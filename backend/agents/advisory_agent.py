"""
Advisory Agent - RAG with Qdrant Vector Database

Purpose:
- Retrieve similar past incidents for context enrichment
- Use vector similarity for semantic matching
- Provide historical context to improve decisions

CRITICAL: This agent CANNOT change decisions - only provides context.

Uses:
- Gemini embedding-001 for embeddings
- Qdrant for vector storage
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import google.generativeai as genai

# Qdrant imports
try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import (
        VectorParams, Distance, PointStruct, 
        Filter, FieldCondition, MatchValue
    )
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False


@dataclass
class SimilarIncident:
    """A similar past incident from the vector DB."""
    incident_id: str
    message: str
    need: str
    location: str
    urgency: int
    outcome: str
    similarity_score: float
    timestamp: Optional[str] = None


@dataclass
class AdvisoryOutput:
    """Output from the Advisory Agent."""
    similar_incidents: List[SimilarIncident]
    suggested_checks: List[str]
    historical_notes: str
    advisory_only: bool = True  # CRITICAL: Cannot change decisions


class AdvisoryAgent:
    """
    RAG agent using Qdrant for similar incident retrieval.
    
    CRITICAL CONSTRAINT:
    This agent provides CONTEXT ONLY. It cannot:
    - Change urgency scores
    - Modify NEED categories
    - Override Rule Gatekeeper
    
    Uses Gemini embedding-001 (768 dimensions) + Qdrant.
    """
    
    COLLECTION_NAME = "advisory_cases"
    EMBEDDING_MODEL = "models/embedding-001"
    EMBEDDING_DIM = 768  # Gemini embedding-001 dimension
    
    def __init__(self, 
                 api_key: Optional[str] = None,
                 qdrant_host: str = "localhost",
                 qdrant_port: int = 6333,
                 use_in_memory: bool = True):
        """
        Initialize the Advisory Agent.
        
        Args:
            api_key: Gemini API key for embeddings
            qdrant_host: Qdrant server host
            qdrant_port: Qdrant server port
            use_in_memory: Use in-memory Qdrant (for testing)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
        
        self.use_in_memory = use_in_memory
        
        # Initialize Qdrant client
        if QDRANT_AVAILABLE:
            if use_in_memory:
                self.client = QdrantClient(":memory:")
            else:
                self.client = QdrantClient(host=qdrant_host, port=qdrant_port)
            
            # Create collection if not exists
            self._ensure_collection()
        else:
            self.client = None
            self._fallback_store = []  # In-memory fallback
    
    def _ensure_collection(self):
        """Create Qdrant collection if it doesn't exist."""
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.COLLECTION_NAME for c in collections)
            
            if not exists:
                self.client.create_collection(
                    collection_name=self.COLLECTION_NAME,
                    vectors_config=VectorParams(
                        size=self.EMBEDDING_DIM,
                        distance=Distance.COSINE
                    )
                )
        except Exception as e:
            print(f"Warning: Could not create Qdrant collection: {e}")
    
    def _embed_text(self, text: str) -> List[float]:
        """Generate embedding for text using Gemini."""
        if not self.api_key:
            # Return zero vector if no API key
            return [0.0] * self.EMBEDDING_DIM
        
        try:
            result = genai.embed_content(
                model=self.EMBEDDING_MODEL,
                content=text
            )
            return result["embedding"]
        except Exception as e:
            return [0.0] * self.EMBEDDING_DIM
    
    def add_incident(self,
                     message: str,
                     need: str,
                     location: str,
                     urgency: int,
                     outcome: str,
                     incident_id: Optional[str] = None,
                     timestamp: Optional[str] = None) -> str:
        """
        Add a resolved incident to the vector store.
        
        Args:
            message: Original message text
            need: Final need category
            location: Location
            urgency: Urgency score
            outcome: Resolution outcome
            incident_id: Optional ID (generated if not provided)
            timestamp: Optional timestamp
            
        Returns:
            Incident ID
        """
        incident_id = incident_id or f"inc_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        timestamp = timestamp or datetime.now().isoformat()
        
        # Create combined text for embedding
        combined_text = f"{message} | Need: {need} | Location: {location}"
        embedding = self._embed_text(combined_text)
        
        payload = {
            "message": message,
            "need": need,
            "location": location,
            "urgency": urgency,
            "outcome": outcome,
            "timestamp": timestamp,
            "incident_id": incident_id
        }
        
        if QDRANT_AVAILABLE and self.client:
            self.client.upsert(
                collection_name=self.COLLECTION_NAME,
                points=[
                    PointStruct(
                        id=hash(incident_id) % (2**63),  # Qdrant needs int ID
                        vector=embedding,
                        payload=payload
                    )
                ]
            )
        else:
            # Fallback in-memory store
            self._fallback_store.append({
                "embedding": embedding,
                "payload": payload
            })
        
        return incident_id
    
    def find_similar(self,
                     text: str,
                     need: Optional[str] = None,
                     n_results: int = 3,
                     min_score: float = 0.5) -> List[SimilarIncident]:
        """
        Find similar past incidents.
        
        Args:
            text: Current message text
            need: Optional filter by need category
            n_results: Number of results to return
            min_score: Minimum similarity score
            
        Returns:
            List of SimilarIncident
        """
        if not self.api_key:
            return []
        
        # Generate embedding for query
        embedding = self._embed_text(text)
        
        results = []
        
        if QDRANT_AVAILABLE and self.client:
            # Build filter if need specified
            search_filter = None
            if need:
                search_filter = Filter(
                    must=[
                        FieldCondition(
                            key="need",
                            match=MatchValue(value=need)
                        )
                    ]
                )
            
            try:
                search_results = self.client.search(
                    collection_name=self.COLLECTION_NAME,
                    query_vector=embedding,
                    query_filter=search_filter,
                    limit=n_results,
                    score_threshold=min_score
                )
                
                for hit in search_results:
                    payload = hit.payload
                    results.append(SimilarIncident(
                        incident_id=payload.get("incident_id", ""),
                        message=payload.get("message", ""),
                        need=payload.get("need", ""),
                        location=payload.get("location", ""),
                        urgency=payload.get("urgency", 0),
                        outcome=payload.get("outcome", ""),
                        similarity_score=hit.score,
                        timestamp=payload.get("timestamp")
                    ))
            except Exception as e:
                pass
        else:
            # Fallback: simple cosine similarity
            results = self._fallback_search(embedding, need, n_results, min_score)
        
        return results
    
    def _fallback_search(self,
                         query_embedding: List[float],
                         need: Optional[str],
                         n_results: int,
                         min_score: float) -> List[SimilarIncident]:
        """Fallback search using in-memory store."""
        import math
        
        def cosine_sim(a: List[float], b: List[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            norm_a = math.sqrt(sum(x * x for x in a))
            norm_b = math.sqrt(sum(y * y for y in b))
            return dot / (norm_a * norm_b) if norm_a and norm_b else 0
        
        scored = []
        for item in self._fallback_store:
            if need and item["payload"].get("need") != need:
                continue
            
            score = cosine_sim(query_embedding, item["embedding"])
            if score >= min_score:
                scored.append((score, item["payload"]))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        
        results = []
        for score, payload in scored[:n_results]:
            results.append(SimilarIncident(
                incident_id=payload.get("incident_id", ""),
                message=payload.get("message", ""),
                need=payload.get("need", ""),
                location=payload.get("location", ""),
                urgency=payload.get("urgency", 0),
                outcome=payload.get("outcome", ""),
                similarity_score=score,
                timestamp=payload.get("timestamp")
            ))
        
        return results
    
    def advise(self,
               text: str,
               semantic_output: Optional[Dict] = None,
               n_similar: int = 3) -> AdvisoryOutput:
        """
        Get advisory context for current message.
        
        CRITICAL: This output is ADVISORY ONLY.
        It cannot and should not change decisions.
        
        Args:
            text: Current message
            semantic_output: Optional semantic extraction for filtering
            n_similar: Number of similar incidents to retrieve
            
        Returns:
            AdvisoryOutput with context
        """
        # Determine need filter from semantic output
        need_filter = None
        if semantic_output and semantic_output.get('candidate_needs'):
            needs = semantic_output['candidate_needs']
            if needs:
                first = needs[0]
                need_filter = first.get('value') if isinstance(first, dict) else str(first)
        
        # Find similar incidents
        similar = self.find_similar(text, need=need_filter, n_results=n_similar)
        
        # Generate suggested checks from similar incidents
        suggested_checks = self._generate_checks(similar)
        
        # Generate historical notes
        historical_notes = self._generate_notes(similar)
        
        return AdvisoryOutput(
            similar_incidents=similar,
            suggested_checks=suggested_checks,
            historical_notes=historical_notes,
            advisory_only=True  # ALWAYS TRUE
        )
    
    def _generate_checks(self, similar: List[SimilarIncident]) -> List[str]:
        """Generate suggested verification checks from similar incidents."""
        checks = []
        
        for inc in similar:
            if inc.outcome and "verified" in inc.outcome.lower():
                checks.append(f"Verify: Similar case at {inc.location} required verification")
            if inc.urgency >= 80:
                checks.append(f"Priority: Similar case was high urgency ({inc.urgency})")
        
        # Default checks if no similar incidents
        if not checks:
            checks = [
                "Standard verification: Confirm location accessibility",
                "Standard verification: Verify sender information"
            ]
        
        return checks[:5]  # Max 5 checks
    
    def _generate_notes(self, similar: List[SimilarIncident]) -> str:
        """Generate historical notes from similar incidents."""
        if not similar:
            return "No similar historical incidents found."
        
        notes = f"Found {len(similar)} similar incident(s):\n"
        for i, inc in enumerate(similar, 1):
            notes += f"  {i}. {inc.need.upper()} at {inc.location} "
            notes += f"(urgency: {inc.urgency}, score: {inc.similarity_score:.2f})\n"
        
        return notes.strip()
    
    def seed_sample_data(self):
        """Seed with sample incidents for testing."""
        samples = [
            {
                "message": "Family trapped at Tambaram Railway Station, need rescue",
                "need": "rescue",
                "location": "Tambaram Railway Station",
                "urgency": 85,
                "outcome": "Rescued within 2 hours - verified by field team"
            },
            {
                "message": "Elderly couple need water near IIT Madras",
                "need": "water",
                "location": "IIT Madras area",
                "urgency": 60,
                "outcome": "Water delivered same day"
            },
            {
                "message": "Child sick at school, need medical help immediately",
                "need": "medical",
                "location": "Local school",
                "urgency": 80,
                "outcome": "Medical team dispatched - child evacuated"
            },
            {
                "message": "Group of 10 people stranded on rooftop",
                "need": "rescue",
                "location": "Residential area",
                "urgency": 90,
                "outcome": "NDRF rescue operation successful"
            },
            {
                "message": "Running low on food supplies, family of 5",
                "need": "food",
                "location": "Velachery",
                "urgency": 55,
                "outcome": "Food packets delivered next morning"
            }
        ]
        
        for sample in samples:
            self.add_incident(**sample)
        
        return len(samples)
    
    def to_dict(self, output: AdvisoryOutput) -> Dict:
        """Convert output to dict for JSON serialization."""
        return {
            "similar_incidents": [asdict(inc) for inc in output.similar_incidents],
            "suggested_checks": output.suggested_checks,
            "historical_notes": output.historical_notes,
            "advisory_only": output.advisory_only
        }


# Demo
if __name__ == "__main__":
    print("=" * 60)
    print("ADVISORY AGENT DEMONSTRATION (Qdrant + Gemini Embeddings)")
    print("=" * 60)
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Set GEMINI_API_KEY to run demo with embeddings")
        print("Running in fallback mode...")
    
    # Use in-memory Qdrant for demo
    agent = AdvisoryAgent(api_key=api_key, use_in_memory=True)
    
    # Seed sample data
    print(f"\nSeeding {agent.seed_sample_data()} sample incidents...")
    
    # Test query
    test_text = "People stuck at railway station need help urgently"
    print(f"\nQuery: \"{test_text}\"")
    
    result = agent.advise(test_text)
    
    print(f"\nSimilar Incidents Found: {len(result.similar_incidents)}")
    for inc in result.similar_incidents:
        print(f"  - {inc.need.upper()} at {inc.location} (score: {inc.similarity_score:.2f})")
    
    print(f"\nSuggested Checks:")
    for check in result.suggested_checks:
        print(f"  ✓ {check}")
    
    print(f"\n{result.historical_notes}")
    print(f"\n⚠️  ADVISORY ONLY: {result.advisory_only}")
