"""WebSocket connection management for nodes."""

import asyncio
import logging
import time
import uuid
from typing import Dict, Optional

from fastapi import WebSocket, WebSocketDisconnect
import json

from .models import (
    WebSocketMessage,
    NodeInfo,
    Task,
    TaskStatus,
    TaskRequest,
    OperationType
)


logger = logging.getLogger(__name__)


class NodeManager:
    """Manages WebSocket connections to calculator nodes."""
    
    def __init__(self):
        self.nodes: Dict[str, WebSocket] = {}
        self.node_info: Dict[str, NodeInfo] = {}
        self.tasks: Dict[str, Task] = {}
        self.task_futures: Dict[str, asyncio.Future] = {}
        self._lock = asyncio.Lock()
    
    async def register_node(self, node_id: str, websocket: WebSocket):
        """Register a new node connection."""
        async with self._lock:
            self.nodes[node_id] = websocket
            self.node_info[node_id] = NodeInfo(
                node_id=node_id,
                connected_at=time.time(),
                is_busy=False
            )
        logger.info(f"Node registered: {node_id}")
    
    async def unregister_node(self, node_id: str):
        """Unregister a node and mark its tasks as failed."""
        async with self._lock:
            if node_id in self.nodes:
                del self.nodes[node_id]
            
            if node_id in self.node_info:
                # Handle any tasks assigned to this node
                node = self.node_info[node_id]
                if node.current_task:
                    task = self.tasks.get(node.current_task)
                    if task and task.status == TaskStatus.IN_PROGRESS:
                        task.status = TaskStatus.FAILED
                        task.error = f"Node {node_id} disconnected"
                        
                        # Complete the future if it exists
                        if node.current_task in self.task_futures:
                            future = self.task_futures[node.current_task]
                            if not future.done():
                                future.set_result(task)
                
                del self.node_info[node_id]
        
        logger.info(f"Node unregistered: {node_id}")
    
    async def get_available_node(self) -> Optional[str]:
        """Get an available (not busy) node."""
        async with self._lock:
            for node_id, info in self.node_info.items():
                if not info.is_busy:
                    return node_id
        return None
    
    async def submit_task(
        self,
        operation: OperationType,
        operand1: float,
        operand2: Optional[float] = None,
        timeout: int = 30
    ) -> Task:
        """
        Submit a task to an available node.
        
        Args:
            operation: Mathematical operation to perform
            operand1: First operand
            operand2: Second operand (optional)
            timeout: Task timeout in seconds
            
        Returns:
            Completed Task object
            
        Raises:
            RuntimeError: If no nodes are available or task times out
        """
        # Create task
        task_id = str(uuid.uuid4())
        task = Task(
            task_id=task_id,
            operation=operation,
            operand1=operand1,
            operand2=operand2,
            status=TaskStatus.PENDING
        )
        
        async with self._lock:
            self.tasks[task_id] = task
        
        # Get available node
        node_id = await self.get_available_node()
        if not node_id:
            task.status = TaskStatus.FAILED
            task.error = "No available nodes"
            raise RuntimeError("No available nodes")
        
        # Mark node as busy
        async with self._lock:
            self.node_info[node_id].is_busy = True
            self.node_info[node_id].current_task = task_id
            task.status = TaskStatus.IN_PROGRESS
            task.assigned_node = node_id
        
        logger.info(f"Assigned task {task_id} to node {node_id}")
        
        # Create future for result
        future = asyncio.Future()
        self.task_futures[task_id] = future
        
        try:
            # Send task to node
            websocket = self.nodes[node_id]
            message = WebSocketMessage(
                message_type="task",
                data=TaskRequest(
                    task_id=task_id,
                    operation=operation,
                    operand1=operand1,
                    operand2=operand2
                ).model_dump()
            )
            await websocket.send_json(message.model_dump())
            
            # Wait for result with timeout
            completed_task = await asyncio.wait_for(future, timeout=timeout)
            return completed_task
            
        except asyncio.TimeoutError:
            logger.error(f"Task {task_id} timed out")
            task.status = TaskStatus.FAILED
            task.error = "Task timeout"
            raise RuntimeError("Task timeout")
        
        finally:
            # Mark node as available
            async with self._lock:
                if node_id in self.node_info:
                    self.node_info[node_id].is_busy = False
                    self.node_info[node_id].current_task = None
            
            # Clean up future
            if task_id in self.task_futures:
                del self.task_futures[task_id]
    
    async def handle_task_result(self, result_data: dict):
        """Handle task result from a node."""
        task_id = result_data.get("task_id")
        
        if not task_id or task_id not in self.tasks:
            logger.warning(f"Received result for unknown task: {task_id}")
            return
        
        task = self.tasks[task_id]
        
        if result_data.get("success"):
            task.status = TaskStatus.COMPLETED
            task.result = result_data.get("result")
            logger.info(f"Task {task_id} completed successfully")
        else:
            task.status = TaskStatus.FAILED
            task.error = result_data.get("error", "Unknown error")
            logger.error(f"Task {task_id} failed: {task.error}")
        
        # Complete the future
        if task_id in self.task_futures:
            future = self.task_futures[task_id]
            if not future.done():
                future.set_result(task)
    
    async def handle_websocket(self, websocket: WebSocket, node_id: Optional[str] = None):
        """Handle WebSocket connection from a node."""
        await websocket.accept()
        current_node_id = node_id
        
        try:
            while True:
                # Receive message
                data = await websocket.receive_text()
                message_data = json.loads(data)
                message = WebSocketMessage(**message_data)
                
                if message.message_type == "register":
                    # Node registration
                    current_node_id = message.data.get("node_id")
                    if current_node_id:
                        await self.register_node(current_node_id, websocket)
                    else:
                        logger.warning("Registration without node_id")
                
                elif message.message_type == "result":
                    # Task result
                    await self.handle_task_result(message.data)
                
                elif message.message_type == "heartbeat":
                    # Heartbeat - just log it
                    logger.debug(f"Heartbeat from {message.data.get('node_id')}")
                
                else:
                    logger.warning(f"Unknown message type: {message.message_type}")
        
        except WebSocketDisconnect:
            logger.info(f"Node {current_node_id} disconnected")
        except Exception as e:
            logger.error(f"Error handling WebSocket: {e}")
        finally:
            if current_node_id:
                await self.unregister_node(current_node_id)
    
    def get_nodes_status(self) -> Dict:
        """Get status of all connected nodes."""
        return {
            "total_nodes": len(self.nodes),
            "available_nodes": sum(1 for n in self.node_info.values() if not n.is_busy),
            "busy_nodes": sum(1 for n in self.node_info.values() if n.is_busy),
            "nodes": {
                node_id: {
                    "is_busy": info.is_busy,
                    "current_task": info.current_task,
                    "connected_at": info.connected_at
                }
                for node_id, info in self.node_info.items()
            }
        }
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Get task by ID."""
        return self.tasks.get(task_id)


# Global node manager instance
node_manager = NodeManager()

