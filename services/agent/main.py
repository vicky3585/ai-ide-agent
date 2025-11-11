
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio
import json
import logging
from datetime import datetime

from graph import create_agent_graph
from config import settings
from vllm_health import get_vllm_status, test_vllm_inference

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Web IDE Agent Service", version="1.0.0")

# Store for active runs
active_runs: Dict[str, Dict] = {}


class RunRequest(BaseModel):
    task: str
    user_id: int
    context: Optional[Dict[str, Any]] = None
    require_approval: bool = True
    auto_fix_enabled: bool = True
    max_fix_iterations: int = 3


class RunResponse(BaseModel):
    run_id: str
    status: str
    result: Optional[str] = None
    steps: Optional[list] = None


@app.get("/")
async def root():
    return {"message": "Agent Service", "version": "1.0.0"}


@app.post("/run", response_model=RunResponse)
async def run_agent(request: RunRequest):
    """Execute agent workflow"""
    run_id = f"run_{request.user_id}_{datetime.now().timestamp()}"
    
    try:
        logger.info(f"Starting agent run {run_id} for task: {request.task}")
        
        # Create graph instance
        graph = create_agent_graph()
        
        # Initial state
        initial_state = {
            "task": request.task,
            "user_id": request.user_id,
            "context": request.context or {},
            "require_approval": request.require_approval,
            "plan": [],
            "current_step": 0,
            "code_generated": [],
            "test_results": [],
            "status": "running",
            "messages": [],
            "auto_fix_enabled": request.auto_fix_enabled,
            "max_fix_iterations": request.max_fix_iterations,
            "auto_fix_complete": False
        }
        
        # Run graph
        result_state = None
        async for state in graph.astream(initial_state):
            result_state = state
            logger.info(f"Graph state update: {list(state.keys())}")
        
        # Extract final state
        if result_state:
            final_key = list(result_state.keys())[-1]
            final_state = result_state[final_key]
            
            active_runs[run_id] = {
                "state": final_state,
                "status": "completed",
                "created_at": datetime.now().isoformat()
            }
            
            return RunResponse(
                run_id=run_id,
                status="completed",
                result=final_state.get("result", "Task completed"),
                steps=final_state.get("plan", [])
            )
        else:
            raise HTTPException(status_code=500, detail="Graph execution failed")
            
    except Exception as e:
        logger.error(f"Error in agent run {run_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stream/{run_id}")
async def stream_agent(run_id: str):
    """Stream agent execution via SSE"""
    async def event_generator():
        try:
            # Check if run exists
            if run_id not in active_runs:
                yield f"data: {json.dumps({'error': 'Run not found'})}\n\n"
                return
            
            run_data = active_runs[run_id]
            state = run_data["state"]
            
            # Stream messages
            for msg in state.get("messages", []):
                yield f"data: {json.dumps({'type': 'message', 'content': msg})}\n\n"
                await asyncio.sleep(0.1)
            
            # Stream final result
            yield f"data: {json.dumps({'type': 'result', 'status': 'completed', 'result': state.get('result')})}\n\n"
            
        except Exception as e:
            logger.error(f"Stream error: {str(e)}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/approve/{run_id}")
async def approve_step(run_id: str, approved: bool, user_id: int):
    """Approve or reject a checkpoint"""
    if run_id not in active_runs:
        raise HTTPException(status_code=404, detail="Run not found")
    
    run_data = active_runs[run_id]
    run_data["approval"] = approved
    
    return {"run_id": run_id, "approved": approved}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "agent"}


@app.get("/health/vllm")
async def vllm_health():
    """Check vLLM service health and availability"""
    try:
        status = await get_vllm_status()
        return {
            "status": "healthy" if status["available"] else "unavailable",
            "vllm": status
        }
    except Exception as e:
        logger.error(f"vLLM health check error: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "vllm": {"available": False}
        }


@app.post("/test/vllm")
async def test_vllm(prompt: str = "Write a Python function to add two numbers"):
    """Test vLLM inference with a custom prompt"""
    try:
        result = await test_vllm_inference(prompt)
        if result:
            return {
                "status": "success",
                "prompt": prompt,
                "response": result
            }
        else:
            return {
                "status": "failed",
                "error": "vLLM inference failed or unavailable"
            }
    except Exception as e:
        logger.error(f"vLLM test error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
