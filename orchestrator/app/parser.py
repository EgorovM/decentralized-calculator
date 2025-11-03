"""Mathematical expression parser and evaluator."""

import re
import logging
from typing import List, Optional, Union
from dataclasses import dataclass
from enum import Enum

from .models import OperationType


logger = logging.getLogger(__name__)


class TokenType(Enum):
    """Token types for lexer."""
    
    NUMBER = "NUMBER"
    OPERATOR = "OPERATOR"
    FUNCTION = "FUNCTION"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    COMMA = "COMMA"
    EOF = "EOF"


@dataclass
class Token:
    """Token representation."""
    
    type: TokenType
    value: Union[float, str]
    position: int


class Lexer:
    """Lexical analyzer for mathematical expressions."""
    
    # Operators and their symbols
    OPERATORS = {
        '+': OperationType.ADD,
        '-': OperationType.SUBTRACT,
        '*': OperationType.MULTIPLY,
        '/': OperationType.DIVIDE,
        '^': OperationType.POWER,
        '**': OperationType.POWER,
    }
    
    # Functions
    FUNCTIONS = {
        'log': OperationType.LOG,
        'root': OperationType.ROOT,
        'sqrt': OperationType.ROOT,  # sqrt(x) = root(x, 2)
    }
    
    def __init__(self, expression: str):
        self.expression = expression.replace(' ', '')
        self.position = 0
        self.current_char = self.expression[0] if expression else None
    
    def advance(self):
        """Move to the next character."""
        self.position += 1
        if self.position >= len(self.expression):
            self.current_char = None
        else:
            self.current_char = self.expression[self.position]
    
    def peek(self, offset: int = 1) -> Optional[str]:
        """Peek ahead at the next character."""
        peek_pos = self.position + offset
        if peek_pos < len(self.expression):
            return self.expression[peek_pos]
        return None
    
    def skip_whitespace(self):
        """Skip whitespace characters."""
        while self.current_char and self.current_char.isspace():
            self.advance()
    
    def read_number(self) -> Token:
        """Read a number token."""
        start_pos = self.position
        num_str = ''
        
        while self.current_char and (self.current_char.isdigit() or self.current_char == '.'):
            num_str += self.current_char
            self.advance()
        
        try:
            value = float(num_str)
            return Token(TokenType.NUMBER, value, start_pos)
        except ValueError:
            raise ValueError(f"Invalid number at position {start_pos}: {num_str}")
    
    def read_identifier(self) -> Token:
        """Read an identifier (function name)."""
        start_pos = self.position
        identifier = ''
        
        while self.current_char and (self.current_char.isalnum() or self.current_char == '_'):
            identifier += self.current_char
            self.advance()
        
        if identifier.lower() in self.FUNCTIONS:
            return Token(TokenType.FUNCTION, identifier.lower(), start_pos)
        else:
            raise ValueError(f"Unknown function at position {start_pos}: {identifier}")
    
    def tokenize(self) -> List[Token]:
        """Tokenize the expression."""
        tokens = []
        
        while self.current_char:
            if self.current_char.isspace():
                self.skip_whitespace()
                continue
            
            if self.current_char.isdigit() or self.current_char == '.':
                tokens.append(self.read_number())
            
            elif self.current_char.isalpha():
                tokens.append(self.read_identifier())
            
            elif self.current_char == '(':
                tokens.append(Token(TokenType.LPAREN, '(', self.position))
                self.advance()
            
            elif self.current_char == ')':
                tokens.append(Token(TokenType.RPAREN, ')', self.position))
                self.advance()
            
            elif self.current_char == ',':
                tokens.append(Token(TokenType.COMMA, ',', self.position))
                self.advance()
            
            elif self.current_char in '+-*/^':
                # Check for ** operator
                if self.current_char == '*' and self.peek() == '*':
                    tokens.append(Token(TokenType.OPERATOR, '**', self.position))
                    self.advance()
                    self.advance()
                else:
                    tokens.append(Token(TokenType.OPERATOR, self.current_char, self.position))
                    self.advance()
            
            else:
                raise ValueError(f"Unexpected character at position {self.position}: {self.current_char}")
        
        tokens.append(Token(TokenType.EOF, '', self.position))
        return tokens


@dataclass
class ASTNode:
    """Abstract Syntax Tree node."""
    
    pass


@dataclass
class NumberNode(ASTNode):
    """Number literal node."""
    
    value: float


@dataclass
class BinaryOpNode(ASTNode):
    """Binary operation node."""
    
    operation: OperationType
    left: ASTNode
    right: ASTNode


@dataclass
class UnaryOpNode(ASTNode):
    """Unary operation node."""
    
    operation: OperationType
    operand: ASTNode


@dataclass
class FunctionNode(ASTNode):
    """Function call node."""
    
    function: OperationType
    arguments: List[ASTNode]


class Parser:
    """Recursive descent parser for mathematical expressions."""
    
    # Operator precedence (higher number = higher precedence)
    PRECEDENCE = {
        OperationType.ADD: 1,
        OperationType.SUBTRACT: 1,
        OperationType.MULTIPLY: 2,
        OperationType.DIVIDE: 2,
        OperationType.POWER: 3,
    }
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.position = 0
        self.current_token = tokens[0]
    
    def advance(self):
        """Move to the next token."""
        self.position += 1
        if self.position < len(self.tokens):
            self.current_token = self.tokens[self.position]
    
    def parse(self) -> ASTNode:
        """Parse the tokens into an AST."""
        if self.current_token.type == TokenType.EOF:
            raise ValueError("Empty expression")
        
        ast = self.parse_expression()
        
        if self.current_token.type != TokenType.EOF:
            raise ValueError(f"Unexpected token at position {self.current_token.position}: {self.current_token.value}")
        
        return ast
    
    def parse_expression(self) -> ASTNode:
        """Parse an expression with operator precedence."""
        return self.parse_binary_op(min_precedence=1)
    
    def parse_binary_op(self, min_precedence: int) -> ASTNode:
        """Parse binary operations with precedence climbing."""
        left = self.parse_unary()
        
        while True:
            if self.current_token.type != TokenType.OPERATOR:
                break
            
            op_symbol = self.current_token.value
            operation = Lexer.OPERATORS[op_symbol]
            precedence = self.PRECEDENCE.get(operation, 0)
            
            if precedence < min_precedence:
                break
            
            self.advance()
            
            # Right associative for power
            next_min_precedence = precedence + (1 if operation != OperationType.POWER else 0)
            right = self.parse_binary_op(next_min_precedence)
            
            left = BinaryOpNode(operation, left, right)
        
        return left
    
    def parse_unary(self) -> ASTNode:
        """Parse unary operations."""
        if self.current_token.type == TokenType.OPERATOR:
            if self.current_token.value == '-':
                self.advance()
                operand = self.parse_unary()
                # Unary minus: 0 - operand
                return BinaryOpNode(
                    OperationType.SUBTRACT,
                    NumberNode(0),
                    operand
                )
            elif self.current_token.value == '+':
                self.advance()
                return self.parse_unary()
        
        return self.parse_primary()
    
    def parse_primary(self) -> ASTNode:
        """Parse primary expressions (numbers, functions, parentheses)."""
        token = self.current_token
        
        if token.type == TokenType.NUMBER:
            self.advance()
            return NumberNode(token.value)
        
        elif token.type == TokenType.FUNCTION:
            return self.parse_function()
        
        elif token.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            
            if self.current_token.type != TokenType.RPAREN:
                raise ValueError(f"Expected ')' at position {self.current_token.position}")
            
            self.advance()
            return expr
        
        else:
            raise ValueError(f"Unexpected token at position {token.position}: {token.value}")
    
    def parse_function(self) -> ASTNode:
        """Parse function calls."""
        func_name = self.current_token.value
        function = Lexer.FUNCTIONS[func_name]
        
        self.advance()
        
        if self.current_token.type != TokenType.LPAREN:
            raise ValueError(f"Expected '(' after function at position {self.current_token.position}")
        
        self.advance()
        
        # Parse arguments
        arguments = []
        
        if self.current_token.type != TokenType.RPAREN:
            arguments.append(self.parse_expression())
            
            while self.current_token.type == TokenType.COMMA:
                self.advance()
                arguments.append(self.parse_expression())
        
        if self.current_token.type != TokenType.RPAREN:
            raise ValueError(f"Expected ')' at position {self.current_token.position}")
        
        self.advance()
        
        # Special handling for sqrt
        if func_name == 'sqrt':
            if len(arguments) != 1:
                raise ValueError("sqrt() takes exactly 1 argument")
            # sqrt(x) = root(x, 2)
            arguments.append(NumberNode(2))
        
        # Validate argument count
        if function == OperationType.LOG:
            if len(arguments) not in [1, 2]:
                raise ValueError("log() takes 1 or 2 arguments")
        elif function == OperationType.ROOT:
            if len(arguments) != 2:
                raise ValueError("root() takes exactly 2 arguments")
        
        return FunctionNode(function, arguments)


class ExpressionParser:
    """High-level expression parser."""
    
    @staticmethod
    def parse(expression: str) -> ASTNode:
        """
        Parse a mathematical expression into an AST.
        
        Args:
            expression: Mathematical expression string
            
        Returns:
            AST root node
            
        Raises:
            ValueError: If expression is invalid
        """
        try:
            logger.info(f"Parsing expression: {expression}")
            
            # Lexical analysis
            lexer = Lexer(expression)
            tokens = lexer.tokenize()
            
            logger.debug(f"Tokens: {[(t.type.value, t.value) for t in tokens]}")
            
            # Syntactic analysis
            parser = Parser(tokens)
            ast = parser.parse()
            
            logger.info("Expression parsed successfully")
            return ast
            
        except Exception as e:
            logger.error(f"Failed to parse expression: {e}")
            raise ValueError(f"Invalid expression: {e}")
    
    @staticmethod
    def validate(expression: str) -> bool:
        """
        Validate a mathematical expression.
        
        Args:
            expression: Expression to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            ExpressionParser.parse(expression)
            return True
        except Exception:
            return False

