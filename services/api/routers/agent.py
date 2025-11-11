
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import httpx
import json

from routers.auth import get_current_user
from models import User
from config import settings

router = APIRouter()


class AgentRunRequest(BaseModel):
    task: str
    context: Optional[Dict[str, Any]] = None
    require_approval: bool = True
    auto_fix_enabled: bool = True
    max_fix_iterations: int = 3


class AgentRunResponse(BaseModel):
    run_id: str
    status: str
    result: Optional[str] = None
    steps: Optional[list] = None


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    request: AgentRunRequest,
    current_user: User = Depends(get_current_user)
):
    """Execute agent workflow with task"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{settings.AGENT_SERVICE_URL}/run",
                json={
                    "task": request.task,
                    "user_id": current_user.id,
                    "context": request.context or {},
                    "require_approval": request.require_approval,
                    "auto_fix_enabled": request.auto_fix_enabled,
                    "max_fix_iterations": request.max_fix_iterations
                },
                timeout=300.0
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=500, detail=f"Agent service error: {str(e)}")


@router.get("/stream/{run_id}")
async def stream_agent(
    run_id: str,
    current_user: User = Depends(get_current_user)
):
    """Stream agent execution tokens via SSE"""
    async def event_generator():
        async with httpx.AsyncClient() as client:
            async with client.stream(
                "GET",
                f"{settings.AGENT_SERVICE_URL}/stream/{run_id}",
                timeout=300.0
            ) as response:
                async for chunk in response.aiter_text():
                    if chunk:
                        yield f"data: {chunk}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/approve/{run_id}")
async def approve_step(
    run_id: str,
    approved: bool,
    current_user: User = Depends(get_current_user)
):
    """Approve or reject a checkpoint"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{settings.AGENT_SERVICE_URL}/approve/{run_id}",
                json={"approved": approved, "user_id": current_user.id},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=500, detail=f"Agent service error: {str(e)}")
