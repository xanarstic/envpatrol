from pathlib import Path

from envpatrol.envfile import append_missing_keys, find_env_file, parse_env_file


def test_parse_env_file_handles_comments_exports_and_duplicates(tmp_path: Path):
    env_file = tmp_path / ".env.example"
    env_file.write_text(
        "# App config\n"
        "DATABASE_URL=postgres://localhost/app\n"
        "export REDIS_URL='redis://localhost:6379'\n"
        "EMPTY_KEY=\n"
        "DATABASE_URL=duplicate\n",
        encoding="utf-8",
    )
    data = parse_env_file(env_file)
    assert data.keys == {"DATABASE_URL": 2, "REDIS_URL": 3, "EMPTY_KEY": 4}
    assert data.duplicates == {"DATABASE_URL": [2, 5]}


def test_find_env_file_prefers_example_then_template(tmp_path: Path):
    assert find_env_file(tmp_path) is None
    tpl = tmp_path / ".env.template"
    tpl.write_text("A=1\n", encoding="utf-8")
    assert find_env_file(tmp_path) == tpl
    ex = tmp_path / ".env.example"
    ex.write_text("A=1\n", encoding="utf-8")
    assert find_env_file(tmp_path) == ex


def test_append_missing_keys_preserves_existing_comments(tmp_path: Path):
    env_file = tmp_path / ".env.example"
    env_file.write_text("# keep me\nFOO=bar", encoding="utf-8")
    added = append_missing_keys(env_file, ["ZED", "ALPHA", "ZED"])
    assert added == ["ALPHA", "ZED"]
    text = env_file.read_text(encoding="utf-8")
    assert "# keep me\nFOO=bar" in text
    assert "ALPHA=\nZED=\n" in text
