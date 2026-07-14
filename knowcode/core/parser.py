from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, Optional
from tree_sitter import Language, Parser
import os


SUPPORTED_LANGUAGES: Dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c",
    ".hpp": "cpp",
}

LANGUAGE_MODULES: Dict[str, str] = {
    "python": "tree_sitter_python",
    "javascript": "tree_sitter_javascript",
    "typescript": "tree_sitter_typescript",
    "go": "tree_sitter_go",
    "rust": "tree_sitter_rust",
    "java": "tree_sitter_java",
    "c": "tree_sitter_c",
    "cpp": "tree_sitter_cpp",
}


class CodeParser:
    def __init__(self):
        self.parsers: Dict[str, Parser] = {}
        self.languages: Dict[str, Language] = {}

    def get_language(self, ext: str) -> Optional[str]:
        return SUPPORTED_LANGUAGES.get(ext.lower())

    def _load_language(self, lang: str) -> Optional[Language]:
        if lang in self.languages:
            return self.languages[lang]

        mod_name = LANGUAGE_MODULES.get(lang)
        if not mod_name:
            return None

        try:
            from importlib import import_module

            mod = import_module(mod_name)
            if hasattr(mod, "language"):
                lang_obj = Language(mod.language())
                self.languages[lang] = lang_obj
                return lang_obj
        except ImportError:
            pass

        return None

    def get_parser(self, lang: str) -> Optional[Parser]:
        if lang in self.parsers:
            return self.parsers[lang]

        language = self._load_language(lang)
        if language:
            parser = Parser(language)
            self.parsers[lang] = parser
            return parser
        return None

    def parse_file(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        ext = path.suffix
        lang = self.get_language(ext)

        if not lang:
            return {"error": f"Unsupported file extension: {ext}"}

        try:
            parser = self.get_parser(lang)
            if not parser:
                return {
                    "error": f"Language parser not available: {lang}. Install: uv add --dev tree-sitter-{lang}"
                }

            with open(file_path, "rb") as f:
                content = f.read()

            tree = parser.parse(content)

            return {
                "file": file_path,
                "language": lang,
                "tree": tree,
                "content": content,
            }
        except Exception as e:
            return {"error": str(e)}

    def parse_directory(self, directory: str, recursive: bool = True) -> list[Dict[str, Any]]:
        results = []
        path = Path(directory)
        pattern = "**/*" if recursive else "*"

        for file_path in path.glob(pattern):
            if file_path.is_file() and file_path.suffix in SUPPORTED_LANGUAGES:
                result = self.parse_file(str(file_path))
                if "error" not in result:
                    results.append(result)

        return results
