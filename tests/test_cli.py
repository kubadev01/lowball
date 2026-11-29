from importlib.metadata import version as get_version

import typer
from typer.testing import CliRunner

from tracker import db
from tracker.cli import app, database_path

runner = CliRunner()


def test_version_prints_package_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "lowball" in result.stdout
    assert get_version("lowball") in result.stdout


def test_help_lists_version_command():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "version" in result.stdout


def test_database_path_uses_env_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    result = database_path()
    assert result == tmp_path / "test.db"


def test_list_without_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert result.stdout == "No games tracked yet.\n"


def test_list_shows_tracked_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "001", "example1")
    db.add_game(conn, "002", "example2")
    conn.close()
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "001" in result.stdout
    assert "002" in result.stdout
    assert "example1" in result.stdout
    assert "example2" in result.stdout


def test_database_path_defaults_to_app_dir(monkeypatch, tmp_path):
    monkeypatch.delenv("LOWBALL_DB", raising=False)
    monkeypatch.setattr(typer, "get_app_dir", lambda _: tmp_path)
    result = database_path()
    assert result == tmp_path / "lowball.db"
