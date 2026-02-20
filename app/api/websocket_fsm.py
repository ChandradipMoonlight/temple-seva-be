"""WebSocket endpoints for FSM state streaming"""
import asyncio
import json
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.services.auth_service import get_current_user

router = APIRouter()


class FSMConnectionManager:
    """Manage WebSocket connections for FSM streaming"""

    def __init__(self):
        # Active connections: {entity_type: {entity_id: Set[WebSocket]}}
        self.active_connections: Dict[str, Dict[int, Set[WebSocket]]] = {}

    async def connect(self, websocket: WebSocket, entity_type: str, entity_id: int):
        """Accept and register WebSocket connection"""
        await websocket.accept()
        if entity_type not in self.active_connections:
            self.active_connections[entity_type] = {}
        if entity_id not in self.active_connections[entity_type]:
            self.active_connections[entity_type][entity_id] = set()
        self.active_connections[entity_type][entity_id].add(websocket)

    def disconnect(self, websocket: WebSocket, entity_type: str, entity_id: int):
        """Remove WebSocket connection"""
        if entity_type in self.active_connections:
            if entity_id in self.active_connections[entity_type]:
                self.active_connections[entity_type][entity_id].discard(websocket)

    async def broadcast_state_change(
        self, entity_type: str, entity_id: int, message: dict
    ):
        """Broadcast state change to all connected clients"""
        if entity_type not in self.active_connections:
            return
        if entity_id not in self.active_connections[entity_type]:
            return

        disconnected = set()
        for websocket in self.active_connections[entity_type][entity_id]:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.add(websocket)

        # Remove disconnected clients
        for ws in disconnected:
            self.disconnect(ws, entity_type, entity_id)

    async def broadcast_action(
        self, entity_type: str, entity_id: int, action: str, metadata: dict = None
    ):
        """Broadcast action event to all connected clients"""
        message = {
            "type": "action",
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "metadata": metadata or {},
        }
        await self.broadcast_state_change(entity_type, entity_id, message)


# Global connection manager
fsm_manager = FSMConnectionManager()


@router.websocket("/ws/fsm/{entity_type}/{entity_id}")
async def websocket_fsm_stream(
    websocket: WebSocket,
    entity_type: str,
    entity_id: int,
    token: str = None,
):
    """
    WebSocket endpoint for FSM state streaming
    
    Usage:
    - Connect: ws://localhost:8000/api/ws/fsm/receipt/123?token=JWT_TOKEN
    - Receives: state transitions and actions in real-time
    - Can send: commands (pause, resume, get_history)
    """
    # TODO: Add authentication via token query param
    # For now, allowing unauthenticated (add auth in production)
    
    await fsm_manager.connect(websocket, entity_type, entity_id)

    try:
        # Send initial connection message
        await websocket.send_json(
            {
                "type": "connected",
                "entity_type": entity_type,
                "entity_id": entity_id,
                "message": "Connected to FSM stream",
            }
        )

        # Keep connection alive and listen for commands
        while True:
            try:
                # Wait for client message (with timeout)
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                
                # Handle client commands
                try:
                    command = json.loads(data)
                    if command.get("type") == "ping":
                        await websocket.send_json({"type": "pong"})
                    elif command.get("type") == "get_history":
                        # Fetch and send transition history
                        # TODO: Implement history fetch
                        await websocket.send_json(
                            {
                                "type": "history",
                                "message": "History feature coming soon",
                            }
                        )
                except json.JSONDecodeError:
                    await websocket.send_json(
                        {"type": "error", "message": "Invalid JSON"}
                    )
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({"type": "ping"})

    except WebSocketDisconnect:
        fsm_manager.disconnect(websocket, entity_type, entity_id)


# Helper function to stream state changes (used by FSM service)
async def stream_state_transition(
    entity_type: str,
    entity_id: int,
    from_state: str,
    to_state: str,
    transition_name: str,
    message: str = None,
    metadata: dict = None,
):
    """Helper to stream state transition to WebSocket clients"""
    await fsm_manager.broadcast_state_change(
        entity_type,
        entity_id,
        {
            "type": "state_transition",
            "entity_type": entity_type,
            "entity_id": entity_id,
            "transition": transition_name,
            "from_state": from_state,
            "to_state": to_state,
            "message": message,
            "metadata": metadata or {},
        },
    )


# Helper function to stream actions
async def stream_action(
    entity_type: str, entity_id: int, action: str, metadata: dict = None
):
    """Helper to stream action to WebSocket clients"""
    await fsm_manager.broadcast_action(entity_type, entity_id, action, metadata)
