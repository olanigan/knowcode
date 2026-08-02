from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

from ..tools.symbols import SymbolsTool
from .parser import SUPPORTED_LANGUAGES

CORE_SCHEMA = """
CREATE TABLE IF NOT EXISTS repos (
    id INTEGER PRIMARY KEY,
    root_path TEXT NOT NULL,
    root_hash TEXT NOT NULL UNIQUE,
    last_indexed REAL
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY,
    repo_id INTEGER NOT NULL,
    path TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    language TEXT NOT NULL,
    mtime REAL,
    UNIQUE(repo_id, path)
);
CREATE INDEX IF NOT EXISTS idx_files_repo ON files(repo_id);

CREATE TABLE IF NOT EXISTS symbols (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL,
    fqn TEXT NOT NULL,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    signature TEXT,
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    parent_symbol_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_symbols_file ON symbols(file_id);
CREATE INDEX IF NOT EXISTS idx_symbols_name ON symbols(name);

-- kind ∈ {calls, references, imports, extends, implements, overrides}
-- confidence ∈ {resolved, heuristic} — populated starting with the reference
-- graph (technical-roadmap.md §1.2); this table is provisioned but unused
-- until then.
CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY,
    src_symbol_id INTEGER NOT NULL,
    dst_symbol_id INTEGER,
    kind TEXT NOT NULL,
    file_id INTEGER,
    line INTEGER,
    confidence TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src_symbol_id);
CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst_symbol_id);

-- Provisioned now per technical-roadmap.md §1.1; populated starting Phase 6.
CREATE TABLE IF NOT EXISTS entrypoints (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    route_or_name TEXT NOT NULL,
    symbol_id INTEGER NOT NULL,
    framework TEXT
);

-- Provisioned now per technical-roadmap.md §1.1; populated starting Phase 6.
CREATE TABLE IF NOT EXISTS revisions (
    file_id INTEGER NOT NULL,
    commit_sha TEXT NOT NULL,
    ts REAL,
    author_hash TEXT
);

-- Provisioned now per technical-roadmap.md §1.1; populated starting Phase 8.
CREATE TABLE IF NOT EXISTS measurements (
    id INTEGER PRIMARY KEY,
    symbol_id INTEGER NOT NULL,
    metric TEXT NOT NULL,
    value REAL,
    unit TEXT,
    source TEXT,
    captured_at REAL,
    env_hash TEXT
);
"""

FTS_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS symbols_fts USING fts5(
    fqn, name, signature, content='symbols', content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS symbols_ai AFTER INSERT ON symbols BEGIN
    INSERT INTO symbols_fts(rowid, fqn, name, signature)
    VALUES (new.id, new.fqn, new.name, new.signature);
END;

CREATE TRIGGER IF NOT EXISTS symbols_ad AFTER DELETE ON symbols BEGIN
    INSERT INTO symbols_fts(symbols_fts, rowid, fqn, name, signature)
    VALUES ('delete', old.id, old.fqn, old.name, old.signature);
END;

CREATE TRIGGER IF NOT EXISTS symbols_au AFTER UPDATE ON symbols BEGIN
    INSERT INTO symbols_fts(symbols_fts, rowid, fqn, name, signature)
    VALUES ('delete', old.id, old.fqn, old.name, old.signature);
    INSERT INTO symbols_fts(rowid, fqn, name, signature)
    VALUES (new.id, new.fqn, new.name, new.signature);
END;
"""


def default_db_path() -> Path:
    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    root = Path(xdg_data_home) / "knowcode" if xdg_data_home else Path.home() / ".knowcode"
    root.mkdir(parents=True, exist_ok=True)
    return root / "index.db"


def hash_root(root_path: str) -> str:
    return hashlib.sha256(str(Path(root_path).resolve()).encode("utf-8")).hexdigest()


class Index:
    """The persistent SQLite index — technical-roadmap.md §1.1 (Option A: one
    global DB, repos namespaced by root-path hash)."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(CORE_SCHEMA)
        self.fts_available = True
        try:
            self.conn.executescript(FTS_SCHEMA)
        except sqlite3.OperationalError:
            self.fts_available = False
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Index:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- repos ---------------------------------------------------------

    def root_hash_for(self, root_path: str) -> str:
        return hash_root(root_path)

    def get_repo_by_hash(self, root_hash: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM repos WHERE root_hash = ?", (root_hash,)).fetchone()
        return dict(row) if row else None

    def _upsert_repo(self, root_path: str, root_hash: str) -> int:
        existing = self.get_repo_by_hash(root_hash)
        if existing:
            return existing["id"]
        cur = self.conn.execute(
            "INSERT INTO repos (root_path, root_hash, last_indexed) VALUES (?, ?, NULL)",
            (root_path, root_hash),
        )
        assert cur.lastrowid is not None
        return cur.lastrowid

    def _touch_repo(self, repo_id: int) -> None:
        self.conn.execute("UPDATE repos SET last_indexed = ? WHERE id = ?", (time.time(), repo_id))

    # -- indexing --------------------------------------------------------

    def index_repo(self, root_path: str, recursive: bool = True) -> dict[str, Any]:
        root = Path(root_path).resolve()
        root_hash = self.root_hash_for(str(root))
        repo_id = self._upsert_repo(str(root), root_hash)

        tool = SymbolsTool()
        seen_paths: set[str] = set()
        stats = {
            "repo_id": repo_id,
            "files_scanned": 0,
            "files_indexed": 0,
            "files_skipped": 0,
            "files_errored": 0,
            "files_removed": 0,
            "symbols_indexed": 0,
            "edges_indexed": 0,
        }

        pattern = "**/*" if recursive else "*"
        for file_path in root.glob(pattern):
            if not file_path.is_file() or file_path.suffix not in SUPPORTED_LANGUAGES:
                continue

            stats["files_scanned"] += 1
            rel_path = str(file_path.relative_to(root))
            seen_paths.add(rel_path)

            try:
                content = file_path.read_bytes()
            except OSError:
                stats["files_errored"] += 1
                continue
            content_hash = hashlib.sha256(content).hexdigest()

            existing = self._get_file(repo_id, rel_path)
            if existing and existing["content_hash"] == content_hash:
                stats["files_skipped"] += 1
                continue

            result = tool.scan_file_full(str(file_path))
            if "error" in result:
                stats["files_errored"] += 1
                continue

            mtime = file_path.stat().st_mtime
            if existing:
                self._delete_file_contents(existing["id"])
                file_id = existing["id"]
                self.conn.execute(
                    "UPDATE files SET content_hash = ?, language = ?, mtime = ? WHERE id = ?",
                    (content_hash, result["language"], mtime, file_id),
                )
            else:
                cur = self.conn.execute(
                    "INSERT INTO files (repo_id, path, content_hash, language, mtime) VALUES (?, ?, ?, ?, ?)",
                    (repo_id, rel_path, content_hash, result["language"], mtime),
                )
                file_id = cur.lastrowid

            id_map = self._insert_symbols(file_id, result["symbols"])
            stats["symbols_indexed"] += len(id_map)
            stats["edges_indexed"] += self._insert_call_edges(
                file_id, result["symbols"], result["calls"], id_map
            )
            stats["files_indexed"] += 1

        stats["files_removed"] = self._prune_missing_files(repo_id, seen_paths)
        self._touch_repo(repo_id)
        self.conn.commit()
        return stats

    def _get_file(self, repo_id: int, rel_path: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM files WHERE repo_id = ? AND path = ?", (repo_id, rel_path)
        ).fetchone()
        return dict(row) if row else None

    def _delete_file_contents(self, file_id: int) -> None:
        self.conn.execute("DELETE FROM edges WHERE file_id = ?", (file_id,))
        self.conn.execute("DELETE FROM symbols WHERE file_id = ?", (file_id,))

    def _insert_symbols(self, file_id: int, symbols: list[dict[str, Any]]) -> dict[int, int]:
        # Symbols arrive in outer-to-inner order (see tools/symbols.py), so a
        # symbol's parent has always already been inserted by the time it's
        # this symbol's turn — one pass is enough to remap local ids to
        # real row ids.
        id_map: dict[int, int] = {}
        for sym in symbols:
            parent_local = sym.get("parent_symbol_id")
            parent_db_id = id_map.get(parent_local) if parent_local is not None else None
            cur = self.conn.execute(
                "INSERT INTO symbols (file_id, fqn, name, kind, signature, start_line, end_line, parent_symbol_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    file_id,
                    sym["fqn"],
                    sym["name"],
                    sym["kind"],
                    sym.get("signature"),
                    sym["line"],
                    sym["end_line"],
                    parent_db_id,
                ),
            )
            assert cur.lastrowid is not None
            id_map[sym["id"]] = cur.lastrowid
        return id_map

    def _insert_call_edges(
        self,
        file_id: int,
        symbols: list[dict[str, Any]],
        calls: list[dict[str, Any]],
        id_map: dict[int, int],
    ) -> int:
        # Resolution ladder rung 1 only (technical-roadmap.md §1.2): same-file
        # name match. A callee name matching exactly one same-file symbol is
        # `resolved`; matching more than one (no real scope/type analysis
        # here, just name uniqueness) is `heuristic` and every candidate gets
        # an edge — over-approximate, never silently drop. Callee names with
        # zero same-file candidates (the common case — most calls target an
        # imported or external symbol) produce no edge yet; that's rung 2/3,
        # a later PR.
        name_to_local_ids: dict[str, list[int]] = {}
        for sym in symbols:
            name_to_local_ids.setdefault(sym["name"], []).append(sym["id"])

        inserted = 0
        for call in calls:
            src_local = call["enclosing_symbol_id"]
            if src_local is None:
                continue
            candidates = name_to_local_ids.get(call["name"], [])
            if not candidates:
                continue

            confidence = "resolved" if len(candidates) == 1 else "heuristic"
            src_id = id_map[src_local]
            for dst_local in candidates:
                self.conn.execute(
                    "INSERT INTO edges (src_symbol_id, dst_symbol_id, kind, file_id, line, confidence) "
                    "VALUES (?, ?, 'calls', ?, ?, ?)",
                    (src_id, id_map[dst_local], file_id, call["line"], confidence),
                )
                inserted += 1
        return inserted

    def _prune_missing_files(self, repo_id: int, seen_paths: set[str]) -> int:
        rows = self.conn.execute("SELECT id, path FROM files WHERE repo_id = ?", (repo_id,)).fetchall()
        stale_ids = [row["id"] for row in rows if row["path"] not in seen_paths]
        for file_id in stale_ids:
            self._delete_file_contents(file_id)
            self.conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
        return len(stale_ids)

    # -- search ------------------------------------------------------------

    def search_symbols(self, query: str, repo_id: int | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """FTS5 phrase/prefix match when available (tokenized — not arbitrary
        substring), falling back to a LIKE substring scan otherwise."""
        params: list[Any] = []
        if self.fts_available:
            sql = (
                "SELECT s.*, f.path, f.repo_id FROM symbols_fts "
                "JOIN symbols s ON s.id = symbols_fts.rowid "
                "JOIN files f ON f.id = s.file_id "
                "WHERE symbols_fts MATCH ?"
            )
            params.append(self._fts_match_expr(query))
        else:
            sql = (
                "SELECT s.*, f.path, f.repo_id FROM symbols s "
                "JOIN files f ON f.id = s.file_id "
                "WHERE s.name LIKE ? OR s.fqn LIKE ?"
            )
            like = f"%{query}%"
            params.extend([like, like])

        if repo_id is not None:
            sql += " AND f.repo_id = ?"
            params.append(repo_id)
        sql += " LIMIT ?"
        params.append(limit)

        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    @staticmethod
    def _fts_match_expr(query: str) -> str:
        cleaned = query.replace('"', " ").strip()
        if not cleaned:
            return '""'
        return f'"{cleaned}"*'

    # -- graph (refs / calls / hierarchy) -----------------------------------

    def symbol_by_id(self, symbol_id: int) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT s.*, f.path, f.repo_id FROM symbols s JOIN files f ON f.id = s.file_id WHERE s.id = ?",
            (symbol_id,),
        ).fetchone()
        return dict(row) if row else None

    def find_symbols(self, repo_id: int, name_or_fqn: str) -> list[dict[str, Any]]:
        """Exact fqn match first; falls back to exact name match (which may
        be ambiguous — callers should surface all matches rather than
        silently picking one, same over-approximate-don't-drop discipline as
        edge resolution)."""
        by_fqn = self.conn.execute(
            "SELECT s.*, f.path, f.repo_id FROM symbols s JOIN files f ON f.id = s.file_id "
            "WHERE f.repo_id = ? AND s.fqn = ?",
            (repo_id, name_or_fqn),
        ).fetchall()
        if by_fqn:
            return [dict(row) for row in by_fqn]

        by_name = self.conn.execute(
            "SELECT s.*, f.path, f.repo_id FROM symbols s JOIN files f ON f.id = s.file_id "
            "WHERE f.repo_id = ? AND s.name = ?",
            (repo_id, name_or_fqn),
        ).fetchall()
        return [dict(row) for row in by_name]

    def outbound_edges(self, symbol_id: int, kind: str | None = None) -> list[dict[str, Any]]:
        sql = (
            "SELECT e.*, s.fqn AS dst_fqn, s.name AS dst_name, f.path AS dst_path "
            "FROM edges e JOIN symbols s ON s.id = e.dst_symbol_id JOIN files f ON f.id = s.file_id "
            "WHERE e.src_symbol_id = ?"
        )
        params: list[Any] = [symbol_id]
        if kind is not None:
            sql += " AND e.kind = ?"
            params.append(kind)
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def inbound_edges(self, symbol_id: int, kind: str | None = None) -> list[dict[str, Any]]:
        sql = (
            "SELECT e.*, s.fqn AS src_fqn, s.name AS src_name, f.path AS src_path "
            "FROM edges e JOIN symbols s ON s.id = e.src_symbol_id JOIN files f ON f.id = s.file_id "
            "WHERE e.dst_symbol_id = ?"
        )
        params: list[Any] = [symbol_id]
        if kind is not None:
            sql += " AND e.kind = ?"
            params.append(kind)
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def traverse_calls(self, symbol_id: int, direction: str = "out", depth: int = 1) -> list[dict[str, Any]]:
        """Breadth-first traversal of `calls` edges, bounded by depth. Each
        result is the edge that reached a newly-visited symbol (so callers
        can report the path's confidence, not just the destination)."""
        if direction not in ("out", "in"):
            raise ValueError("direction must be 'out' or 'in'")

        visited = {symbol_id}
        frontier = [symbol_id]
        results: list[dict[str, Any]] = []

        for _ in range(max(depth, 0)):
            next_frontier = []
            for sid in frontier:
                edges = self.outbound_edges(sid, kind="calls") if direction == "out" else self.inbound_edges(
                    sid, kind="calls"
                )
                for edge in edges:
                    other_id = edge["dst_symbol_id"] if direction == "out" else edge["src_symbol_id"]
                    if other_id is None or other_id in visited:
                        continue
                    visited.add(other_id)
                    results.append(edge)
                    next_frontier.append(other_id)
            frontier = next_frontier
            if not frontier:
                break

        return results
