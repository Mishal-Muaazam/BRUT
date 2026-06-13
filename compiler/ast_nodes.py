from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any


class AstNode:
    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"type": self.__class__.__name__}
        for field in fields(self):
            data[field.name] = _serialize(getattr(self, field.name))
        return data


def _serialize(value: Any) -> Any:
    if isinstance(value, AstNode):
        return value.to_dict()
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if isinstance(value, tuple):
        return [_serialize(item) for item in value]
    return value


@dataclass
class Program(AstNode):
    statements: list[AstNode]


@dataclass
class LetStatement(AstNode):
    name: str
    value: AstNode
    mutable: bool = False


@dataclass
class AssignmentStatement(AstNode):
    target: AstNode
    value: AstNode


@dataclass
class SayStatement(AstNode):
    value: AstNode


@dataclass
class BroStatement(AstNode):
    value: AstNode


@dataclass
class AskStatement(AstNode):
    prompt: AstNode
    target: str


@dataclass
class IfStatement(AstNode):
    condition: AstNode
    then_branch: list[AstNode]
    else_branch: list[AstNode] | None = None


@dataclass
class RepeatTimesStatement(AstNode):
    count: AstNode
    body: list[AstNode]


@dataclass
class RepeatRangeStatement(AstNode):
    iterator: str
    start: AstNode
    end: AstNode
    body: list[AstNode]


@dataclass
class RepeatInStatement(AstNode):
    iterator: str
    iterable: AstNode
    body: list[AstNode]


@dataclass
class WhileStatement(AstNode):
    condition: AstNode
    body: list[AstNode]


@dataclass
class LoopForeverStatement(AstNode):
    body: list[AstNode]


@dataclass
class FunctionDeclaration(AstNode):
    name: str
    parameters: list[str]
    body: list[AstNode]


@dataclass
class ReturnStatement(AstNode):
    value: AstNode | None


@dataclass
class ExpressionStatement(AstNode):
    expression: AstNode


@dataclass
class BinaryExpression(AstNode):
    left: AstNode
    operator: str
    right: AstNode


@dataclass
class UnaryExpression(AstNode):
    operator: str
    operand: AstNode


@dataclass
class LiteralExpression(AstNode):
    value: Any


@dataclass
class IdentifierExpression(AstNode):
    name: str


@dataclass
class CallExpression(AstNode):
    callee: AstNode
    arguments: list[AstNode]


@dataclass
class ArrayExpression(AstNode):
    elements: list[AstNode]


@dataclass
class ObjectProperty(AstNode):
    key: str
    value: AstNode


@dataclass
class ObjectExpression(AstNode):
    properties: list[ObjectProperty]


@dataclass
class AccessExpression(AstNode):
    target: AstNode
    property: AstNode | str
    computed: bool = False
