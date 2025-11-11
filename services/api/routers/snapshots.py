
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
import json

from routers.auth import get_current_user
from models import User
from database import get_db

router = APIRouter()


# Pydantic models
class SnapshotCreate(BaseModel):
    name: str
    description: Optional[str] = None
    user_id: int
    state: Optional[Dict[str, Any]] = None


class SnapshotResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    timestamp: datetime
    user_id: int
    
    class Config:
        from_attributes = True


# In-memory storage for demo (replace with DB in production)
_snapshots_store: Dict[str, Dict] = {}


@router.get("/", response_model=Dict[str, List[SnapshotResponse]])
async def list_snapshots(
    current_user: User = Depends(get_current_user)
):
    """List all snapshots for current user"""
    user_snapshots = [
        {
            "id": snap_id,
            "name": snap["name"],
            "description": snap.get("description"),
            "timestamp": snap["timestamp"],
            "user_id": snap["user_id"]
        }
        for snap_id, snap in _snapshots_store.items()
        if snap["user_id"] == current_user.id
    ]
    
    return {"snapshots": user_snapshots}


@router.post("/", response_model=SnapshotResponse)
async def create_snapshot(
    request: SnapshotCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new snapshot"""
    snapshot_id = f"snap_{current_user.id}_{datetime.now().timestamp()}"
    
    snapshot_data = {
        "id": snapshot_id,
        "name": request.name,
        "description": request.description,
        "timestamp": datetime.now(),
        "user_id": current_user.id,
        "state": request.state or {}
    }
    
    _snapshots_store[snapshot_id] = snapshot_data
    
    return {
        "id": snapshot_id,
        "name": request.name,
        "description": request.description,
        "timestamp": snapshot_data["timestamp"],
        "user_id": current_user.id
    }


@router.post("/{snapshot_id}/restore")
async def restore_snapshot(
    snapshot_id: str,
    current_user: User = Depends(get_current_user)
):
    """Restore a snapshot"""
    if snapshot_id not in _snapshots_store:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    
    snapshot = _snapshots_store[snapshot_id]
    
    if snapshot["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # In production, this would restore the actual state
    # For demo, we just return the snapshot state
    return {
        "status": "restored",
        "snapshot_id": snapshot_id,
        "state": snapshot.get("state", {})
    }


@router.delete("/{snapshot_id}")
async def delete_snapshot(
    snapshot_id: str,
    current_user: User = Depends(get_current_user)
):
    """Delete a snapshot"""
    if snapshot_id not in _snapshots_store:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    
    snapshot = _snapshots_store[snapshot_id]
    
    if snapshot["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    del _snapshots_store[snapshot_id]
    
    return {"status": "deleted", "snapshot_id": snapshot_id}


@router.get("/{snapshot_id}", response_model=SnapshotResponse)
async def get_snapshot(
    snapshot_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get a specific snapshot"""
    if snapshot_id not in _snapshots_store:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    
    snapshot = _snapshots_store[snapshot_id]
    
    if snapshot["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {
        "id": snapshot_id,
        "name": snapshot["name"],
        "description": snapshot.get("description"),
        "timestamp": snapshot["timestamp"],
        "user_id": snapshot["user_id"]
    }
