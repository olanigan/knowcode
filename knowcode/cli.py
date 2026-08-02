import json
import os

import click

from .tools.symbols import SymbolsTool


@click.group()
@click.version_option(version="0.1.0")
def main():
    """KnowCode - Deterministic, token-efficient codebase understanding."""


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
            repo = idx.get_repo_by_hash(idx.root_hash_for(path))
            if repo is None:
                click.echo(f"No index found for {path}. Run `knowcode index {path}` first.", err=True)
                raise SystemExit(1)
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
            f"removed {stats['files_removed']}, {stats['symbols_indexed']} symbol(s) added "
            f"— {stats['files_errored']} error(s)."
        )
