"""Mathematical operations calculator."""

import math
import logging
from typing import Optional

from .models import OperationType


logger = logging.getLogger(__name__)


class Calculator:
    """Calculator for performing mathematical operations."""
    
    @staticmethod
    def calculate(
        operation: OperationType,
        operand1: float,
        operand2: Optional[float] = None
    ) -> float:
        """
        Perform a mathematical operation.
        
        Args:
            operation: Type of operation to perform
            operand1: First operand
            operand2: Second operand (optional for some operations)
            
        Returns:
            Result of the calculation
            
        Raises:
            ValueError: If invalid operands or operation
            ZeroDivisionError: If division by zero
        """
        logger.info(
            f"Calculating: {operation.value}({operand1}, {operand2})"
        )
        
        try:
            if operation == OperationType.ADD:
                if operand2 is None:
                    raise ValueError("Second operand required for addition")
                return operand1 + operand2
            
            elif operation == OperationType.SUBTRACT:
                if operand2 is None:
                    raise ValueError("Second operand required for subtraction")
                return operand1 - operand2
            
            elif operation == OperationType.MULTIPLY:
                if operand2 is None:
                    raise ValueError("Second operand required for multiplication")
                return operand1 * operand2
            
            elif operation == OperationType.DIVIDE:
                if operand2 is None:
                    raise ValueError("Second operand required for division")
                if operand2 == 0:
                    raise ZeroDivisionError("Division by zero")
                return operand1 / operand2
            
            elif operation == OperationType.POWER:
                if operand2 is None:
                    raise ValueError("Second operand required for power operation")
                return operand1 ** operand2
            
            elif operation == OperationType.ROOT:
                if operand2 is None:
                    raise ValueError("Second operand required for root operation")
                if operand2 == 0:
                    raise ValueError("Root degree cannot be zero")
                # n-th root: operand1 ** (1/operand2)
                return operand1 ** (1 / operand2)
            
            elif operation == OperationType.LOG:
                if operand2 is None:
                    # Natural logarithm
                    if operand1 <= 0:
                        raise ValueError("Logarithm argument must be positive")
                    return math.log(operand1)
                else:
                    # Logarithm with base operand2
                    if operand1 <= 0:
                        raise ValueError("Logarithm argument must be positive")
                    if operand2 <= 0 or operand2 == 1:
                        raise ValueError("Logarithm base must be positive and not equal to 1")
                    return math.log(operand1, operand2)
            
            else:
                raise ValueError(f"Unsupported operation: {operation}")
                
        except (ValueError, ZeroDivisionError) as e:
            logger.error(f"Calculation error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during calculation: {str(e)}")
            raise ValueError(f"Calculation failed: {str(e)}")

