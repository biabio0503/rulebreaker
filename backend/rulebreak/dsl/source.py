"""Load a bounded YAML document with exact key/index locations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import yaml
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

Path = tuple[str | int, ...]
Span = tuple[int, int]
MAX_BYTES = 256 * 1024


class CompileError(ValueError):
    """User-correctable diagnostic with a stable code and one-based source position."""

    def __init__(
        self, code: str, message: str, path: Path = (), span: Span = (1, 1)
    ) -> None:
        super().__init__(message)
        self.code, self.message, self.path, self.span = code, message, path, span

    def diagnostic(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "path": list(self.path),
            "line": self.span[0],
            "column": self.span[1],
        }


class LimitedLoader(yaml.SafeLoader):
    """Reject anchors, aliases and oversized trees before object construction."""

    def __init__(self, text: str) -> None:
        self.level = 0
        self.count = 0
        super().__init__(text)

    def compose_node(self, parent: Node | None, index: Any) -> Node:
        event = cast(Callable[[], yaml.events.Event], self.peek_event)()
        mark = event.start_mark
        span = (mark.line + 1, mark.column + 1) if mark else (1, 1)
        if getattr(event, "tag", None):
            raise CompileError("YAML_TAG", "Use implicit DSL scalar types.", span=span)
        self.level += 1
        self.count += 1
        if self.level > 32 or self.count > 32768 or getattr(event, "anchor", None):
            raise CompileError(
                "YAML_LIMIT",
                "Use at most 32 levels and 32768 nodes, without anchors or aliases.",
                span=span,
            )
        try:
            node = super().compose_node(parent, index)
            if node is None:
                raise CompileError("YAML_SYNTAX", "Expected a YAML node.")
            return node
        finally:
            self.level -= 1


ALLOWED_TAGS = {
    "tag:yaml.org,2002:" + tag for tag in ("map", "seq", "str", "int", "bool", "null")
}


def _valid_unicode(value: str, path: Path, span: Span) -> None:
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise CompileError(
            "ENCODING", "Use valid Unicode code points.", path, span
        ) from None


def _inspect(node: Node, path: Path, spans: dict[Path, Span], contract: bool) -> None:
    span = (node.start_mark.line + 1, node.start_mark.column + 1)
    spans[path] = span
    if isinstance(node, ScalarNode):
        _valid_unicode(node.value, path, span)
    if node.tag not in ALLOWED_TAGS and not (
        contract
        and path == ("bounds", "seconds")
        and node.tag == "tag:yaml.org,2002:float"
    ):
        raise CompileError(
            "YAML_TAG", "Use plain mappings, sequences and DSL scalars.", path, span
        )
    if isinstance(node, MappingNode):
        keys: set[str] = set()
        for key, child in node.value:
            key_span = (key.start_mark.line + 1, key.start_mark.column + 1)
            if not isinstance(key, ScalarNode) or key.tag != "tag:yaml.org,2002:str":
                raise CompileError(
                    "YAML_KEY", "Map keys must be literal strings.", path, key_span
                )
            _valid_unicode(key.value, path, key_span)
            if key.value in keys:
                raise CompileError(
                    "DUPLICATE_KEY",
                    "Remove the duplicate key.",
                    path + (key.value,),
                    key_span,
                )
            keys.add(key.value)
            _inspect(child, path + (key.value,), spans, contract)
    elif isinstance(node, SequenceNode):
        for index, item in enumerate(node.value):
            _inspect(item, path + (index,), spans, contract)
    elif (
        isinstance(node, ScalarNode)
        and node.tag.endswith(":int")
        and len(node.value) > 32
    ):
        raise CompileError("INTEGER_RANGE", "Use a bounded 32-bit integer.", path, span)


def load_source(source: str, *, contract: bool = False) -> tuple[Any, dict[Path, Span]]:
    """Check resource and type limits, then safely construct the YAML value."""
    try:
        size = len(source.encode("utf-8"))
    except UnicodeError:
        raise CompileError("ENCODING", "Use valid Unicode text.") from None
    if size > MAX_BYTES:
        raise CompileError("SIZE_LIMIT", "Use a YAML document up to 256 KiB.")
    try:
        loader = LimitedLoader(source)
    except yaml.YAMLError:
        raise CompileError(
            "YAML_SYNTAX", "Remove invalid YAML control characters."
        ) from None
    spans: dict[Path, Span] = {}
    try:
        node = loader.get_single_node()
        if node is None:
            raise CompileError("EMPTY", "Enter one model document.")
        _inspect(node, (), spans, contract)
        return loader.construct_document(node), spans
    except yaml.MarkedYAMLError as exc:
        mark = exc.problem_mark
        span = (mark.line + 1, mark.column + 1) if mark else (1, 1)
        raise CompileError(
            "YAML_SYNTAX",
            "Check YAML indentation, quoting and document boundaries.",
            span=span,
        ) from None
    except CompileError:
        raise
    except (yaml.YAMLError, ValueError, OverflowError) as exc:
        raise CompileError(
            "YAML_SYNTAX", "Use a valid YAML scalar or collection."
        ) from exc
    finally:
        loader.dispose()
