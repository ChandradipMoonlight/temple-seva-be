# FSM State Streaming Implementation

## Overview
Real-time streaming of FSM state transitions and actions using WebSocket or Server-Sent Events (SSE).

## 1. Required Packages

### Add to requirements.txt:
```txt
# WebSocket support
websockets
# OR for SSE (simpler, one-way)
sse-starlette  # FastAPI SSE support
```

### Recommended: WebSocket (bidirectional)
```txt
websockets
python-socketio  # Optional: for Socket.IO support
```

## 2. Architecture Options

### Option A: WebSocket (Recommended)
- Bidirectional communication
- Real-time updates
- Can send commands back

### Option B: Server-Sent Events (SSE)
- Simpler (one-way)
- HTTP-based
- Good for state monitoring

### Option C: Redis Pub/Sub + WebSocket
- Scalable
- Works across multiple servers
- Best for production

## 3. Implementation: WebSocket Approach

### Step 1: Add WebSocket Support
```python
# app/api/websocket.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import json
import asyncio

router = APIRouter()

class ConnectionManager:
    """Manage WebSocket connections"""
    
    def __init__(self):
        # Active connections: {entity_type: {entity_id: {websocket}}}
        self.active_connections: Dict[str, Dict[int, Set[WebSocket]]] = {}
    
    async def connect(self, websocket: WebSocket, entity_type: str, entity_id: int):
        await websocket.accept()
        if entity_type not in self.active_connections:
            self.active_connections[entity_type] = {}
        if entity_id not in self.active_connections[entity_type]:
            self.active_connections[entity_type][entity_id] = set()
        self.active_connections[entity_type][entity_id].add(websocket)
    
    def disconnect(self, websocket: WebSocket, entity_type: str, entity_id: int):
        if entity_type in self.active_connections:
            if entity_id in self.active_connections[entity_type]:
                self.active_connections[entity_type][entity_id].discard(websocket)
    
    async def broadcast_state_change(
        self, 
        entity_type: str, 
        entity_id: int, 
        message: dict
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
            except:
                disconnected.add(websocket)
        
        # Remove disconnected clients
        for ws in disconnected:
            self.disconnect(ws, entity_type, entity_id)

manager = ConnectionManager()

@router.websocket("/ws/fsm/{entity_type}/{entity_id}")
async def websocket_fsm_stream(
    websocket: WebSocket,
    entity_type: str,
    entity_id: int
):
    """WebSocket endpoint for FSM state streaming"""
    await manager.connect(websocket, entity_type, entity_id)
    
    try:
        # Send initial state
        # You can fetch current state from database
        await websocket.send_json({
            "type": "connected",
            "entity_type": entity_type,
            "entity_id": entity_id,
            "message": "Connected to FSM stream"
        })
        
        # Keep connection alive and listen for commands
        while True:
            data = await websocket.receive_text()
            # Handle client commands (optional)
            # e.g., pause, resume, get_history
            await websocket.send_json({
                "type": "command_received",
                "data": data
            })
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, entity_type, entity_id)
```

### Step 2: FSM Service with Streaming
```python
# app/services/fsm_service.py
from statemachine import StateMachine, State
from app.api.websocket import manager
from app.models.state_transition import StateTransition
from sqlalchemy.ext.asyncio import AsyncSession
import json

class ReceiptFSM(StateMachine):
    """Receipt processing FSM with streaming"""
    
    uploaded = State('uploaded', initial=True)
    processing = State('processing')
    validated = State('validated')
    completed = State('completed')
    failed = State('failed')
    
    start_processing = uploaded.to(processing)
    validate = processing.to(validated)
    complete = validated.to(completed)
    fail = processing.to(failed) | validated.to(failed)
    retry = failed.to(processing)
    
    def __init__(self, receipt_id: int, db: AsyncSession):
        super().__init__()
        self.receipt_id = receipt_id
        self.db = db
    
    async def on_start_processing(self):
        await self._stream_state_change(
            "start_processing",
            "OCR processing started",
            {"action": "ocr_started"}
        )
        # Trigger OCR task
        # ...
    
    async def on_validate(self):
        await self._stream_state_change(
            "validate",
            "Validating extracted data",
            {"action": "validation_started"}
        )
        # Validation logic
        # ...
    
    async def on_complete(self):
        await self._stream_state_change(
            "complete",
            "Receipt processing completed",
            {"action": "completed", "donation_id": self.donation_id}
        )
    
    async def on_fail(self, error_message: str = None):
        await self._stream_state_change(
            "fail",
            f"Processing failed: {error_message}",
            {"action": "failed", "error": error_message}
        )
    
    async def _stream_state_change(
        self,
        transition_name: str,
        message: str,
        metadata: dict = None
    ):
        """Stream state change to connected clients"""
        
        # 1. Save transition to database
        transition = StateTransition(
            entity_type="receipt",
            entity_id=self.receipt_id,
            from_state=self.current_state.id,
            to_state=self.current_state.id,  # Will be updated after transition
            transition_name=transition_name,
            message=message,
            metadata=metadata or {}
        )
        self.db.add(transition)
        await self.db.commit()
        
        # 2. Broadcast to WebSocket clients
        await manager.broadcast_state_change(
            entity_type="receipt",
            entity_id=self.receipt_id,
            message={
                "type": "state_transition",
                "entity_type": "receipt",
                "entity_id": self.receipt_id,
                "transition": transition_name,
                "from_state": self.current_state.id,
                "to_state": self.current_state.id,
                "message": message,
                "metadata": metadata,
                "timestamp": transition.created_at.isoformat()
            }
        )
        
        # 3. Publish to RabbitMQ (for cross-service communication)
        from app.services.queue_publisher import queue_publisher
        await queue_publisher.publish_task(
            task_type="fsm_event",
            task_data={
                "entity_type": "receipt",
                "entity_id": self.receipt_id,
                "transition": transition_name,
                "state": self.current_state.id,
                "metadata": metadata
            }
        )
```

## 4. Implementation: SSE Approach (Simpler)

### SSE Endpoint
```python
# app/api/sse.py
from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse
from app.services.fsm_streaming import FSMStreamService
import asyncio

router = APIRouter()

@router.get("/sse/fsm/{entity_type}/{entity_id}")
async def sse_fsm_stream(entity_type: str, entity_id: int):
    """Server-Sent Events endpoint for FSM streaming"""
    
    async def event_generator():
        stream_service = FSMStreamService()
        
        # Subscribe to state changes
        async for event in stream_service.subscribe(entity_type, entity_id):
            yield {
                "event": "state_change",
                "data": json.dumps(event)
            }
    
    return EventSourceResponse(event_generator())
```

## 5. Redis Pub/Sub for Scalability

### Redis Stream Service
```python
# app/services/fsm_streaming.py
import redis.asyncio as redis
import json
from typing import AsyncIterator

class FSMStreamService:
    """FSM state streaming service using Redis Pub/Sub"""
    
    def __init__(self):
        self.redis_client = None
    
    async def connect(self):
        from app.config import get_settings
        settings = get_settings()
        self.redis_client = await redis.from_url(settings.REDIS_URL)
    
    async def publish_state_change(
        self,
        entity_type: str,
        entity_id: int,
        transition_name: str,
        from_state: str,
        to_state: str,
        metadata: dict = None
    ):
        """Publish state change to Redis channel"""
        channel = f"fsm:{entity_type}:{entity_id}"
        message = {
            "type": "state_transition",
            "entity_type": entity_type,
            "entity_id": entity_id,
            "transition": transition_name,
            "from_state": from_state,
            "to_state": to_state,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await self.redis_client.publish(channel, json.dumps(message))
    
    async def subscribe(
        self, 
        entity_type: str, 
        entity_id: int
    ) -> AsyncIterator[dict]:
        """Subscribe to state changes for an entity"""
        pubsub = self.redis_client.pubsub()
        channel = f"fsm:{entity_type}:{entity_id}"
        await pubsub.subscribe(channel)
        
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    yield json.loads(message["data"])
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
```

## 6. State Transition History Model

```python
# app/models/state_transition.py
from datetime import datetime
from typing import Optional
from sqlmodel import Column, Field, SQLModel, Text, JSON

class StateTransition(SQLModel, table=True):
    """State transition history for FSM"""
    
    __tablename__ = "state_transitions"
    
    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    entity_type: str = Field(max_length=50, index=True)  # 'receipt', 'task', etc.
    entity_id: int = Field(index=True)
    from_state: str = Field(max_length=50, index=True)
    to_state: str = Field(max_length=50, index=True)
    transition_name: str = Field(max_length=100, index=True)
    message: Optional[str] = Field(default=None, sa_column=Column(Text))
    metadata: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    triggered_by: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    
    # Composite index for efficient queries
    __table_args__ = (
        {"indexes": [
            ("entity_type", "entity_id", "created_at"),
        ]}
    )
```

## 7. WebSocket with Redis (Production-Ready)

### Hybrid Approach
```python
# app/api/websocket.py (Enhanced)
from fastapi import WebSocket, WebSocketDisconnect
import redis.asyncio as redis
import json

class FSMWebSocketManager:
    """WebSocket manager with Redis Pub/Sub"""
    
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}
        self.redis_client = None
        self.pubsub = None
    
    async def initialize(self):
        from app.config import get_settings
        settings = get_settings()
        self.redis_client = await redis.from_url(settings.REDIS_URL)
        self.pubsub = self.redis_client.pubsub()
    
    async def connect(self, websocket: WebSocket, entity_type: str, entity_id: int):
        await websocket.accept()
        channel = f"{entity_type}:{entity_id}"
        
        if channel not in self.connections:
            self.connections[channel] = set()
            # Subscribe to Redis channel
            await self.pubsub.subscribe(f"fsm:{channel}")
        
        self.connections[channel].add(websocket)
        
        # Start listening to Redis
        asyncio.create_task(self._listen_redis(channel))
    
    async def _listen_redis(self, channel: str):
        """Listen to Redis and broadcast to WebSocket clients"""
        async for message in self.pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                if data.get("channel") == channel:
                    await self._broadcast(channel, data)
    
    async def _broadcast(self, channel: str, message: dict):
        """Broadcast message to all WebSocket clients"""
        if channel not in self.connections:
            return
        
        disconnected = set()
        for websocket in self.connections[channel]:
            try:
                await websocket.send_json(message)
            except:
                disconnected.add(websocket)
        
        for ws in disconnected:
            self.connections[channel].discard(ws)
```

## 8. Client-Side Example

### JavaScript/TypeScript
```typescript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/api/ws/fsm/receipt/123');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    switch(data.type) {
        case 'state_transition':
            console.log(`State changed: ${data.from_state} → ${data.to_state}`);
            updateUI(data);
            break;
        case 'action':
            console.log(`Action: ${data.action}`, data.metadata);
            showAction(data);
            break;
    }
};

// Or using SSE
const eventSource = new EventSource('/api/sse/fsm/receipt/123');
eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    handleStateChange(data);
};
```

## 9. Action Streaming

### Stream Individual Actions
```python
async def on_start_processing(self):
    # Stream action start
    await self._stream_action(
        "ocr_start",
        {"step": "downloading_image"}
    )
    
    # Download image
    image = await download_image()
    
    await self._stream_action(
        "ocr_processing",
        {"step": "extracting_text", "progress": 30}
    )
    
    # Process OCR
    text = await process_ocr(image)
    
    await self._stream_action(
        "ocr_complete",
        {"step": "extraction_complete", "confidence": 0.95}
    )

async def _stream_action(self, action_name: str, metadata: dict):
    """Stream individual action"""
    await manager.broadcast_state_change(
        entity_type="receipt",
        entity_id=self.receipt_id,
        message={
            "type": "action",
            "entity_type": "receipt",
            "entity_id": self.receipt_id,
            "action": action_name,
            "metadata": metadata,
            "timestamp": datetime.utcnow().isoformat()
        }
    )
```

## 10. Complete Package List

### Add to requirements.txt:
```txt
# WebSocket support
websockets

# SSE support (alternative)
sse-starlette

# Redis async (if using Redis Pub/Sub)
redis[hiredis]  # hiredis for better performance
```

## 11. Recommended Setup

### For Development:
- Use WebSocket directly (simpler)
- Single server, no scaling needed

### For Production:
- Use Redis Pub/Sub + WebSocket
- Scalable across multiple servers
- Better performance

## 12. Monitoring Dashboard

### Real-time FSM Dashboard
```python
# app/api/dashboard_fsm.py
@router.get("/dashboard/fsm/{entity_type}/{entity_id}")
async def fsm_dashboard(entity_type: str, entity_id: int):
    """FSM monitoring dashboard"""
    # Get current state
    # Get transition history
    # Get active actions
    # Return with WebSocket connection info
    pass
```

## Summary

1. **WebSocket** - For bidirectional real-time communication
2. **Redis Pub/Sub** - For scalable multi-server setup
3. **State Transition History** - Database table for audit
4. **Action Streaming** - Stream individual actions, not just state changes
5. **Event Publishing** - Publish to RabbitMQ for cross-service events

Choose based on your needs:
- **Simple**: WebSocket only
- **Scalable**: Redis Pub/Sub + WebSocket
- **One-way monitoring**: SSE
