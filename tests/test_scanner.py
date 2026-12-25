from pathlib import Path

from envpatrol.scanner import scan_directory, scan_file


def test_scan_file_os_patterns_and_defaults(tmp_path: Path):
    py = tmp_path / "app.py"
    py.write_text(
        "import os\n"
        "A = os.getenv('REQ_A')\n"
        "B = os.getenv('OPT_B', 'fallback')\n"
        "C = os.environ['REQ_C']\n"
        "D = os.environ.get('OPT_D', default='x')\n"
        "os.environ['WRITE_ONLY'] = '1'\n",
        encoding="utf-8",
    )
    refs = {r.name: r for r in scan_file(py)}
    assert set(refs) == {"REQ_A", "OPT_B", "REQ_C", "OPT_D"}
    assert not refs["REQ_A"].has_default
    assert refs["OPT_B"].has_default
    assert not refs["REQ_C"].has_default
    assert refs["OPT_D"].has_default


def test_scan_file_pydantic_base_settings_and_prefix(tmp_path: Path):
    py = tmp_path / "settings.py"
    py.write_text(
        "from pydantic import Field\n"
        "from pydantic_settings import BaseSettings, SettingsConfigDict\n"
        "\n"
        "class AppSettings(BaseSettings):\n"
        "    model_config = SettingsConfigDict(env_prefix='APP_')\n"
        "    secret_key: str\n"
        "    debug: bool = False\n"
        "    custom: str = Field(validation_alias='CUSTOM_TOKEN')\n",
        encoding="utf-8",
    )
    refs = {r.name: r for r in scan_file(py)}
    assert set(refs) == {"APP_SECRET_KEY", "APP_DEBUG", "CUSTOM_TOKEN"}
    assert not refs["APP_SECRET_KEY"].has_default
    assert refs["APP_DEBUG"].has_default
    assert not refs["CUSTOM_TOKEN"].has_default


def test_scan_directory_skips_venv_and_caches(tmp_path: Path):
    (tmp_path / "main.py").write_text("import os\nos.getenv('REAL_VAR')\n", encoding="utf-8")
    venv = tmp_path / ".venv" / "lib"
    venv.mkdir(parents=True)
    (venv / "ignored.py").write_text("import os\nos.getenv('VENV_VAR')\n", encoding="utf-8")

    names = [r.name for r in scan_directory(tmp_path)]
    assert names == ["REAL_VAR"]
