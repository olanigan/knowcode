import os

from knowcode.tools.symbols import SymbolsTool

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _scan(relative_path):
    tool = SymbolsTool()
    result = tool.scan_file(os.path.join(FIXTURES, relative_path))
    assert "error" not in result, result.get("error")
    return {sym["fqn"]: sym for sym in result["symbols"]}


def test_python_symbol_model():
    symbols = _scan("python/basic.py")

    top = symbols["top_level_function"]
    assert top["kind"] == "function"
    assert top["line"] == 4
    assert top["end_line"] == 10
    assert top["parent_symbol_id"] is None
    assert top["signature"] == "def top_level_function(a, b)"

    inner = symbols["top_level_function.inner_helper"]
    assert inner["line"] == 7
    assert inner["end_line"] == 8
    assert inner["parent_symbol_id"] == top["id"]
    assert inner["signature"] == "def inner_helper(x)"

    greeter = symbols["Greeter"]
    assert greeter["kind"] == "class"
    assert greeter["parent_symbol_id"] is None
    assert greeter["signature"] == "class Greeter"

    init = symbols["Greeter.__init__"]
    assert init["parent_symbol_id"] == greeter["id"]
    assert init["signature"] == "def __init__(self, name)"

    greet = symbols["Greeter.greet"]
    assert greet["parent_symbol_id"] == greeter["id"]
    assert greet["signature"] == 'def greet(self, punctuation="!")'


def test_typescript_symbol_model():
    symbols = _scan("typescript/basic.ts")

    greeting = symbols["Greeting"]
    assert greeting["kind"] == "interface"
    assert greeting["signature"] == "interface Greeting"

    fmt = symbols["formatGreeting"]
    assert fmt["kind"] == "function"
    assert fmt["signature"] == "function formatGreeting(name: string): string"

    greeter = symbols["Greeter"]
    assert greeter["kind"] == "class"
    assert greeter["signature"] == "class Greeter"

    constructor = symbols["Greeter.constructor"]
    assert constructor["kind"] == "method"
    assert constructor["parent_symbol_id"] == greeter["id"]
    assert constructor["signature"] == "constructor(name: string)"

    greet = symbols["Greeter.greet"]
    assert greet["kind"] == "method"
    assert greet["parent_symbol_id"] == greeter["id"]
    assert greet["signature"] == 'greet(punctuation: string = "!"): string'


def test_search_carries_enriched_fields():
    tool = SymbolsTool()
    matches = tool.search(os.path.join(FIXTURES, "python"), "greet")

    names = {m["fqn"] for m in matches}
    assert "Greeter.greet" in names
    for match in matches:
        assert "signature" in match
        assert "end_line" in match
        assert match["file"].endswith("basic.py")


def test_extraction_errors_are_not_silently_swallowed(tmp_path):
    from unittest.mock import patch

    bad_file = tmp_path / "bad.py"
    bad_file.write_text("def f(): pass\n")

    tool = SymbolsTool()
    with patch.object(tool, "_run_symbol_query", side_effect=RuntimeError("boom")):
        result = tool.scan_file(str(bad_file))

    assert "error" in result
    assert "boom" in result["error"]
