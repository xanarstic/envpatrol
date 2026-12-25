import json
from pathlib import Path

from envpatrol.cli import main


def test_cli_check_passes_when_in_sync(tmp_path: Path, capsys):
    (tmp_path / "app.py").write_text("import os\nos.getenv('API_KEY')\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("API_KEY=\n", encoding="utf-8")

    code = main(["check", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "OK:" in out


def test_cli_check_detects_missing_and_unused_and_strict(tmp_path: Path, capsys):
    (tmp_path / "app.py").write_text("import os\nos.environ['DB_URL']\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("OLD_KEY=1\n", encoding="utf-8")

    code = main(["check", str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["ok"] is False
    assert [m["key"] for m in payload["missing"]] == ["DB_URL"]
    assert payload["missing"][0]["required"] is True
    assert [u["key"] for u in payload["unused"]] == ["OLD_KEY"]

    # When only unused exists, non-strict passes while --strict fails.
    (tmp_path / ".env.example").write_text("DB_URL=\nOLD_KEY=1\n", encoding="utf-8")
    assert main(["check", str(tmp_path)]) == 0
    capsys.readouterr()
    assert main(["check", str(tmp_path), "--strict"]) == 1


def test_cli_fix_and_ignore(tmp_path: Path, capsys):
    (tmp_path / "app.py").write_text(
        "import os\nos.getenv('NEW_KEY')\nos.getenv('IGNORED_KEY')\n", encoding="utf-8"
    )
    (tmp_path / ".env.example").write_text("# header\n", encoding="utf-8")

    code = main(["check", str(tmp_path), "--fix", "--ignore", "IGNORED_KEY"])
    capsys.readouterr()
    assert code == 0
    env_text = (tmp_path / ".env.example").read_text(encoding="utf-8")
    assert "NEW_KEY=" in env_text
    assert "IGNORED_KEY" not in env_text
