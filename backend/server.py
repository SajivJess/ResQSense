from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

load_dotenv()

from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uvicorn
import os
from contextlib import asynccontextmanager

from complete_pipeline import CompleteNERPipeline
from agents.agent_orchestrator import AgentOrchestrator
from agents.resource_matching_agent import ResourceMatchingAgent

# --- State Management ---
pipeline: Optional[CompleteNERPipeline] = None
orchestrator: Optional[AgentOrchestrator] = None
resource_agent: Optional[ResourceMatchingAgent] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline, orchestrator, resource_agent
    print("Initializing GRASP Complete Pipeline...")
    
    # Initialize base pipeline (works deterministically with or without an LLM key)
    pipeline = CompleteNERPipeline(use_llm=False)
    default_area = os.getenv("DEFAULT_HAZARD_AREA", "Central District")
    default_hazard = os.getenv("DEFAULT_HAZARD_TYPE", "Flooding Risk")
    pipeline.area_monitor.set_hazard_context(default_area, default_hazard)
    
    # Initialize multi-agent orchestrator (falls back gracefully when Gemini key is absent)
    from api_key_manager import get_gemini_api_key
    api_key = get_gemini_api_key(required=False)
    orchestrator = AgentOrchestrator(api_key=api_key)
    
    # Initialize resource agent for dashboard (optionally loaded from a custom JSON registry)
    registry_file = os.getenv("RESOURCE_REGISTRY_FILE") or None
    resource_agent = ResourceMatchingAgent(registry_file=registry_file)
    
    print("GRASP Pipeline initialized")
    print(f"Multi-Agent Orchestrator ready (LLM mode: {'enabled' if api_key else 'offline/fallback'})")
    print("Resource Registry loaded")
    yield
    print("Shutting down GRASP Pipeline...")

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="GRASP Emergency API", lifespan=lifespan)

# Get allowed origins from environment variable
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Data Models ---

class MessageInput(BaseModel):
    text: str
    sender_id: str = "anonymous"
    timestamp: Optional[str] = None # ISO format

class BatchInput(BaseModel):
    messages: List[MessageInput]

# --- Endpoints ---

@app.get("/")
def read_root():
    return {"status": "GRASP Intelligence Layer Online", "multi_agent": orchestrator is not None}

@app.post("/analyze")
def analyze_message(input_data: MessageInput):
    """
    Analyze a single message through the GRASP pipeline with multi-agent system.
    """
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    if input_data.timestamp:
        dt = datetime.fromisoformat(input_data.timestamp.replace('Z', '+00:00')).replace(tzinfo=None)
    else:
        dt = datetime.now()
    
    try:
        # Use multi-agent if available, otherwise fallback to base pipeline
        if orchestrator:
            agent_result = orchestrator.process(
                text=input_data.text,
                sender_id=input_data.sender_id,
                timestamp=dt
            )
            
            # Convert to dict and add to base pipeline for load management
            result = pipeline.process(
                text=input_data.text,
                sender_id=input_data.sender_id,
                timestamp=dt
            )
            
            # Merge multi-agent results
            result['multi_agent'] = orchestrator.to_dict(agent_result)
            
            return result
        else:
            result = pipeline.process(
                text=input_data.text,
                sender_id=input_data.sender_id,
                timestamp=dt
            )
            return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stack/prioritized")
def get_prioritized_stack():
    """
    Get the current stack of alerts, prioritized/clustered by DispatcherLoadManager.
    """
    if not pipeline:
         raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    # Get high priority summary
    summary = pipeline.load_manager.get_high_priority_summary()
    
    # Get display recommendations (which gives us the clusters)
    recs = pipeline.load_manager.get_display_recommendations()
    
    return {
        "summary": summary,
        "recommendations": recs,
        "total_active_alerts": len(pipeline.load_manager.alerts)
    }

@app.post("/stack/reset")
def reset_stack():
    """Clear all alerts from memory."""
    if not pipeline:
         raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    pipeline.load_manager.alerts = []
    pipeline.load_manager.clusters = {}
    return {"status": "Stack cleared"}

@app.get("/resources/dashboard")
def get_resource_dashboard():
    """Get the current resource availability dashboard."""
    if not resource_agent:
        raise HTTPException(status_code=500, detail="Resource agent not initialized")
    
    return resource_agent.get_dashboard_summary()

@app.get("/resources/available/{resource_type}")
def get_available_resources(resource_type: str):
    """Get available resources of a specific type."""
    if not resource_agent:
        raise HTTPException(status_code=500, detail="Resource agent not initialized")
    
    from agents.resource_matching_agent import ResourceType
    try:
        rtype = ResourceType(resource_type)
        resources = resource_agent.get_all_available(rtype)
        return {
            "type": resource_type,
            "count": len(resources),
            "resources": [
                {
                    "id": r.resource_id,
                    "name": r.name,
                    "location": r.location,
                    "capacity": r.available_capacity,
                    "contact": r.contact
                }
                for r in resources
            ]
        }
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown resource type: {resource_type}")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
