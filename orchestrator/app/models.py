"""Data models for Orchestrator service."""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class OperationType(str, Enum):
    """Supported mathematical operations."""
    
    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"
    POWER = "power"
    ROOT = "root"
    LOG = "log"


class TaskStatus(str, Enum):
    """Task execution status."""
    
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class CalculationRequest(BaseModel):
    """Request for calculation."""
    
    operation: OperationType
    operand1: float
    operand2: Optional[float] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "operation": "add",
                "operand1": 10.0,
                "operand2": 5.0
            }
        }


class ExpressionRequest(BaseModel):
    """Request for expression evaluation."""
    
    expression: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "expression": "2 + 3 * 4"
            }
        }


class CalculationResponse(BaseModel):
    """Response from calculation."""
    
    task_id: str
    status: TaskStatus
    result: Optional[float] = None
    error: Optional[str] = None
    node_id: Optional[str] = None


class ExpressionResponse(BaseModel):
    """Response from expression evaluation."""
    
    expression: str
    result: Optional[float] = None
    operations_count: int = 0
    success: bool = False
    error: Optional[str] = None


class Task(BaseModel):
    """Internal task representation."""
    
    task_id: str
    operation: OperationType
    operand1: float
    operand2: Optional[float] = None
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[float] = None
    error: Optional[str] = None
    assigned_node: Optional[str] = None


class TaskRequest(BaseModel):
    """Task request to be sent to a node."""
    
    task_id: str
    operation: OperationType
    operand1: float
    operand2: Optional[float] = None


class NodeInfo(BaseModel):
    """Information about connected node."""
    
    node_id: str
    connected_at: float
    is_busy: bool = False
    current_task: Optional[str] = None


class WebSocketMessage(BaseModel):
    """WebSocket message structure."""
    
    message_type: str  # "register", "task", "result", "heartbeat"
    data: dict[str, Any]

