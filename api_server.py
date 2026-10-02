"""
RepoLens FastAPI Backend Server
Bridges the existing Python services with the React frontend.
"""
import asyncio
import tempfile
import shutil
import uuid
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import sys
root_path = Path(__file__).parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from app.config.settings import Settings, settings
from app.services.repository_service import RepositoryService
from app.services.investigation_service import InvestigationService
from app.services.chat_service import ChatService
from app.models.repository import SourceType, UserRole, UserContext
from app.models.investigation_models import TimelineEvent
from app.tools.repository_tools import clear_tool_cache
from app.utils.llm_factory import LLMFactory
from app.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(title="RepoLens API", version="1.0.0")

# CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singletons
repo_service = RepositoryService(settings)
llm = LLMFactory.get_llm(settings)
chat_service = ChatService(llm, settings)

# In-memory state store (per session)
sessions = {}


class SessionState:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.analysis_result = None
        self.investigation_result = None
        self.user_context = None
        self.temp_dir = None
        self.investigation_status = "idle"  # idle, running, complete, error
        self.investigation_error = None
        self.timeline_events = []


def get_session(session_id: str) -> SessionState:
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return sessions[session_id]


# --- Request Models ---

class AnalyzeRequest(BaseModel):
    github_url: Optional[str] = None
    role: str = "Full Stack Developer"
    question: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    chat_session_id: Optional[str] = None


class InvestigateRequest(BaseModel):
    role: Optional[str] = None
    question: Optional[str] = None


# --- API Endpoints ---

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.post("/api/sessions")
async def create_session():
    """Create a new session."""
    state = SessionState()
    sessions[state.session_id] = state
    return {"session_id": state.session_id}


@app.post("/api/sessions/{session_id}/analyze/github")
async def analyze_github(session_id: str, request: AnalyzeRequest):
    """Analyze a GitHub repository."""
    state = get_session(session_id)
    
    if not request.github_url:
        raise HTTPException(status_code=400, detail="GitHub URL is required")
    
    try:
        temp_dir = Path(tempfile.mkdtemp(prefix="repolens_"))
        state.temp_dir = temp_dir
        
        # Ingest
        repo_info = repo_service.ingest(SourceType.GITHUB, request.github_url, temp_dir)
        
        # Analyse
        analysis_result = repo_service.analyse(repo_info)
        state.analysis_result = analysis_result
        
        # Save user context
        state.user_context = UserContext(
            role=UserRole(request.role),
            question=request.question if request.question else None
        )
        
        return {
            "status": "success",
            "data": json.loads(analysis_result.model_dump_json())
        }
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sessions/{session_id}/analyze/zip")
async def analyze_zip(
    session_id: str,
    file: UploadFile = File(...),
    role: str = Form("Full Stack Developer"),
    question: Optional[str] = Form(None)
):
    """Analyze an uploaded ZIP file."""
    state = get_session(session_id)
    
    try:
        temp_dir = Path(tempfile.mkdtemp(prefix="repolens_"))
        state.temp_dir = temp_dir
        
        # Save uploaded file
        zip_path = temp_dir / file.filename
        with open(zip_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        extract_dir = temp_dir / "extracted"
        extract_dir.mkdir()
        
        repo_info = repo_service.ingest(SourceType.ZIP, zip_path, extract_dir)
        analysis_result = repo_service.analyse(repo_info)
        state.analysis_result = analysis_result
        
        state.user_context = UserContext(
            role=UserRole(role),
            question=question if question else None
        )
        
        return {
            "status": "success",
            "data": json.loads(analysis_result.model_dump_json())
        }
    except Exception as e:
        logger.error(f"ZIP analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sessions/{session_id}/analysis")
async def get_analysis(session_id: str):
    """Get current analysis result."""
    state = get_session(session_id)
    if not state.analysis_result:
        raise HTTPException(status_code=404, detail="No analysis result available")
    return {
        "status": "success",
        "data": json.loads(state.analysis_result.model_dump_json())
    }


@app.post("/api/sessions/{session_id}/investigate")
async def start_investigation(session_id: str, request: InvestigateRequest, background_tasks: BackgroundTasks):
    """Start AI investigation (runs in background)."""
    state = get_session(session_id)
    
    if not state.analysis_result:
        raise HTTPException(status_code=400, detail="Run analysis first")
    
    if state.investigation_status == "running":
        return {"status": "already_running"}
    
    state.investigation_status = "running"
    state.investigation_error = None
    state.timeline_events = []
    
    # Determine role and question
    user_role = request.role or (state.user_context.role.value if state.user_context else "Full Stack Developer")
    user_question = request.question or (state.user_context.question if state.user_context and state.user_context.question else "Give me a comprehensive overview of the architecture and execution flow.")
    
    def run_investigation():
        try:
            from app.services.investigation_cache import load_investigation_result, save_investigation_result
            from app.tools.cache_utils import preseed_tool_cache
            
            preseed_tool_cache(state.analysis_result)
            
            inv_service = InvestigationService(Settings())
            
            def progress_callback(events):
                state.timeline_events = [
                    {
                        "timestamp": ev.timestamp.isoformat(),
                        "agent_type": ev.agent_type.value,
                        "event": ev.event,
                        "detail": ev.detail
                    }
                    for ev in events
                ]
            
            result = inv_service.investigate(
                analysis_result=state.analysis_result,
                user_role=user_role,
                user_question=user_question,
                progress_callback=progress_callback
            )
            
            state.investigation_result = result
            state.investigation_status = "complete"
            
            save_investigation_result(
                state.analysis_result.repository_info.name,
                user_role,
                user_question,
                result
            )
            
        except Exception as e:
            logger.error(f"Investigation failed: {e}")
            state.investigation_status = "error"
            state.investigation_error = str(e)
    
    background_tasks.add_task(run_investigation)
    return {"status": "started"}


@app.get("/api/sessions/{session_id}/investigation/status")
async def investigation_status(session_id: str):
    """Poll investigation status and timeline events."""
    state = get_session(session_id)
    return {
        "status": state.investigation_status,
        "error": state.investigation_error,
        "timeline": state.timeline_events
    }


@app.get("/api/sessions/{session_id}/investigation")
async def get_investigation(session_id: str):
    """Get completed investigation result."""
    state = get_session(session_id)
    if not state.investigation_result:
        raise HTTPException(status_code=404, detail="No investigation result available")
    return {
        "status": "success",
        "data": json.loads(state.investigation_result.model_dump_json())
    }


@app.get("/api/sessions/{session_id}/onboarding")
async def get_onboarding_guide(session_id: str):
    """Get the onboarding guide."""
    state = get_session(session_id)
    if not state.investigation_result or not state.investigation_result.onboarding_guide:
        raise HTTPException(status_code=404, detail="No onboarding guide available")
    return {
        "status": "success",
        "data": json.loads(state.investigation_result.onboarding_guide.model_dump_json())
    }


@app.get("/api/sessions/{session_id}/review")
async def get_review_report(session_id: str):
    """Get the review report."""
    state = get_session(session_id)
    if not state.investigation_result or not state.investigation_result.review_report:
        raise HTTPException(status_code=404, detail="No review report available")
    return {
        "status": "success",
        "data": json.loads(state.investigation_result.review_report.model_dump_json())
    }


@app.post("/api/sessions/{session_id}/chat")
async def chat(session_id: str, request: ChatRequest):
    """Send a chat message and get a response."""
    state = get_session(session_id)
    
    if not state.investigation_result:
        raise HTTPException(status_code=400, detail="Run investigation first")
    
    try:
        repo_name = state.analysis_result.repository_info.name
        repo_path = str(state.analysis_result.repository_info.root_path)
        
        response, updated_session = chat_service.ask(
            message=request.message,
            repository_name=repo_name,
            repository_path=repo_path,
            analysis_result_json=state.analysis_result.model_dump_json(),
            investigation_result_json=state.investigation_result.model_dump_json(),
            session_id=request.chat_session_id
        )
        
        return {
            "status": "success",
            "data": {
                "answer": response.answer,
                "citations": [c.model_dump() for c in response.citations],
                "confidence": response.confidence,
                "session_id": updated_session.session_id
            }
        }
    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sessions/{session_id}/chat/history")
async def get_chat_history(session_id: str):
    """Get chat session history."""
    state = get_session(session_id)
    if not state.analysis_result:
        return {"sessions": []}
    
    repo_name = state.analysis_result.repository_info.name
    history = chat_service.get_session_history(repo_name)
    return {
        "sessions": [json.loads(s.model_dump_json()) for s in history]
    }


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    """Cleanup and delete a session."""
    state = get_session(session_id)
    
    clear_tool_cache()
    if state.temp_dir and Path(state.temp_dir).exists():
        repo_service.cleanup(Path(state.temp_dir))
    
    del sessions[session_id]
    return {"status": "deleted"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
