from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lexer import LexicalError, Lexer
from parser import Parser, ParserError


def _format_token(token: Any) -> dict[str, Any]:
    return token.to_dict()


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _error_payload(message: str, line: int, column: int) -> dict[str, Any]:
    return {
        "success": False,
        "errors": [
            {
                "line": line,
                "column": column,
                "message": message,
            }
        ],
    }


def run(path: Path, mode: str) -> None:
    try:
        source = path.read_text(encoding="utf-8")
        lexer = Lexer(source)
        tokens = lexer.tokenize()

        if mode == "tokens":
            _print_json([_format_token(token) for token in tokens])
            return

        parser = Parser(tokens)
        ast = parser.parse()

        if mode == "ast":
            _print_json(ast.to_dict())
            return

        _print_json(
            {
                "success": True,
                "tokens": [_format_token(token) for token in tokens],
                "ast": ast.to_dict(),
                "errors": [],
            }
        )
    except FileNotFoundError:
        _print_json(_error_payload(f"Source file not found: {path}", 1, 1))
    except (LexicalError, ParserError) as error:
        _print_json(_error_payload(error.message, error.line, error.column))


def main() -> None:
    parser = argparse.ArgumentParser(description="BRAT compiler frontend")
    parser.add_argument("source", help="Path to a .brt source file")
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--tokens", action="store_true", help="Print lexer tokens")
    mode_group.add_argument("--ast", action="store_true", help="Print the AST as JSON")
    mode_group.add_argument("--json", action="store_true", help="Print tokens, AST, and success status")
    args = parser.parse_args()

    mode = "tokens" if args.tokens else "ast" if args.ast else "json"
    run(Path(args.source), mode)


if __name__ == "__main__":
    main()
