"""The installed ``eninesites`` command, and how every command is spelled under it.

``console`` is what ``[project.scripts]`` installs: pipx keeps the package in a venv that
``python -m`` cannot reach, so ``eninesites <noun> <verb>`` must run each noun itself. The
API is the fake ``server`` fixture in ``conftest.py``; nothing here reaches a real host.
"""

from __future__ import annotations

import ast
import importlib
import json
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import FakeServer

import eninesites.artifact.__main__ as artifact
import eninesites.plan.__main__ as plan
from eninesites import __main__ as root
from eninesites.lib.cli import spelled

Run = Callable[..., tuple[int, str, str]]
SRC = Path(__file__).resolve().parents[1] / "src" / "eninesites"
PYPROJECT = SRC.parents[1] / "pyproject.toml"


def test_the_installed_command_is_console() -> None:
    scripts = tomllib.loads(PYPROJECT.read_text())["project"]["scripts"]
    module, _, name = scripts["eninesites"].partition(":")
    assert getattr(importlib.import_module(module), name) is root.console


def test_a_noun_word_runs_that_noun(server: FakeServer, run_cli: Run) -> None:
    server.add("GET", "/api/v1/plans/", [])
    code, _, err = run_cli(root.console, ["plan", "list"])
    assert (code, err) == (0, "")
    assert server.last.path == "/api/v1/plans/"


def test_a_sub_noun_is_named_with_its_dot(server: FakeServer, run_cli: Run) -> None:
    server.add("GET", "/api/v1/site/example.com/artifacts/about/urls/", {"results": []})
    code, _, err = run_cli(root.console, ["artifact.url", "list", "--slug", "about"])
    assert (code, err) == (0, "")
    assert server.last.path == "/api/v1/site/example.com/artifacts/about/urls/"


def test_any_other_word_is_a_root_verb(run_cli: Run) -> None:
    code, out, _ = run_cli(root.console, ["config"])
    assert code == 0 and "base url" in out


@pytest.mark.parametrize("word", ["lib", "plan.lib", "../plan", "nosuch"])
def test_a_word_that_is_not_a_listed_noun_is_not_imported(
    word: str, run_cli: Run
) -> None:
    code, _, err = run_cli(root.console, [word])
    assert code == 2 and "unknown verb" in err


def test_plan_list_refuses_as_json_under_json(server: FakeServer, run_cli: Run) -> None:
    server.add("GET", "/api/v1/plans/", {"detail": "No API access."}, status=403)
    code, out, err = run_cli(plan.main, ["list", "--json"])
    assert (code, out) == (2, "")
    assert json.loads(err)["status"] == 403


def _run_calls(tree: ast.AST) -> list[ast.Call]:
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "run"
    ]


@pytest.mark.parametrize(
    "main_file", sorted(SRC.rglob("__main__.py")), ids=lambda p: str(p.relative_to(SRC))
)
def test_every_node_prints_a_refusal_as_json_under_json(main_file: Path) -> None:
    calls = _run_calls(ast.parse(main_file.read_text()))
    assert calls, f"{main_file} has no run(...) call"
    for call in calls:
        assert "json_error" in {k.arg for k in call.keywords}, main_file


def test_under_python_m_every_command_is_spelled_with_python_m() -> None:
    assert spelled("eninesites.artifact.url", "list") == (
        "python -m eninesites.artifact.url list"
    )


def test_under_the_installed_command_it_is_spelled_as_typed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["/home/u/.local/bin/eninesites"])
    assert spelled("eninesites", "login") == "eninesites login"
    assert spelled("eninesites.artifact.url", "list") == "eninesites artifact.url list"
    assert plan.parser().prog == "eninesites plan"
    assert "eninesites artifact.url" in str(artifact.parser().epilog)


def test_usage_follows_the_installed_command(
    monkeypatch: pytest.MonkeyPatch, run_cli: Run
) -> None:
    monkeypatch.setattr(sys, "argv", ["/home/u/.local/bin/eninesites"])
    code, out, _ = run_cli(root.console, [])
    assert code == 0 and "eninesites site " in out and "python -m" not in out
