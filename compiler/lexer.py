from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tokens import Token, TokenType


class LexicalError(Exception):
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
        return f"LexicalError at {self.line}:{self.column}: {self.message}"


KEYWORDS: dict[str, TokenType] = {
    "let": TokenType.LET,
    "mut": TokenType.MUT,
    "fun": TokenType.FUN,
    "return": TokenType.RETURN,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "repeat": TokenType.REPEAT,
    "loop": TokenType.LOOP,
    "forever": TokenType.FOREVER,
    "times": TokenType.TIMES,
    "from": TokenType.FROM,
    "to": TokenType.TO,
    "in": TokenType.IN,
    "say": TokenType.SAY,
    "ask": TokenType.ASK,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "null": TokenType.NULL,
    "any": TokenType.ANY,
}


@dataclass
class _MatchResult:
    type: TokenType
    value: Any
    length: int


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []

    def tokenize(self) -> list[Token]:
        while not self._at_end():
            char = self._current_char()

            if char in " \t\r":
                self._advance()
                continue

            if char == "\n":
                self._advance_line()
                continue

            if char == "/" and self._peek() == "/":
                self._skip_comment()
                continue

            special = self._match_special_value()
            if special is not None:
                self._emit(special.type, special.value, special.length)
                continue

            if char.isdigit():
                self._scan_number()
                continue

            if self._is_identifier_start(char):
                self._scan_identifier_or_keyword()
                continue

            if char in ('"', "'"):
                self._scan_string(char)
                continue

            if self._scan_operator_or_symbol():
                continue

            raise LexicalError(f"Unexpected character {char!r}", self.line, self.column)

        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens

    def _at_end(self) -> bool:
        return self.position >= self.length

    def _current_char(self) -> str:
        return self.source[self.position]

    def _peek(self, offset: int = 1) -> str | None:
        index = self.position + offset
        if index >= self.length:
            return None
        return self.source[index]

    def _advance(self) -> str:
        char = self.source[self.position]
        self.position += 1
        self.column += 1
        return char

    def _advance_line(self) -> None:
        self.position += 1
        self.line += 1
        self.column = 1

    def _emit(self, token_type: TokenType, value: Any, length: int) -> None:
        token = Token(token_type, value, self.line, self.column)
        self.tokens.append(token)
        for _ in range(length):
            if self._at_end():
                break
            if self.source[self.position] == "\n":
                self._advance_line()
            else:
                self.position += 1
                self.column += 1

    def _skip_comment(self) -> None:
        while not self._at_end() and self._current_char() != "\n":
            self._advance()

    def _is_identifier_start(self, char: str) -> bool:
        return char.isalpha() or char == "_"

    def _is_identifier_part(self, char: str) -> bool:
        return char.isalnum() or char == "_"

    def _match_special_value(self) -> _MatchResult | None:
        for text, token_type, value in (
            ("aura.true", TokenType.TRUE, True),
            ("aura.false", TokenType.FALSE, False),
        ):
            if self.source.startswith(text, self.position):
                next_char = self._peek(len(text))
                if next_char is None or not self._is_identifier_part(next_char):
                    return _MatchResult(token_type, value, len(text))
        return None

    def _scan_identifier_or_keyword(self) -> None:
        start_line = self.line
        start_column = self.column
        start = self.position

        self._advance()
        while not self._at_end() and self._is_identifier_part(self._current_char()):
            self._advance()

        text = self.source[start:self.position]
        token_type = KEYWORDS.get(text)
        if text == "bro":
            token_type = TokenType.BRO

        if token_type is None:
            self.tokens.append(Token(TokenType.IDENTIFIER, text, start_line, start_column))
            return

        value: Any = text
        if token_type == TokenType.NULL:
            value = None
        elif token_type == TokenType.ANY:
            value = "any"
        self.tokens.append(Token(token_type, value, start_line, start_column))

    def _scan_number(self) -> None:
        start_line = self.line
        start_column = self.column
        start = self.position

        while not self._at_end() and self._current_char().isdigit():
            self._advance()

        is_float = False
        if not self._at_end() and self._current_char() == "." and self._peek() is not None and self._peek().isdigit():
            is_float = True
            self._advance()
            while not self._at_end() and self._current_char().isdigit():
                self._advance()

        text = self.source[start:self.position]
        value = float(text) if is_float else int(text)
        token_type = TokenType.FLOAT if is_float else TokenType.INTEGER
        self.tokens.append(Token(token_type, value, start_line, start_column))

    def _scan_string(self, quote: str) -> None:
        start_line = self.line
        start_column = self.column
        self._advance()
        characters: list[str] = []

        while not self._at_end():
            char = self._current_char()
            if char == quote:
                self._advance()
                self.tokens.append(Token(TokenType.STRING, "".join(characters), start_line, start_column))
                return
            if char == "\\":
                self._advance()
                if self._at_end():
                    break
                escape = self._current_char()
                mapping = {
                    "n": "\n",
                    "t": "\t",
                    "r": "\r",
                    "\\": "\\",
                    '"': '"',
                    "'": "'",
                }
                characters.append(mapping.get(escape, escape))
                self._advance()
                continue
            if char == "\n":
                raise LexicalError("Unterminated string literal", start_line, start_column)
            characters.append(char)
            self._advance()

        raise LexicalError("Unterminated string literal", start_line, start_column)

    def _scan_operator_or_symbol(self) -> bool:
        start_line = self.line
        start_column = self.column
        char = self._current_char()
        next_char = self._peek()

        two_char_tokens = {
            "**": (TokenType.POWER, "**"),
            "==": (TokenType.EQUAL_EQUAL, "=="),
            "!=": (TokenType.BANG_EQUAL, "!="),
            ">=": (TokenType.GREATER_EQUAL, ">="),
            "<=": (TokenType.LESS_EQUAL, "<="),
            "->": (TokenType.ARROW, "->"),
        }
        pair = f"{char}{next_char}" if next_char is not None else None
        if pair in two_char_tokens:
            token_type, value = two_char_tokens[pair]
            self.tokens.append(Token(token_type, value, start_line, start_column))
            self._advance()
            self._advance()
            return True

        single_char_tokens = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
            ">": TokenType.GREATER,
            "<": TokenType.LESS,
            "=": TokenType.EQUAL,
            "(": TokenType.LEFT_PAREN,
            ")": TokenType.RIGHT_PAREN,
            "{": TokenType.LEFT_BRACE,
            "}": TokenType.RIGHT_BRACE,
            "[": TokenType.LEFT_BRACKET,
            "]": TokenType.RIGHT_BRACKET,
            ";": TokenType.SEMICOLON,
            ",": TokenType.COMMA,
            ".": TokenType.DOT,
            ":": TokenType.COLON,
        }
        token_type = single_char_tokens.get(char)
        if token_type is None:
            return False

        self.tokens.append(Token(token_type, char, start_line, start_column))
        self._advance()
        return True
