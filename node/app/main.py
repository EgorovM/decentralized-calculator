"""Node service main application."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import websockets
import json

from .config import settings
from .models import TaskRequest, TaskResult, WebSocketMessage
from .calculator import Calculator


# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global calculator instance
calculator = Calculator()

# WebSocket connection to orchestrator
ws_connection: WebSocket | None = None
is_running = True


async def connect_to_orchestrator():
    """Maintain connection to orchestrator with automatic reconnection."""
    reconnect_attempts = 0
    
    while is_running and reconnect_attempts < settings.max_reconnect_attempts:
        try:
            logger.info(
                f"Connecting to orchestrator at {settings.orchestrator_ws_url}"
            )
            
            async with websockets.connect(settings.orchestrator_ws_url) as websocket:
                reconnect_attempts = 0  # Reset on successful connection
                logger.info("Connected to orchestrator")
                
                # Send registration message
                registration = WebSocketMessage(
                    message_type="register",
                    data={"node_id": settings.node_id}
                )
                await websocket.send(registration.model_dump_json())
                logger.info(f"Registered as {settings.node_id}")
                
                # Start heartbeat task
                heartbeat_task = asyncio.create_task(
                    send_heartbeat(websocket)
                )
                
                try:
                    # Listen for tasks from orchestrator
                    async for message in websocket:
                        await handle_orchestrator_message(websocket, message)
                finally:
                    heartbeat_task.cancel()
                    try:
                        await heartbeat_task
                    except asyncio.CancelledError:
                        pass
                        
        except websockets.exceptions.WebSocketException as e:
            reconnect_attempts += 1
            logger.error(
                f"WebSocket connection error: {e}. "
                f"Reconnecting in {settings.reconnect_interval}s "
                f"(attempt {reconnect_attempts}/{settings.max_reconnect_attempts})"
            )
            await asyncio.sleep(settings.reconnect_interval)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            reconnect_attempts += 1
            await asyncio.sleep(settings.reconnect_interval)
    
    if reconnect_attempts >= settings.max_reconnect_attempts:
        logger.error("Max reconnection attempts reached. Giving up.")


async def send_heartbeat(websocket):
    """Send periodic heartbeat to orchestrator."""
    while True:
        try:
            heartbeat = WebSocketMessage(
                message_type="heartbeat",
                data={"node_id": settings.node_id}
            )
            await websocket.send(heartbeat.model_dump_json())
            await asyncio.sleep(10)  # Send heartbeat every 10 seconds
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error sending heartbeat: {e}")
            break


async def handle_orchestrator_message(websocket, message: str):
    """Handle incoming message from orchestrator."""
    try:
        data = json.loads(message)
        msg = WebSocketMessage(**data)
        
        if msg.message_type == "task":
            # Process task
            task = TaskRequest(**msg.data)
            logger.info(f"Received task: {task.task_id}")
            
            result = await process_task(task)
            
            # Send result back to orchestrator
            response = WebSocketMessage(
                message_type="result",
                data=result.model_dump()
            )
            await websocket.send(response.model_dump_json())
            logger.info(f"Sent result for task: {task.task_id}")
            
    except Exception as e:
        logger.error(f"Error handling message: {e}")


async def process_task(task: TaskRequest) -> TaskResult:
    """Process a calculation task."""
    try:
        result = calculator.calculate(
            task.operation,
            task.operand1,
            task.operand2
        )
        
        return TaskResult(
            task_id=task.task_id,
            success=True,
            result=result
        )
        
    except Exception as e:
        logger.error(f"Task {task.task_id} failed: {e}")
        return TaskResult(
            task_id=task.task_id,
            success=False,
            error=str(e)
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    logger.info(f"Starting Node service: {settings.node_id}")
    
    # Start orchestrator connection in background
    orchestrator_task = asyncio.create_task(connect_to_orchestrator())
    
    yield
    
    # Shutdown
    logger.info("Shutting down Node service")
    global is_running
    is_running = False
    orchestrator_task.cancel()
    try:
        await orchestrator_task
    except asyncio.CancelledError:
        pass


# Create FastAPI app
app = FastAPI(
    title="Calculator Node",
    description="Node service for decentralized calculator",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Calculator Node",
        "node_id": settings.node_id,
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "node_id": settings.node_id
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower()
    )

