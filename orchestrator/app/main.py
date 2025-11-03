"""Orchestrator service main application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .models import (
    CalculationRequest, 
    CalculationResponse, 
    ExpressionRequest,
    ExpressionResponse,
    TaskStatus
)
from .websocket import node_manager
from .parser import ExpressionParser
from .evaluator import ExpressionExecutor


# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    logger.info("Starting Orchestrator service")
    yield
    logger.info("Shutting down Orchestrator service")


# Create FastAPI app
app = FastAPI(
    title="Calculator Orchestrator",
    description="Orchestrator service for decentralized calculator",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Calculator Orchestrator",
        "status": "running",
        "nodes": node_manager.get_nodes_status()
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/nodes")
async def get_nodes():
    """Get information about connected nodes."""
    return node_manager.get_nodes_status()


@app.post("/calculate", response_model=CalculationResponse)
async def calculate(request: CalculationRequest):
    """
    Submit a calculation request.
    
    Args:
        request: Calculation request with operation and operands
        
    Returns:
        Calculation response with result
        
    Raises:
        HTTPException: If calculation fails
    """
    logger.info(
        f"Received calculation request: {request.operation} "
        f"({request.operand1}, {request.operand2})"
    )
    
    try:
        # Submit task to node manager
        task = await node_manager.submit_task(
            operation=request.operation,
            operand1=request.operand1,
            operand2=request.operand2,
            timeout=settings.node_timeout
        )
        
        return CalculationResponse(
            task_id=task.task_id,
            status=task.status,
            result=task.result,
            error=task.error,
            node_id=task.assigned_node
        )
    
    except RuntimeError as e:
        logger.error(f"Calculation failed: {e}")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/tasks/{task_id}", response_model=CalculationResponse)
async def get_task(task_id: str):
    """
    Get task status by ID.
    
    Args:
        task_id: Task identifier
        
    Returns:
        Task status and result
        
    Raises:
        HTTPException: If task not found
    """
    task = node_manager.get_task(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return CalculationResponse(
        task_id=task.task_id,
        status=task.status,
        result=task.result,
        error=task.error,
        node_id=task.assigned_node
    )


@app.post("/evaluate", response_model=ExpressionResponse)
async def evaluate_expression(request: ExpressionRequest):
    """
    Evaluate a mathematical expression.
    
    The expression is parsed and decomposed into individual operations,
    which are then distributed across available nodes for execution.
    
    Args:
        request: Expression evaluation request
        
    Returns:
        Expression evaluation result with statistics
        
    Raises:
        HTTPException: If expression is invalid or evaluation fails
        
    Examples:
        - "2 + 3 * 4" -> 14
        - "2^10 + 5" -> 1029
        - "log(100, 10) + sqrt(16)" -> 6
        - "(10 + 5) * 2 - 8 / 4" -> 28
    """
    logger.info(f"Received expression: {request.expression}")
    
    try:
        # Parse expression
        ast = ExpressionParser.parse(request.expression)
        
        # Execute expression using nodes
        executor = ExpressionExecutor(node_manager)
        result = await executor.execute(ast)
        
        return ExpressionResponse(
            expression=request.expression,
            result=result["result"],
            operations_count=result["operations_count"],
            success=True
        )
    
    except ValueError as e:
        logger.error(f"Invalid expression: {e}")
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid expression: {str(e)}"
        )
    except RuntimeError as e:
        logger.error(f"Evaluation failed: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Evaluation failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for node connections.
    
    Args:
        websocket: WebSocket connection
    """
    await node_manager.handle_websocket(websocket)


if __name__ == "__main__":
    import uvicorn
    
    # Run both HTTP and WebSocket server
    config = uvicorn.Config(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower()
    )
    server = uvicorn.Server(config)
    server.run()

