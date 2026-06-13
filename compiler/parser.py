from __future__ import annotations

from typing import Any

from ast_nodes import (
    AccessExpression,
    ArrayExpression,
    AskStatement,
    AssignmentStatement,
    AstNode,
    BinaryExpression,
    BroStatement,
    CallExpression,
    ExpressionStatement,
    FunctionDeclaration,
    IdentifierExpression,
    IfStatement,
    LetStatement,
    LiteralExpression,
    LoopForeverStatement,
    ObjectExpression,
    ObjectProperty,
    Program,
    RepeatInStatement,
    RepeatRangeStatement,
    RepeatTimesStatement,
    ReturnStatement,
    SayStatement,
    UnaryExpression,
    WhileStatement,
)
from tokens import Token, TokenType


class ParserError(Exception):
    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def to_dict(self) -> dict[str, Any]:
        return {
            "line": self.line,
            "column": self.column,
            "message": self.message,
        }

    def __str__(self) -> str:
        return f"ParserError at {self.line}:{self.column}: {self.message}"


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.current = 0

    def parse(self) -> Program:
        statements: list[AstNode] = []
        while not self._is_at_end():
            if self._match(TokenType.SEMICOLON):
                continue
            statements.append(self._statement())
        return Program(statements)

    def _statement(self) -> AstNode:
        if self._match(TokenType.LET):
            return self._let_statement(mutable=False)
        if self._match(TokenType.MUT):
            return self._let_statement(mutable=True)
        if self._match(TokenType.FUN):
            return self._function_declaration()
        if self._match(TokenType.IF):
            return self._if_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.REPEAT):
            return self._repeat_statement()
        if self._match(TokenType.LOOP):
            return self._loop_forever_statement()
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.SAY):
            return self._say_statement()
        if self._match(TokenType.BRO):
            return self._bro_statement()
        if self._match(TokenType.ASK):
            return self._ask_statement()

        expression = self._expression()
        if self._match(TokenType.EQUAL):
            if not self._is_assignable(expression):
                token = self._previous()
                raise ParserError("Invalid assignment target", token.line, token.column)
            value = self._expression()
            self._consume(TokenType.SEMICOLON, "Expected ';' after assignment.")
            return AssignmentStatement(expression, value)

        self._consume(TokenType.SEMICOLON, "Expected ';' after expression.")
        return ExpressionStatement(expression)

    def _let_statement(self, mutable: bool) -> LetStatement:
        name = self._consume(TokenType.IDENTIFIER, "Expected variable name.")
        self._consume(TokenType.EQUAL, "Expected '=' after variable name.")
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
        return LetStatement(name.value, value, mutable=mutable)

    def _say_statement(self) -> SayStatement:
        value = self._parse_single_argument_call("say")
        self._consume(TokenType.SEMICOLON, "Expected ';' after say statement.")
        return SayStatement(value)

    def _bro_statement(self) -> BroStatement:
        value = self._parse_single_argument_call("bro")
        self._consume(TokenType.SEMICOLON, "Expected ';' after bro statement.")
        return BroStatement(value)

    def _ask_statement(self) -> AskStatement:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after ask.")
        prompt = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after ask prompt.")
        self._consume(TokenType.ARROW, "Expected '->' after ask prompt.")
        target = self._consume(TokenType.IDENTIFIER, "Expected variable name after '->'.")
        self._consume(TokenType.SEMICOLON, "Expected ';' after ask statement.")
        return AskStatement(prompt, target.value)

    def _if_statement(self) -> IfStatement:
        condition = self._expression()
        then_branch = self._block()
        else_branch = None
        if self._match(TokenType.ELSE):
            else_branch = self._block()
        self._consume(TokenType.SEMICOLON, "Expected ';' after if statement.")
        return IfStatement(condition, then_branch, else_branch)

    def _repeat_statement(self) -> AstNode:
        if self._check(TokenType.IDENTIFIER) and self._check_next(TokenType.FROM):
            iterator = self._advance().value
            self._advance()
            start = self._expression()
            self._consume(TokenType.TO, "Expected 'to' in repeat range loop.")
            end = self._expression()
            body = self._block()
            self._consume(TokenType.SEMICOLON, "Expected ';' after repeat range loop.")
            return RepeatRangeStatement(iterator, start, end, body)

        if self._check(TokenType.IDENTIFIER) and self._check_next(TokenType.IN):
            iterator = self._advance().value
            self._advance()
            iterable = self._expression()
            body = self._block()
            self._consume(TokenType.SEMICOLON, "Expected ';' after repeat-in loop.")
            return RepeatInStatement(iterator, iterable, body)

        count = self._expression()
        self._consume(TokenType.TIMES, "Expected 'times' after repeat count.")
        body = self._block()
        self._consume(TokenType.SEMICOLON, "Expected ';' after repeat-times loop.")
        return RepeatTimesStatement(count, body)

    def _while_statement(self) -> WhileStatement:
        condition = self._expression()
        body = self._block()
        self._consume(TokenType.SEMICOLON, "Expected ';' after while statement.")
        return WhileStatement(condition, body)

    def _loop_forever_statement(self) -> LoopForeverStatement:
        self._consume(TokenType.FOREVER, "Expected 'forever' after loop.")
        body = self._block()
        self._consume(TokenType.SEMICOLON, "Expected ';' after loop statement.")
        return LoopForeverStatement(body)

    def _function_declaration(self) -> FunctionDeclaration:
        name = self._consume(TokenType.IDENTIFIER, "Expected function name.")
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after function name.")
        parameters: list[str] = []
        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                parameter = self._consume(TokenType.IDENTIFIER, "Expected parameter name.")
                parameters.append(parameter.value)
                if not self._match(TokenType.COMMA):
                    break
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after parameters.")
        body = self._block()
        self._consume(TokenType.SEMICOLON, "Expected ';' after function declaration.")
        return FunctionDeclaration(name.value, parameters, body)

    def _return_statement(self) -> ReturnStatement:
        value = None
        if not self._check(TokenType.SEMICOLON):
            value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after return statement.")
        return ReturnStatement(value)

    def _block(self) -> list[AstNode]:
        self._consume(TokenType.LEFT_BRACE, "Expected '{' to start a block.")
        statements: list[AstNode] = []
        while not self._check(TokenType.RIGHT_BRACE):
            if self._is_at_end():
                token = self._previous()
                raise ParserError("Unterminated block", token.line, token.column)
            if self._match(TokenType.SEMICOLON):
                continue
            statements.append(self._statement())
        self._consume(TokenType.RIGHT_BRACE, "Expected '}' to end a block.")
        return statements

    def _parse_single_argument_call(self, name: str) -> AstNode:
        self._consume(TokenType.LEFT_PAREN, f"Expected '(' after {name}.")
        value = self._expression()
        self._consume(TokenType.RIGHT_PAREN, f"Expected ')' after {name} argument.")
        return value

    def _expression(self) -> AstNode:
        return self._or()

    def _or(self) -> AstNode:
        expression = self._and()
        while self._match(TokenType.OR):
            operator = self._previous().value
            right = self._and()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _and(self) -> AstNode:
        expression = self._equality()
        while self._match(TokenType.AND):
            operator = self._previous().value
            right = self._equality()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _equality(self) -> AstNode:
        expression = self._comparison()
        while self._match(TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL):
            operator = self._previous().value
            right = self._comparison()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _comparison(self) -> AstNode:
        expression = self._term()
        while self._match(TokenType.GREATER, TokenType.GREATER_EQUAL, TokenType.LESS, TokenType.LESS_EQUAL):
            operator = self._previous().value
            right = self._term()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _term(self) -> AstNode:
        expression = self._factor()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            operator = self._previous().value
            right = self._factor()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _factor(self) -> AstNode:
        expression = self._power()
        while self._match(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            operator = self._previous().value
            right = self._power()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _power(self) -> AstNode:
        expression = self._unary()
        if self._match(TokenType.POWER):
            operator = self._previous().value
            right = self._power()
            expression = BinaryExpression(expression, operator, right)
        return expression

    def _unary(self) -> AstNode:
        if self._match(TokenType.NOT, TokenType.MINUS, TokenType.PLUS):
            operator = self._previous().value
            operand = self._unary()
            return UnaryExpression(operator, operand)
        return self._postfix()

    def _postfix(self) -> AstNode:
        expression = self._primary()
        while True:
            if self._match(TokenType.LEFT_PAREN):
                arguments: list[AstNode] = []
                if not self._check(TokenType.RIGHT_PAREN):
                    while True:
                        arguments.append(self._expression())
                        if not self._match(TokenType.COMMA):
                            break
                self._consume(TokenType.RIGHT_PAREN, "Expected ')' after arguments.")
                expression = CallExpression(expression, arguments)
                continue

            if self._match(TokenType.DOT):
                name = self._consume(TokenType.IDENTIFIER, "Expected property name after '.'.")
                expression = AccessExpression(expression, name.value, computed=False)
                continue

            if self._match(TokenType.LEFT_BRACKET):
                index = self._expression()
                self._consume(TokenType.RIGHT_BRACKET, "Expected ']' after index expression.")
                expression = AccessExpression(expression, index, computed=True)
                continue

            break
        return expression

    def _primary(self) -> AstNode:
        if self._match(TokenType.FALSE):
            return LiteralExpression(False)
        if self._match(TokenType.TRUE):
            return LiteralExpression(True)
        if self._match(TokenType.NULL):
            return LiteralExpression(None)
        if self._match(TokenType.ANY):
            return LiteralExpression("any")
        if self._match(TokenType.INTEGER, TokenType.FLOAT, TokenType.STRING):
            return LiteralExpression(self._previous().value)
        if self._match(TokenType.IDENTIFIER):
            return IdentifierExpression(self._previous().value)
        if self._match(TokenType.LEFT_PAREN):
            expression = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "Expected ')' after expression.")
            return expression
        if self._match(TokenType.LEFT_BRACKET):
            return self._array_literal()
        if self._match(TokenType.LEFT_BRACE):
            return self._object_literal()

        token = self._peek()
        raise ParserError("Expected expression.", token.line, token.column)

    def _array_literal(self) -> ArrayExpression:
        elements: list[AstNode] = []
        if not self._check(TokenType.RIGHT_BRACKET):
            while True:
                elements.append(self._expression())
                if not self._match(TokenType.COMMA):
                    break
        self._consume(TokenType.RIGHT_BRACKET, "Expected ']' after array literal.")
        return ArrayExpression(elements)

    def _object_literal(self) -> ObjectExpression:
        properties: list[ObjectProperty] = []
        if not self._check(TokenType.RIGHT_BRACE):
            while True:
                key_token = self._advance()
                if key_token.type not in (TokenType.IDENTIFIER, TokenType.STRING):
                    raise ParserError("Expected object key.", key_token.line, key_token.column)
                self._consume(TokenType.COLON, "Expected ':' after object key.")
                value = self._expression()
                properties.append(ObjectProperty(str(key_token.value), value))
                if not self._match(TokenType.COMMA):
                    break
        self._consume(TokenType.RIGHT_BRACE, "Expected '}' after object literal.")
        return ObjectExpression(properties)

    def _is_assignable(self, expression: AstNode) -> bool:
        return isinstance(expression, (IdentifierExpression, AccessExpression))

    def _match(self, *token_types: TokenType) -> bool:
        for token_type in token_types:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _consume(self, token_type: TokenType, message: str) -> Token:
        if self._check(token_type):
            return self._advance()
        token = self._peek()
        raise ParserError(message, token.line, token.column)

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_end():
            return token_type == TokenType.EOF
        return self._peek().type == token_type

    def _check_next(self, token_type: TokenType) -> bool:
        if self.current + 1 >= len(self.tokens):
            return token_type == TokenType.EOF
        return self.tokens[self.current + 1].type == token_type

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]
