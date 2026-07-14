def test_supported_languages():
    from knowcode.core.parser import SUPPORTED_LANGUAGES

    assert ".py" in SUPPORTED_LANGUAGES
    assert ".js" in SUPPORTED_LANGUAGES
    assert ".ts" in SUPPORTED_LANGUAGES
    assert SUPPORTED_LANGUAGES[".py"] == "python"


def test_parser_initialization():
    from knowcode.core.parser import CodeParser

    parser = CodeParser()
    assert parser is not None
    assert len(parser.parsers) == 0


def test_parser_get_language():
    from knowcode.core.parser import CodeParser

    parser = CodeParser()
    assert parser.get_language(".py") == "python"
    assert parser.get_language(".js") == "javascript"
    assert parser.get_language(".xyz") is None


def test_queries_structure():
    from knowcode.core.queries import QUERIES

    assert "symbols" in QUERIES
    assert "calls" in QUERIES
    assert "complexity" in QUERIES
    assert "python" in QUERIES["symbols"]


def test_symbols_tool_initialization():
    from knowcode.tools.symbols import SymbolsTool

    tool = SymbolsTool()
    assert tool is not None
    assert tool.parser is not None
