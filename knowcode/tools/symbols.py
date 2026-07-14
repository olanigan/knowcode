from __future__ import annotations
import os
import glob
from pathlib import Path
from typing import Dict, Any, List
from ..core.parser import CodeParser, SUPPORTED_LANGUAGES
from ..core.queries import QUERIES


class SymbolsTool:
    def __init__(self):
        self.parser = CodeParser()
        self.queries = QUERIES

    def scan_file(self, file_path: str) -> Dict[str, Any]:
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

    def _extract_symbols(self, tree, lang: str, content: bytes) -> List[Dict[str, Any]]:
        symbols = []

        query_str = self.queries.get("symbols", {}).get(lang)
        if not query_str:
            raise ValueError(f"No symbol query defined for language: {lang}")

        parser = self.parser.get_parser(lang)
        if not parser:
            raise ValueError(f"No parser available for language: {lang}")

        try:
            language = parser.language
            query = language.query(query_str)

            from tree_sitter import QueryCursor
            cursor = QueryCursor(query)
            captures_dict = cursor.captures(tree.root_node)

            for capture_name, nodes in captures_dict.items():
                kind_tag = capture_name.split(".")[0]

                for node in nodes:
                    target_node = node
                    if node.type == "decorated_definition":
                        for child in node.children:
                            if child.type in ["function_definition", "async_function_definition", "class_definition"]:
                                target_node = child
                                break

                    name_node = target_node.child_by_field_name("name")
                    if not name_node:
                        for child in target_node.children:
                            if child.type == "identifier":
                                name_node = child
                                break

                    if name_node:
                        name = content[name_node.start_byte : name_node.end_byte].decode("utf-8")
                        line = target_node.start_point[0] + 1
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

    def scan_directory(self, directory: str, recursive: bool = True) -> List[Dict[str, Any]]:
        results = []
        pattern = "**/*" if recursive else "*"

        for file_path in glob.glob(os.path.join(directory, pattern), recursive=recursive):
            if os.path.isfile(file_path) and Path(file_path).suffix in SUPPORTED_LANGUAGES:
                res = self.scan_file(file_path)
                if "error" not in res and res.get("symbols"):
                    results.append(res)

        return results

    def search(self, directory: str, query: str) -> List[Dict[str, Any]]:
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
