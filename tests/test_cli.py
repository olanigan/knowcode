import os

from click.testing import CliRunner

from knowcode.cli import main

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _run(runner, args, env):
    return runner.invoke(main, args, env=env, catch_exceptions=False)


def test_index_then_refs_and_calls(tmp_path):
    runner = CliRunner()
    env = {"XDG_DATA_HOME": str(tmp_path)}
    python_fixtures = os.path.join(FIXTURES, "python")

    index_result = _run(runner, ["index", python_fixtures], env)
    assert index_result.exit_code == 0
    assert "5 symbol(s) and 1 edge(s) added" in index_result.output

    refs_result = _run(runner, ["refs", "inner_helper", python_fixtures], env)
    assert refs_result.exit_code == 0
    assert "top_level_function -> top_level_function.inner_helper [resolved]" in refs_result.output

    calls_result = _run(runner, ["calls", "top_level_function", python_fixtures], env)
    assert calls_result.exit_code == 0
    assert "top_level_function -> top_level_function.inner_helper" in calls_result.output

    calls_in_result = _run(
        runner, ["calls", "inner_helper", python_fixtures, "--direction", "in"], env
    )
    assert calls_in_result.exit_code == 0
    assert "top_level_function.inner_helper <- top_level_function" in calls_in_result.output


def test_refs_without_index_errors(tmp_path):
    runner = CliRunner()
    env = {"XDG_DATA_HOME": str(tmp_path)}
    python_fixtures = os.path.join(FIXTURES, "python")

    result = _run(runner, ["refs", "inner_helper", python_fixtures], env)
    assert result.exit_code == 1
    assert "Run `knowcode index" in result.output


def test_refs_unknown_symbol(tmp_path):
    runner = CliRunner()
    env = {"XDG_DATA_HOME": str(tmp_path)}
    python_fixtures = os.path.join(FIXTURES, "python")

    _run(runner, ["index", python_fixtures], env)
    result = _run(runner, ["refs", "does_not_exist", python_fixtures], env)
    assert result.exit_code == 0
    assert "No symbol matching" in result.output


def test_search_indexed_flag(tmp_path):
    runner = CliRunner()
    env = {"XDG_DATA_HOME": str(tmp_path)}
    python_fixtures = os.path.join(FIXTURES, "python")

    _run(runner, ["index", python_fixtures], env)
    result = _run(runner, ["search", "greet", python_fixtures, "--indexed"], env)
    assert result.exit_code == 0
    assert "Greeter.greet" in result.output

    live_result = _run(runner, ["search", "greet", python_fixtures], env)
    assert live_result.exit_code == 0
    assert "Greeter.greet" in live_result.output
