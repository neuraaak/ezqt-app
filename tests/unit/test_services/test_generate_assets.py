"""Asset generation follows the active startup paths."""

from unittest.mock import patch

from ezqt_app.services.bootstrap import generate_assets
from ezqt_app.services.config import get_config_service
from ezqt_app.utils import runtime_paths


def test_should_generate_assets_in_active_custom_bin(tmp_path, monkeypatch):
    project = tmp_path / "project"
    assets = tmp_path / "custom-assets"
    get_config_service().set_project_root(project)
    monkeypatch.setattr(runtime_paths, "_bin_path", assets)
    assert generate_assets()
    assert (assets / "config/app.config.yaml").is_file()
    assert list((assets / "themes").glob("*.qss"))
    assert list((assets / "translations").glob("*.ts"))
    assert not (project / "bin").exists()


def test_should_retain_default_paths_before_startup(monkeypatch):
    from ezqt_app.services.application.file_service import FileService

    monkeypatch.setattr(get_config_service(), "_project_root", None)
    monkeypatch.setattr(runtime_paths, "_bin_path", None)
    with patch.object(
        FileService, "generate_all_assets", return_value=True
    ) as generate:
        assert generate_assets()
    generate.assert_called_once()
    assert FileService()._bin == runtime_paths.APP_PATH / "bin"
