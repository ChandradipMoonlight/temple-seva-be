"""State transition history model for FSM"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Text
from sqlmodel import Column, Field, SQLModel


class StateTransition(SQLModel, table=True):
    """State transition history for FSM tracking"""

    __tablename__ = "state_transitions"

    id: Optional[int] = Field(default=None, primary_key=True, index=True)
    entity_type: str = Field(max_length=50, index=True)  # 'receipt', 'task', 'donation', etc.
    entity_id: int = Field(index=True)
    from_state: str = Field(max_length=50, index=True)
    to_state: str = Field(max_length=50, index=True)
    transition_name: str = Field(max_length=100, index=True)
    message: Optional[str] = Field(default=None, sa_column=Column(Text))
    metadata: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    triggered_by: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<StateTransition(id={self.id}, {self.entity_type}:{self.entity_id}, {self.from_state}→{self.to_state})>"
