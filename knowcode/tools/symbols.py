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

    def _extract_symbols(self, tree, lang: str, content: bytes) -> list[dict[str, Any]]:
        symbols = []

        query_str = self.queries.get("symbols", {}).get(lang)
        if not query_str:
            raise ValueError(f"No symbol query defined for language: {lang}")

        parser = self.parser.get_parser(lang)
        if not parser:
            raise ValueError(f"No parser available for language: {lang}")

        try:
            from tree_sitter import Query, QueryCursor
            language = parser.language
            query = Query(language, query_str)
            cursor = QueryCursor(query)
            captures_dict = cursor.captures(tree.root_node)

            for capture_name, nodes in captures_dict.items():
                kind_tag = capture_name.split(".")[0]

                for node in nodes:
                    name_node = self._find_name_node(node)

                    if name_node:
                        name = content[name_node.start_byte : name_node.end_byte].decode("utf-8")
                        line = node.start_point[0] + 1
                        symbols.append(
                            {
                                "name": name,
                                "kind": kind_tag,
                                "line": line,
                            }
                        )
        except Exception:
            pass

        return symbols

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
        all_symbols = self.scan_directory(directory)
        matches = []

        for file_res in all_symbols:
            for symbol in file_res.get("symbols", []):
                if query.lower() in symbol["name"].lower():
                    matches.append(
                        {
                            "file": file_res["file"],
                            "line": symbol["line"],
                            "kind": symbol["kind"],
                            "name": symbol["name"],
                        }
                    )

        return matches
