import os

from knowcode.core.store import Index

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

CORE_TABLES = {"repos", "files", "symbols", "edges", "entrypoints", "revisions", "measurements"}


def _by_fqn(rows):
    return {row["fqn"]: row for row in rows}


def test_schema_created(tmp_path):
    with Index(tmp_path / "index.db") as idx:
        names = {
            row["name"]
            for row in idx.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        assert CORE_TABLES <= names


def test_index_repo_basic(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        stats = idx.index_repo(python_fixtures)

        assert stats["files_indexed"] == 1
        assert stats["files_skipped"] == 0
        assert stats["files_errored"] == 0
        assert stats["symbols_indexed"] == 5

        rows = idx.conn.execute("SELECT * FROM symbols").fetchall()
        symbols = _by_fqn(rows)

        assert symbols["top_level_function"]["parent_symbol_id"] is None
        greeter_id = symbols["Greeter"]["id"]
        assert symbols["Greeter"]["parent_symbol_id"] is None
        assert symbols["Greeter.__init__"]["parent_symbol_id"] == greeter_id
        assert symbols["Greeter.greet"]["parent_symbol_id"] == greeter_id

        top_id = symbols["top_level_function"]["id"]
        assert symbols["top_level_function.inner_helper"]["parent_symbol_id"] == top_id


def test_reindex_skips_unchanged_files(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        stats = idx.index_repo(python_fixtures)

        assert stats["files_indexed"] == 0
        assert stats["files_skipped"] == 1

        count = idx.conn.execute("SELECT COUNT(*) AS c FROM symbols").fetchone()["c"]
        assert count == 5


def test_reindex_picks_up_content_changes(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    target = repo_dir / "mod.py"
    target.write_text("def old_name():\n    return 1\n")

    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(str(repo_dir))
        rows = idx.conn.execute("SELECT fqn FROM symbols").fetchall()
        assert {r["fqn"] for r in rows} == {"old_name"}

        target.write_text("def new_name():\n    return 2\n")
        stats = idx.index_repo(str(repo_dir))
        assert stats["files_indexed"] == 1

        rows = idx.conn.execute("SELECT fqn FROM symbols").fetchall()
        assert {r["fqn"] for r in rows} == {"new_name"}


def test_prune_removed_files(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    keep = repo_dir / "keep.py"
    keep.write_text("def keep_fn():\n    pass\n")
    doomed = repo_dir / "doomed.py"
    doomed.write_text("def doomed_fn():\n    pass\n")

    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(str(repo_dir))
        doomed.unlink()
        stats = idx.index_repo(str(repo_dir))

        assert stats["files_removed"] == 1
        rows = idx.conn.execute("SELECT fqn FROM symbols").fetchall()
        assert {r["fqn"] for r in rows} == {"keep_fn"}


def test_search_symbols_fts_and_like_fallback(tmp_path):
    # "greet" is a prefix of the token "Greeter" too, so both FTS5 prefix
    # matching and the LIKE fallback correctly pull in the class and its
    # __init__ alongside the greet() method itself — not just an exact hit.
    python_fixtures = os.path.join(FIXTURES, "python")
    expected = {"Greeter", "Greeter.__init__", "Greeter.greet"}
    with Index(tmp_path / "index.db") as idx:
        idx.index_repo(python_fixtures)
        repo_id = idx.get_repo_by_hash(idx.root_hash_for(python_fixtures))["id"]

        assert idx.fts_available
        fts_results = idx.search_symbols("greet", repo_id=repo_id)
        assert {r["fqn"] for r in fts_results} == expected

        idx.fts_available = False
        like_results = idx.search_symbols("greet", repo_id=repo_id)
        assert {r["fqn"] for r in like_results} == expected

        exact = idx.search_symbols("Greeter.greet", repo_id=repo_id)
        assert {r["fqn"] for r in exact} == {"Greeter.greet"}


def test_root_hash_and_repo_lookup(tmp_path):
    python_fixtures = os.path.join(FIXTURES, "python")
    with Index(tmp_path / "index.db") as idx:
        assert idx.get_repo_by_hash(idx.root_hash_for(python_fixtures)) is None

        idx.index_repo(python_fixtures)
        repo = idx.get_repo_by_hash(idx.root_hash_for(python_fixtures))
        assert repo is not None
        assert repo["last_indexed"] is not None
