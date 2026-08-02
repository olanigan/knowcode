import json
import os

import click

from .tools.symbols import SymbolsTool


@click.group()
@click.version_option(version="0.1.0")
def main():
    """KnowCode - Deterministic, token-efficient codebase understanding."""


def _resolve_repo(idx, path):
    repo = idx.get_repo_by_hash(idx.root_hash_for(path))
    if repo is None:
        click.echo(f"No index found for {path}. Run `knowcode index {path}` first.", err=True)
        raise SystemExit(1)
    return repo


def _resolve_symbol(idx, repo_id, symbol):
    matches = idx.find_symbols(repo_id, symbol)
    if not matches:
        click.echo(f"No symbol matching '{symbol}' found.")
        return []
    if len(matches) > 1:
        click.echo(f"'{symbol}' is ambiguous ({len(matches)} matches) — showing results for all:", err=True)
    return matches


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def symbols(path, output_json):
    """List symbols (functions, classes) in a file or directory."""
    tool = SymbolsTool()

    if os.path.isfile(path):
        results = [tool.scan_file(path)]
    else:
        results = tool.scan_directory(path)

    if not results:
        click.echo(f"No files with supported extensions found in: {path}")
        return

    if output_json:
        click.echo(json.dumps(results, indent=2))
    else:
        for res in results:
            if "error" in res:
                click.echo(f"  [Error] {res['file']}: {res['error']}")
                continue

            if not res.get("symbols"):
                click.echo(f"  [No symbols] {res['file']} ({res['language']})")
                continue

            click.echo(f"\n{res['file']} ({res['language']})")
            for sym in res["symbols"]:
                icons = {"function": "f", "class": "C", "method": "m", "struct": "s", "enum": "e", "type": "t", "interface": "I", "constructor": "o", "impl": "i"}
                icon = icons.get(sym["kind"], "o")
                click.echo(f"  {icon} {sym['name']} (line {sym['line']})")


@main.command()
@click.argument("query")
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option(
    "--indexed",
    is_flag=True,
    help="Query the persistent index instead of scanning live (run `knowcode index` first).",
)
def search(query, path, output_json, indexed):
    """Search for symbols matching a query."""
    if indexed:
        from .core.store import Index

        with Index() as idx:
            repo = _resolve_repo(idx, path)
            results = idx.search_symbols(query, repo_id=repo["id"])
    else:
        tool = SymbolsTool()
        results = tool.search(path, query)

    if not results:
        click.echo("No matches found.")
        return

    if output_json:
        click.echo(json.dumps(results, indent=2))
    else:
        click.echo(f"Found {len(results)} matches for '{query}':")
        for sym in results:
            location = sym.get("path", sym.get("file"))
            click.echo(f"{location}:{sym['start_line' if indexed else 'line']} - {sym['kind']} {sym.get('fqn', sym['name'])}")


@main.command(name="index")
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False))
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def index_cmd(path, output_json):
    """Build or refresh the persistent index for a repo."""
    from .core.store import Index

    with Index() as idx:
        stats = idx.index_repo(path)

    if output_json:
        click.echo(json.dumps(stats, indent=2))
    else:
        click.echo(
            f"Indexed {stats['files_indexed']} file(s), skipped {stats['files_skipped']} unchanged, "
            f"removed {stats['files_removed']}, {stats['symbols_indexed']} symbol(s) and "
            f"{stats['edges_indexed']} edge(s) added — {stats['files_errored']} error(s)."
        )


@main.command()
@click.argument("symbol")
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def refs(symbol, path, output_json):
    """Show inbound references to a symbol (who calls/uses it) — requires `knowcode index` first."""
    from .core.store import Index

    with Index() as idx:
        repo = _resolve_repo(idx, path)
        matches = _resolve_symbol(idx, repo["id"], symbol)

        results = []
        for match in matches:
            for edge in idx.inbound_edges(match["id"]):
                results.append({"target": match["fqn"], **edge})

    if output_json:
        click.echo(json.dumps(results, indent=2))
    elif not results and matches:
        click.echo("No references found.")
    else:
        for r in results:
            click.echo(f"{r['src_path']}:{r['line']} - {r['src_fqn']} -> {r['target']} [{r['confidence']}]")


@main.command(name="calls")
@click.argument("symbol")
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option(
    "--direction",
    type=click.Choice(["out", "in"]),
    default="out",
    help="out = what this symbol calls, in = who calls it (transitively, unlike `refs`).",
)
@click.option("--depth", type=int, default=1, help="Transitive call-graph depth")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def calls_cmd(symbol, path, direction, depth, output_json):
    """Show the call graph out from (or in to) a symbol, up to --depth hops — requires `knowcode index` first."""
    from .core.store import Index

    with Index() as idx:
        repo = _resolve_repo(idx, path)
        matches = _resolve_symbol(idx, repo["id"], symbol)

        results = []
        for match in matches:
            for edge in idx.traverse_calls(match["id"], direction=direction, depth=depth):
                results.append({"from": match["fqn"], **edge})

    if output_json:
        click.echo(json.dumps(results, indent=2))
    elif not results and matches:
        click.echo("No calls found.")
    else:
        arrow = "->" if direction == "out" else "<-"
        for r in results:
            other_fqn = r["dst_fqn"] if direction == "out" else r["src_fqn"]
            other_path = r["dst_path"] if direction == "out" else r["src_path"]
            click.echo(f"{r['from']} {arrow} {other_fqn} ({other_path}:{r['line']}) [{r['confidence']}]")
