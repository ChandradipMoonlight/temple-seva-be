"""FSM streaming service for real-time state and action updates"""
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.state_transition import StateTransition
from app.api.websocket_fsm import stream_state_transition, stream_action


class FSMStreamingService:
    """Service for streaming FSM state transitions and actions"""

    async def log_and_stream_transition(
        self,
        db: AsyncSession,
        entity_type: str,
        entity_id: int,
        from_state: str,
        to_state: str,
        transition_name: str,
        message: Optional[str] = None,
        metadata: Optional[dict] = None,
        triggered_by: Optional[int] = None,
    ) -> StateTransition:
        """
        Log state transition to database and stream to WebSocket clients
        
        Args:
            db: Database session
            entity_type: Type of entity (e.g., 'receipt', 'task')
            entity_id: ID of the entity
            from_state: Previous state
            to_state: New state
            transition_name: Name of the transition
            message: Optional message
            metadata: Optional metadata dict
            triggered_by: Optional user ID who triggered the transition
        
        Returns:
            StateTransition object
        """
        # 1. Save to database
        transition = StateTransition(
            entity_type=entity_type,
            entity_id=entity_id,
            from_state=from_state,
            to_state=to_state,
            transition_name=transition_name,
            message=message,
            metadata=metadata or {},
            triggered_by=triggered_by,
        )
        db.add(transition)
        await db.commit()
        await db.refresh(transition)

        # 2. Stream to WebSocket clients
        await stream_state_transition(
            entity_type=entity_type,
            entity_id=entity_id,
            from_state=from_state,
            to_state=to_state,
            transition_name=transition_name,
            message=message,
            metadata=metadata,
        )

        # 3. Publish to RabbitMQ (for cross-service communication)
        try:
            from app.services.queue_publisher import queue_publisher
            from app.config import get_settings

            settings = get_settings()
            if settings.MESSAGE_QUEUE_TYPE == "rabbitmq":
                await queue_publisher.publish_task(
                    task_type="fsm_event",
                    task_data={
                        "entity_type": entity_type,
                        "entity_id": entity_id,
                        "transition": transition_name,
                        "from_state": from_state,
                        "to_state": to_state,
                        "metadata": metadata or {},
                        "timestamp": transition.created_at.isoformat(),
                    },
                )
        except Exception:
            # Don't fail if RabbitMQ is unavailable
            pass

        return transition

    async def stream_action_event(
        self,
        entity_type: str,
        entity_id: int,
        action: str,
        metadata: Optional[dict] = None,
    ):
        """
        Stream an action event (not a state transition)
        
        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            action: Action name (e.g., 'ocr_start', 'validation_check')
            metadata: Optional metadata
        """
        await stream_action(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            metadata=metadata,
        )

    async def get_transition_history(
        self,
        db: AsyncSession,
        entity_type: str,
        entity_id: int,
        limit: int = 100,
    ) -> list[StateTransition]:
        """Get transition history for an entity"""
        query = (
            select(StateTransition)
            .where(
                StateTransition.entity_type == entity_type,
                StateTransition.entity_id == entity_id,
            )
            .order_by(StateTransition.created_at.desc())
            .limit(limit)
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_current_state(
        self,
        db: AsyncSession,
        entity_type: str,
        entity_id: int,
    ) -> Optional[StateTransition]:
        """Get the most recent state transition (current state)"""
        query = (
            select(StateTransition)
            .where(
                StateTransition.entity_type == entity_type,
                StateTransition.entity_id == entity_id,
            )
            .order_by(StateTransition.created_at.desc())
            .limit(1)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()


# Global instance
fsm_streaming_service = FSMStreamingService()
