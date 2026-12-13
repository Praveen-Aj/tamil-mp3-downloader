"""Tests for hosted deployment storage overrides."""

from pathlib import Path

from config.settings import Settings


def test_deployment_data_dir_overrides_desktop_paths(monkeypatch, tmp_path: Path) -> None:
    data_dir = tmp_path / "persistent-data"
    config_file = tmp_path / "settings.json"
    config_file.write_text(
        '{"download": {"output_dir": "C:\\\\Users\\\\Desktop\\\\Songs"}, '
        '"library": {"database_path": "C:\\\\Users\\\\Desktop\\\\library.db"}}',
        encoding="utf-8",
    )

    monkeypatch.setenv("TAMIL_MP3_DATA_DIR", str(data_dir))
    monkeypatch.delenv("TAMIL_MP3_DOWNLOAD_DIR", raising=False)
    monkeypatch.delenv("TAMIL_MP3_LIBRARY_DB", raising=False)

    settings = Settings(config_file=config_file)

    assert settings.output_dir == (data_dir / "downloads").resolve()
    assert settings.library_db_path == (data_dir / "library.db").resolve()
    assert settings.user_data_dir == data_dir


def test_explicit_hosted_paths_take_precedence(monkeypatch, tmp_path: Path) -> None:
    download_dir = tmp_path / "downloads"
    library_db = tmp_path / "library.db"
    monkeypatch.setenv("TAMIL_MP3_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("TAMIL_MP3_DOWNLOAD_DIR", str(download_dir))
    monkeypatch.setenv("TAMIL_MP3_LIBRARY_DB", str(library_db))

    settings = Settings(config_file=tmp_path / "settings.json")

    assert settings.output_dir == download_dir.resolve()
    assert settings.library_db_path == library_db.resolve()
