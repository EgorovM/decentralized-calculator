"""AST evaluator for distributed calculation."""

import logging
from typing import Optional

from .parser import ASTNode, NumberNode, BinaryOpNode, FunctionNode
from .websocket import NodeManager
from .models import OperationType


logger = logging.getLogger(__name__)


class ExpressionEvaluator:
    """Evaluates AST by distributing operations to nodes."""
    
    def __init__(self, node_manager: NodeManager):
        self.node_manager = node_manager
        self.operation_count = 0
    
    async def evaluate(self, node: ASTNode) -> float:
        """
        Recursively evaluate an AST node.
        
        Args:
            node: AST node to evaluate
            
        Returns:
            Evaluation result
            
        Raises:
            ValueError: If evaluation fails
        """
        if isinstance(node, NumberNode):
            return node.value
        
        elif isinstance(node, BinaryOpNode):
            return await self._evaluate_binary_op(node)
        
        elif isinstance(node, FunctionNode):
            return await self._evaluate_function(node)
        
        else:
            raise ValueError(f"Unknown node type: {type(node)}")
    
    async def _evaluate_binary_op(self, node: BinaryOpNode) -> float:
        """Evaluate a binary operation."""
        # Recursively evaluate operands
        left_value = await self.evaluate(node.left)
        right_value = await self.evaluate(node.right)
        
        self.operation_count += 1
        logger.info(
            f"Operation {self.operation_count}: "
            f"{node.operation.value}({left_value}, {right_value})"
        )
        
        # Submit task to node manager
        task = await self.node_manager.submit_task(
            operation=node.operation,
            operand1=left_value,
            operand2=right_value
        )
        
        if task.result is None:
            raise ValueError(f"Operation failed: {task.error}")
        
        logger.info(
            f"Operation {self.operation_count} completed: "
            f"result = {task.result}, node = {task.assigned_node}"
        )
        
        return task.result
    
    async def _evaluate_function(self, node: FunctionNode) -> float:
        """Evaluate a function call."""
        # Evaluate all arguments
        arg_values = []
        for arg in node.arguments:
            value = await self.evaluate(arg)
            arg_values.append(value)
        
        self.operation_count += 1
        
        # Prepare operands
        operand1 = arg_values[0] if len(arg_values) > 0 else None
        operand2 = arg_values[1] if len(arg_values) > 1 else None
        
        logger.info(
            f"Operation {self.operation_count}: "
            f"{node.function.value}({operand1}, {operand2})"
        )
        
        # Submit task to node manager
        task = await self.node_manager.submit_task(
            operation=node.function,
            operand1=operand1,
            operand2=operand2
        )
        
        if task.result is None:
            raise ValueError(f"Function failed: {task.error}")
        
        logger.info(
            f"Operation {self.operation_count} completed: "
            f"result = {task.result}, node = {task.assigned_node}"
        )
        
        return task.result
    
    def get_operation_count(self) -> int:
        """Get the number of operations performed."""
        return self.operation_count


class ExpressionExecutor:
    """High-level expression executor."""
    
    def __init__(self, node_manager: NodeManager):
        self.node_manager = node_manager
    
    async def execute(self, ast: ASTNode) -> dict:
        """
        Execute an expression AST.
        
        Args:
            ast: Abstract Syntax Tree to execute
            
        Returns:
            Dictionary with result and execution statistics
            
        Raises:
            RuntimeError: If execution fails
        """
        evaluator = ExpressionEvaluator(self.node_manager)
        
        try:
            result = await evaluator.evaluate(ast)
            
            return {
                "result": result,
                "operations_count": evaluator.get_operation_count(),
                "success": True
            }
        
        except Exception as e:
            logger.error(f"Expression execution failed: {e}")
            raise RuntimeError(f"Execution failed: {e}")

