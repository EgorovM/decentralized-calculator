"""Data models for Node service."""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel


class OperationType(str, Enum):
    """Supported mathematical operations."""
    
    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"
    POWER = "power"
    ROOT = "root"
    LOG = "log"


class TaskRequest(BaseModel):
    """Task request from orchestrator."""
    
    task_id: str
    operation: OperationType
    operand1: float
    operand2: Optional[float] = None


class TaskResult(BaseModel):
    """Task execution result."""
    
    task_id: str
    success: bool
    result: Optional[float] = None
    error: Optional[str] = None


class WebSocketMessage(BaseModel):
    """WebSocket message structure."""
    
    message_type: str  # "register", "task", "result", "heartbeat"
    data: dict[str, Any]

