from __future__ import annotations

import glob
import os
from pathlib import Path
from typing import Any

from ..core.parser import SUPPORTED_LANGUAGES, CodeParser
from ..core.queries import QUERIES


class SymbolsTool:
    def __init__(self):
        self.parser = CodeParser()
        self.queries = QUERIES

    NAME_NODE_TYPES = frozenset({"identifier", "property_identifier", "type_identifier", "field_identifier"})
    BODY_NODE_TYPES = frozenset({"field_declaration_list", "enum_variant_list", "declaration_list"})

    def _find_name_node(self, node):
        name = node.child_by_field_name("name")
        if name:
            return name
        for child in node.children:
            if child.type in self.NAME_NODE_TYPES:
                return child
            if child.is_named:
                result = self._find_name_node(child)
                if result:
                    return result
        return None

    def _find_body_node(self, node):
        for child in node.children:
            if not child.is_named:
                continue
            if "block" in child.type or "body" in child.type or child.type in self.BODY_NODE_TYPES:
                return child
        return None

    def _extract_signature(self, node, content: bytes) -> str:
        body = self._find_body_node(node)
        end = body.start_byte if body else node.end_byte
        raw = content[node.start_byte : end].decode("utf-8", errors="replace")
        return " ".join(raw.split()).rstrip(":{ ")

    def scan_file(self, file_path: str) -> dict[str, Any]:
        result = self.parser.parse_file(file_path)

        if "error" in result:
            return {"file": file_path, "error": result["error"], "raw_result": result}

        lang = result["language"]
        tree = result["tree"]
        content = result["content"]

        try:
            symbols = self._extract_symbols(tree, lang, content)
        except Exception as e:
            return {"file": file_path, "error": f"Extraction error: {str(e)}", "language": lang}

        return {
            "file": file_path,
            "language": lang,
            "symbols": symbols,
        }

    def scan_file_full(self, file_path: str) -> dict[str, Any]:
        """Like scan_file, but also extracts call sites (technical-roadmap.md
        §1.2's resolution ladder needs both from a single parse)."""
        result = self.parser.parse_file(file_path)

        if "error" in result:
            return {"file": file_path, "error": result["error"], "raw_result": result}

        lang = result["language"]
        tree = result["tree"]
        content = result["content"]

        try:
            symbols = self._extract_symbols(tree, lang, content)
            calls = self._extract_calls(tree, lang, content, symbols)
        except Exception as e:
            return {"file": file_path, "error": f"Extraction error: {str(e)}", "language": lang}

        return {
            "file": file_path,
            "language": lang,
            "symbols": symbols,
            "calls": calls,
        }

    def _run_query(self, category: str, tree, lang: str) -> list[tuple[Any, str]]:
        query_str = self.queries.get(category, {}).get(lang)
        if not query_str:
            return []

        parser = self.parser.get_parser(lang)
        if not parser:
            raise ValueError(f"No parser available for language: {lang}")

        from tree_sitter import Query, QueryCursor

        query = Query(parser.language, query_str)
        cursor = QueryCursor(query)
        captures_dict = cursor.captures(tree.root_node)

        captures = []
        for capture_name, nodes in captures_dict.items():
            kind_tag = capture_name.split(".")[0]
            for node in nodes:
                captures.append((node, kind_tag))
        return captures

    def _run_symbol_query(self, tree, lang: str, content: bytes) -> list[tuple[Any, str]]:
        captures = self._run_query("symbols", tree, lang)
        if not captures and not self.queries.get("symbols", {}).get(lang):
            raise ValueError(f"No symbol query defined for language: {lang}")
        return captures

    def _extract_symbols(self, tree, lang: str, content: bytes) -> list[dict[str, Any]]:
        captures = self._run_symbol_query(tree, lang, content)

        records = []
        for node, kind_tag in captures:
            name_node = self._find_name_node(node)
            if not name_node:
                continue
            name = content[name_node.start_byte : name_node.end_byte].decode("utf-8", errors="replace")
            records.append(
                {
                    "node": node,
                    "name": name,
                    "kind": kind_tag,
                    "start_byte": node.start_byte,
                    "end_byte": node.end_byte,
                    "line": node.start_point[0] + 1,
                    "end_line": node.end_point[0] + 1,
                }
            )

        # Deterministic order: outer definitions before the inner ones they contain.
        records.sort(key=lambda r: (r["start_byte"], -r["end_byte"]))
        for i, rec in enumerate(records):
            rec["id"] = i

        for rec in records:
            parent = None
            parent_span = None
            for other in records:
                if other["id"] == rec["id"]:
                    continue
                encloses = other["start_byte"] <= rec["start_byte"] and other["end_byte"] >= rec["end_byte"]
                same_span = other["start_byte"] == rec["start_byte"] and other["end_byte"] == rec["end_byte"]
                if encloses and not same_span:
                    span = other["end_byte"] - other["start_byte"]
                    if parent_span is None or span < parent_span:
                        parent = other
                        parent_span = span
            rec["parent_id"] = parent["id"] if parent else None

        def build_fqn(rec: dict[str, Any]) -> str:
            names = [rec["name"]]
            cur = rec
            guard = len(records)
            while cur["parent_id"] is not None and guard > 0:
                cur = records[cur["parent_id"]]
                names.append(cur["name"])
                guard -= 1
            return ".".join(reversed(names))

        symbols = []
        for rec in records:
            symbols.append(
                {
                    "id": rec["id"],
                    "name": rec["name"],
                    "kind": rec["kind"],
                    "line": rec["line"],
                    "end_line": rec["end_line"],
                    "fqn": build_fqn(rec),
                    "parent_symbol_id": rec["parent_id"],
                    "signature": self._extract_signature(rec["node"], content),
                }
            )

        return symbols

    def _callee_name(self, function_node, content: bytes) -> str | None:
        if function_node.type == "identifier":
            return content[function_node.start_byte : function_node.end_byte].decode("utf-8", errors="replace")
        name_field = function_node.child_by_field_name("attribute") or function_node.child_by_field_name("property")
        if name_field:
            return content[name_field.start_byte : name_field.end_byte].decode("utf-8", errors="replace")
        return None

    def _extract_calls(self, tree, lang: str, content: bytes, symbols: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Call sites with their enclosing symbol (by local id), keyed by
        callee name only — no scope/type resolution here. Turning a name
        into a `resolved`/`heuristic` edge is the resolution ladder's job
        (core/store.py), not extraction's."""
        captures = self._run_query("calls", tree, lang)

        calls = []
        for node, _kind_tag in captures:
            function_node = node.child_by_field_name("function")
            if function_node is None:
                continue
            name = self._callee_name(function_node, content)
            if not name:
                continue

            call_line = node.start_point[0] + 1
            enclosing_id = None
            enclosing_span = None
            for sym in symbols:
                if sym["line"] <= call_line <= sym["end_line"]:
                    span = sym["end_line"] - sym["line"]
                    if enclosing_span is None or span < enclosing_span:
                        enclosing_id = sym["id"]
                        enclosing_span = span

            calls.append({"name": name, "line": call_line, "enclosing_symbol_id": enclosing_id})

        return calls

    def scan_directory(self, directory: str, recursive: bool = True) -> list[dict[str, Any]]:
        results = []
        pattern = "**/*" if recursive else "*"

        for file_path in glob.glob(os.path.join(directory, pattern), recursive=recursive):
            if os.path.isfile(file_path) and Path(file_path).suffix in SUPPORTED_LANGUAGES:
                res = self.scan_file(file_path)
                if "error" not in res and res.get("symbols"):
                    results.append(res)

        return results

    def search(self, directory: str, query: str) -> list[dict[str, Any]]:
        # `id`/`parent_symbol_id` are only unique within a single file's symbol list;
        # disambiguate across files using the `file` field alongside them.
        all_symbols = self.scan_directory(directory)
        matches = []

        for file_res in all_symbols:
            for symbol in file_res.get("symbols", []):
                if query.lower() in symbol["name"].lower():
                    matches.append({"file": file_res["file"], **symbol})

        return matches
