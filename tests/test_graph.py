import os

from knowcode.core.store import Index

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _by_fqn(rows):
    return {row["fqn"]: row for row in rows}


def test_call_edge_resolved_same_file_python(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())

        edges = idx.conn.execute("SELECT * FROM edges").fetchall()
        assert len(edges) == 1
        edge = edges[0]
        assert edge["kind"] == "calls"
        assert edge["confidence"] == "resolved"
        assert edge["src_symbol_id"] == symbols["top_level_function"]["id"]
        assert edge["dst_symbol_id"] == symbols["top_level_function.inner_helper"]["id"]
        assert edge["line"] == 10


def test_call_edge_resolved_same_file_typescript(tmp_path):
    ts_fixtures = os.path.join(FIXTURES, "typescript")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(ts_fixtures)
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())

        edges = idx.conn.execute("SELECT * FROM edges").fetchall()
        assert len(edges) == 1
        edge = edges[0]
        assert edge["confidence"] == "resolved"
        assert edge["src_symbol_id"] == symbols["Greeter.greet"]["id"]
        assert edge["dst_symbol_id"] == symbols["formatGreeting"]["id"]


def test_ambiguous_same_file_call_is_heuristic(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    (repo_dir / "mod.py").write_text(
        "def helper():\n"
        "    return 1\n"
        "\n"
        "class A:\n"
        "    def helper(self):\n"
        "        return 2\n"
        "\n"
        "def caller():\n"
        "    return helper()\n"
    )

    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(str(repo_dir))
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())

        edges = idx.conn.execute("SELECT * FROM edges ORDER BY dst_symbol_id").fetchall()
        assert len(edges) == 2
        assert {e["confidence"] for e in edges} == {"heuristic"}
        dst_ids = {e["dst_symbol_id"] for e in edges}
        assert dst_ids == {symbols["helper"]["id"], symbols["A.helper"]["id"]}
        assert all(e["src_symbol_id"] == symbols["caller"]["id"] for e in edges)


def test_reindex_replaces_edges_on_change(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    target = repo_dir / "mod.py"
    target.write_text("def a():\n    return b()\n\ndef b():\n    return 1\n")

    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(str(repo_dir))
        assert idx.conn.execute("SELECT COUNT(*) AS c FROM edges").fetchone()["c"] == 1

        target.write_text("def a():\n    return 1\n\ndef c():\n    return 1\n")
        idx.index_repo(str(repo_dir))
        assert idx.conn.execute("SELECT COUNT(*) AS c FROM edges").fetchone()["c"] == 0


def test_find_symbols_fqn_then_name_fallback(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        repo_id = idx.get_repo_by_hash(idx.root_hash_for(python_fixtures))["id"]

        by_fqn = idx.find_symbols(repo_id, "Greeter.greet")
        assert len(by_fqn) == 1
        assert by_fqn[0]["fqn"] == "Greeter.greet"

        by_name = idx.find_symbols(repo_id, "greet")
        assert len(by_name) == 1
        assert by_name[0]["fqn"] == "Greeter.greet"

        assert idx.find_symbols(repo_id, "does_not_exist") == []


def test_outbound_and_inbound_edges(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())

        out = idx.outbound_edges(symbols["top_level_function"]["id"], kind="calls")
        assert len(out) == 1
        assert out[0]["dst_fqn"] == "top_level_function.inner_helper"

        inbound = idx.inbound_edges(symbols["top_level_function.inner_helper"]["id"], kind="calls")
        assert len(inbound) == 1
        assert inbound[0]["src_fqn"] == "top_level_function"


def test_traverse_calls_bfs_depth(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    (repo_dir / "chain.py").write_text(
        "def helper_a():\n    return helper_b()\n\n"
        "def helper_b():\n    return helper_c()\n\n"
        "def helper_c():\n    return 42\n"
    )

    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(str(repo_dir))
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())
        a_id, b_id, c_id = symbols["helper_a"]["id"], symbols["helper_b"]["id"], symbols["helper_c"]["id"]

        depth1 = idx.traverse_calls(a_id, direction="out", depth=1)
        assert {e["dst_symbol_id"] for e in depth1} == {b_id}

        depth2 = idx.traverse_calls(a_id, direction="out", depth=2)
        assert {e["dst_symbol_id"] for e in depth2} == {b_id, c_id}

        inbound_from_c = idx.traverse_calls(c_id, direction="in", depth=2)
        assert {e["src_symbol_id"] for e in inbound_from_c} == {a_id, b_id}


def test_symbol_by_id(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        symbols = _by_fqn(idx.conn.execute("SELECT * FROM symbols").fetchall())

        row = idx.symbol_by_id(symbols["Greeter"]["id"])
        assert row is not None
        assert row["fqn"] == "Greeter"
        assert row["path"] == "basic.py"

        assert idx.symbol_by_id(999999) is None
