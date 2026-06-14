from __future__ import annotations

from ast_nodes import (
    Program,
    LetStatement,
    AssignmentStatement,
    SayStatement,
    BroStatement,
    AskStatement,
    IfStatement,
    RepeatTimesStatement,
    RepeatRangeStatement,
    RepeatInStatement,
    WhileStatement,
    LoopForeverStatement,
    FunctionDeclaration,
    ReturnStatement,
    ExpressionStatement,
    BinaryExpression,
    UnaryExpression,
    LiteralExpression,
    IdentifierExpression,
    CallExpression,
    ArrayExpression,
    ObjectExpression,
    AccessExpression,
)


class PythonCodegenError(Exception):
    pass


class PythonCodeGenerator:
    def __init__(self):
        self.lines = []
        self.indent_level = 0

    def generate(self, program):
        self.lines = []
        self.indent_level = 0
        self.visit(program)
        return "\n".join(self.lines) + "\n"

    def emit(self, line=""):
        self.lines.append(("    " * self.indent_level) + line)

    def visit_block(self, statements):
        if not statements:
            self.emit("pass")
            return

        for statement in statements:
            self.visit(statement)

    def visit(self, node):
        if isinstance(node, Program):
            for statement in node.statements:
                self.visit(statement)

        elif isinstance(node, LetStatement):
            self.emit(f"{node.name} = {self.expr(node.value)}")

        elif isinstance(node, AssignmentStatement):
            self.emit(f"{self.expr(node.target)} = {self.expr(node.value)}")

        elif isinstance(node, SayStatement):
            self.emit(f"print({self.expr(node.value)})")

        elif isinstance(node, BroStatement):
            self.emit(f"print({self.expr(node.value)})")

        elif isinstance(node, AskStatement):
            self.emit(f"{node.target} = input({self.expr(node.prompt)})")

        elif isinstance(node, IfStatement):
            self.emit(f"if {self.expr(node.condition)}:")
            self.indent_level += 1
            self.visit_block(node.then_branch)
            self.indent_level -= 1

            if node.else_branch is not None:
                self.emit("else:")
                self.indent_level += 1
                self.visit_block(node.else_branch)
                self.indent_level -= 1

        elif isinstance(node, RepeatTimesStatement):
            self.emit(f"for _ in range({self.expr(node.count)}):")
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, RepeatRangeStatement):
            self.emit(
                f"for {node.iterator} in range({self.expr(node.start)}, {self.expr(node.end)} + 1):"
            )
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, RepeatInStatement):
            self.emit(f"for {node.iterator} in {self.expr(node.iterable)}:")
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, WhileStatement):
            self.emit(f"while {self.expr(node.condition)}:")
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, LoopForeverStatement):
            self.emit("while True:")
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, FunctionDeclaration):
            params = ", ".join(node.parameters)
            self.emit(f"def {node.name}({params}):")
            self.indent_level += 1
            self.visit_block(node.body)
            self.indent_level -= 1

        elif isinstance(node, ReturnStatement):
            if node.value is None:
                self.emit("return")
            else:
                self.emit(f"return {self.expr(node.value)}")

        elif isinstance(node, ExpressionStatement):
            self.emit(self.expr(node.expression))

        else:
            raise PythonCodegenError(f"Unsupported statement: {type(node).__name__}")

    def expr(self, node):
        if isinstance(node, LiteralExpression):
            if node.value is None:
                return "None"
            if node.value == "any":
                return "None"
            return repr(node.value)

        if isinstance(node, IdentifierExpression):
            return node.name

        if isinstance(node, BinaryExpression):
            return f"{self.expr(node.left)} {node.operator} {self.expr(node.right)}"

        if isinstance(node, UnaryExpression):
            return f"{node.operator} {self.expr(node.operand)}"

        if isinstance(node, CallExpression):
            callee = self.expr(node.callee)
            args = ", ".join(self.expr(arg) for arg in node.arguments)
            return f"{callee}({args})"

        if isinstance(node, ArrayExpression):
            elements = ", ".join(self.expr(item) for item in node.elements)
            return f"[{elements}]"

        if isinstance(node, ObjectExpression):
            pairs = []
            for prop in node.properties:
                pairs.append(f"{repr(prop.key)}: {self.expr(prop.value)}")
            return "{" + ", ".join(pairs) + "}"

        if isinstance(node, AccessExpression):
            target = self.expr(node.target)

            if not node.computed and target == "aura":
                if node.property == "true":
                    return "True"
                if node.property == "false":
                    return "False"

            if node.computed:
                return f"{target}[{self.expr(node.property)}]"

            return f"{target}[{repr(node.property)}]"

        raise PythonCodegenError(f"Unsupported expression: {type(node).__name__}")