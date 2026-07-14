from __future__ import annotations

from pathlib import Path
from typing import Any

from tree_sitter import Language, Parser

SUPPORTED_LANGUAGES: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c",
    ".hpp": "cpp",
}

LANGUAGE_MODULES: dict[str, tuple[str, str]] = {
    "python": ("tree_sitter_python", "language"),
    "javascript": ("tree_sitter_javascript", "language"),
    "typescript": ("tree_sitter_typescript", "language_typescript"),
    "tsx": ("tree_sitter_typescript", "language_tsx"),
    "go": ("tree_sitter_go", "language"),
    "rust": ("tree_sitter_rust", "language"),
    "java": ("tree_sitter_java", "language"),
    "c": ("tree_sitter_c", "language"),
    "cpp": ("tree_sitter_cpp", "language"),
}


class CodeParser:
    def __init__(self):
        self.parsers: dict[str, Parser] = {}
        self.languages: dict[str, Language] = {}

    def get_language(self, ext: str) -> str | None:
        return SUPPORTED_LANGUAGES.get(ext.lower())

    def _load_language(self, lang: str) -> Language | None:
        if lang in self.languages:
            return self.languages[lang]

        entry = LANGUAGE_MODULES.get(lang)
        if not entry:
            return None

        mod_name, func_name = entry

        try:
            from importlib import import_module

            mod = import_module(mod_name)
            func = getattr(mod, func_name, None)
            if func:
                lang_obj = Language(func())
                self.languages[lang] = lang_obj
                return lang_obj
        except ImportError:
            pass

        return None

    def get_parser(self, lang: str) -> Parser | None:
        if lang in self.parsers:
            return self.parsers[lang]

        language = self._load_language(lang)
        if language:
            parser = Parser(language)
            self.parsers[lang] = parser
            return parser
        return None

    def parse_file(self, file_path: str) -> dict[str, Any]:
        path = Path(file_path)
        ext = path.suffix
        lang = self.get_language(ext)

        if not lang:
            return {"error": f"Unsupported file extension: {ext}"}

        try:
            parser = self.get_parser(lang)
            if not parser:
                return {
                    "error": f"Language parser not available: {lang}. This should not happen — file a bug at https://github.com/olanigan/knowcode"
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

    def parse_directory(self, directory: str, recursive: bool = True) -> list[dict[str, Any]]:
        results = []
        path = Path(directory)
        pattern = "**/*" if recursive else "*"

        for file_path in path.glob(pattern):
            if file_path.is_file() and file_path.suffix in SUPPORTED_LANGUAGES:
                result = self.parse_file(str(file_path))
                if "error" not in result:
                    results.append(result)

        return results
