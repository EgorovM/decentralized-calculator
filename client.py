#!/usr/bin/env python3
"""Test client for decentralized calculator."""

import asyncio
import argparse
import sys
from typing import Optional

import aiohttp


class CalculatorClient:
    """Client for interacting with the calculator orchestrator."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
    
    async def calculate(
        self,
        operation: str,
        operand1: float,
        operand2: Optional[float] = None
    ) -> dict:
        """
        Perform a calculation.
        
        Args:
            operation: Operation to perform (add, subtract, multiply, divide, power, root, log)
            operand1: First operand
            operand2: Second operand (optional for log)
            
        Returns:
            Calculation result
        """
        async with aiohttp.ClientSession() as session:
            payload = {
                "operation": operation,
                "operand1": operand1,
                "operand2": operand2
            }
            
            async with session.post(
                f"{self.base_url}/calculate",
                json=payload
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error = await response.text()
                    raise Exception(f"Request failed: {error}")
    
    async def get_nodes_status(self) -> dict:
        """Get status of all connected nodes."""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/nodes") as response:
                return await response.json()
    
    async def get_task_status(self, task_id: str) -> dict:
        """Get status of a specific task."""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/tasks/{task_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Task not found: {task_id}")
    
    async def evaluate_expression(self, expression: str) -> dict:
        """
        Evaluate a mathematical expression.
        
        Args:
            expression: Mathematical expression string
            
        Returns:
            Evaluation result with statistics
        """
        async with aiohttp.ClientSession() as session:
            payload = {"expression": expression}
            
            async with session.post(
                f"{self.base_url}/evaluate",
                json=payload
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error = await response.text()
                    raise Exception(f"Request failed: {error}")


async def interactive_mode(client: CalculatorClient):
    """Run interactive calculator mode."""
    print("=== Децентрализованный Калькулятор ===")
    print("Режимы работы:")
    print("  1. Выражение - введите математическое выражение (например: 2 + 3 * 4)")
    print("  2. Операция  - выполните одну операцию")
    print()
    print("Доступные операции:")
    print("  add        - Сложение")
    print("  subtract   - Вычитание")
    print("  multiply   - Умножение")
    print("  divide     - Деление")
    print("  power (^)  - Возведение в степень")
    print("  root       - Корень n-й степени")
    print("  log        - Логарифм")
    print("  sqrt       - Квадратный корень")
    print()
    print("Команды:")
    print("  nodes      - Показать статус нод")
    print("  exit       - Выход")
    print()
    
    while True:
        try:
            command = input("Введите выражение, команду или операцию: ").strip()
            
            if not command:
                continue
            
            command_lower = command.lower()
            
            if command_lower == "exit":
                print("Выход...")
                break
            
            elif command_lower == "nodes":
                status = await client.get_nodes_status()
                print(f"\nСтатус нод:")
                print(f"  Всего нод: {status['total_nodes']}")
                print(f"  Доступных: {status['available_nodes']}")
                print(f"  Занятых: {status['busy_nodes']}")
                if status['nodes']:
                    print("\nДетали:")
                    for node_id, info in status['nodes'].items():
                        status_str = "занят" if info['is_busy'] else "доступен"
                        print(f"    {node_id}: {status_str}")
                print()
            
            elif command_lower in ["add", "subtract", "multiply", "divide", "power", "root", "log"]:
                operand1 = float(input("Операнд 1: "))
                
                if command_lower == "log":
                    has_base = input("Указать основание логарифма? (y/n): ").strip().lower()
                    if has_base == "y":
                        operand2 = float(input("Основание: "))
                    else:
                        operand2 = None
                else:
                    operand2 = float(input("Операнд 2: "))
                
                print(f"\nВыполняется {command_lower}({operand1}, {operand2})...")
                result = await client.calculate(command_lower, operand1, operand2)
                
                if result['status'] == 'completed':
                    print(f"✓ Результат: {result['result']}")
                    print(f"  (выполнено на {result['node_id']})")
                else:
                    print(f"✗ Ошибка: {result.get('error', 'Unknown error')}")
                print()
            
            else:
                # Try to evaluate as expression
                print(f"\nВыполняется выражение: {command}")
                result = await client.evaluate_expression(command)
                
                if result['success']:
                    print(f"✓ Результат: {result['result']}")
                    print(f"  Операций выполнено: {result['operations_count']}")
                else:
                    print(f"✗ Ошибка: {result.get('error', 'Unknown error')}")
                print()
        
        except KeyboardInterrupt:
            print("\nВыход...")
            break
        except Exception as e:
            print(f"Ошибка: {e}\n")


async def single_calculation(
    client: CalculatorClient,
    operation: str,
    operand1: float,
    operand2: Optional[float]
):
    """Perform a single calculation."""
    try:
        result = await client.calculate(operation, operand1, operand2)
        
        if result['status'] == 'completed':
            print(f"Result: {result['result']}")
            print(f"Node: {result['node_id']}")
            return 0
        else:
            print(f"Error: {result.get('error', 'Unknown error')}", file=sys.stderr)
            return 1
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


async def run_tests(client: CalculatorClient):
    """Run a series of test calculations."""
    # Single operation tests
    single_tests = [
        ("add", 10, 5, 15),
        ("subtract", 10, 5, 5),
        ("multiply", 10, 5, 50),
        ("divide", 10, 5, 2),
        ("power", 2, 3, 8),
        ("root", 8, 3, 2),
        ("log", 100, 10, 2),
        ("log", 2.718281828459045, None, 1.0),  # ln(e) ≈ 1
    ]
    
    # Expression tests
    expression_tests = [
        ("2 + 3", 5),
        ("10 - 4", 6),
        ("5 * 6", 30),
        ("20 / 4", 5),
        ("2 + 3 * 4", 14),  # Order of operations
        ("(2 + 3) * 4", 20),  # Parentheses
        ("2^10", 1024),  # Power
        ("2**10", 1024),  # Power alternative syntax
        ("100 / 10 + 5 * 2", 20),  # Mixed operations
        ("sqrt(16)", 4),  # Square root
        ("root(27, 3)", 3),  # Cube root
        ("log(100, 10)", 2),  # Log base 10
        ("2 * 3 + 4 * 5", 26),  # Multiple operations
        ("(10 + 5) * (20 - 15)", 75),  # Nested parentheses
    ]
    
    print("=== Запуск тестов ===\n")
    
    passed = 0
    failed = 0
    
    # Test single operations
    print("--- Тесты одиночных операций ---\n")
    for operation, op1, op2, expected in single_tests:
        try:
            op2_str = f", {op2}" if op2 is not None else ""
            print(f"Тест: {operation}({op1}{op2_str}) = {expected}")
            
            result = await client.calculate(operation, op1, op2)
            
            if result['status'] == 'completed':
                actual = result['result']
                if abs(actual - expected) < 0.0001:  # Учитываем погрешность для float
                    print(f"  ✓ Пройден (результат: {actual})\n")
                    passed += 1
                else:
                    print(f"  ✗ Не пройден (ожидалось {expected}, получено {actual})\n")
                    failed += 1
            else:
                print(f"  ✗ Ошибка: {result.get('error')}\n")
                failed += 1
        
        except Exception as e:
            print(f"  ✗ Исключение: {e}\n")
            failed += 1
    
    # Test expressions
    print("\n--- Тесты выражений ---\n")
    for expression, expected in expression_tests:
        try:
            print(f"Тест: {expression} = {expected}")
            
            result = await client.evaluate_expression(expression)
            
            if result['success']:
                actual = result['result']
                if abs(actual - expected) < 0.0001:  # Учитываем погрешность для float
                    print(f"  ✓ Пройден (результат: {actual}, операций: {result['operations_count']})\n")
                    passed += 1
                else:
                    print(f"  ✗ Не пройден (ожидалось {expected}, получено {actual})\n")
                    failed += 1
            else:
                print(f"  ✗ Ошибка: {result.get('error')}\n")
                failed += 1
        
        except Exception as e:
            print(f"  ✗ Исключение: {e}\n")
            failed += 1
    
    print(f"=== Результаты ===")
    print(f"Пройдено: {passed}/{passed + failed}")
    print(f"Провалено: {failed}/{passed + failed}")
    
    return 0 if failed == 0 else 1


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Calculator client")
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="Orchestrator URL"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Interactive mode
    subparsers.add_parser("interactive", help="Interactive mode")
    
    # Single calculation
    calc_parser = subparsers.add_parser("calc", help="Perform a calculation")
    calc_parser.add_argument("operation", help="Operation to perform")
    calc_parser.add_argument("operand1", type=float, help="First operand")
    calc_parser.add_argument("operand2", type=float, nargs="?", help="Second operand")
    
    # Test mode
    subparsers.add_parser("test", help="Run tests")
    
    # Nodes status
    subparsers.add_parser("nodes", help="Show nodes status")
    
    args = parser.parse_args()
    
    client = CalculatorClient(args.url)
    
    if args.command == "interactive" or args.command is None:
        return await interactive_mode(client)
    
    elif args.command == "calc":
        return await single_calculation(
            client,
            args.operation,
            args.operand1,
            args.operand2
        )
    
    elif args.command == "test":
        return await run_tests(client)
    
    elif args.command == "nodes":
        status = await client.get_nodes_status()
        print("Nodes status:")
        print(f"  Total: {status['total_nodes']}")
        print(f"  Available: {status['available_nodes']}")
        print(f"  Busy: {status['busy_nodes']}")
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

