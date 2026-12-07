"""Exercise source archive boundaries without importing Home Assistant."""

import hashlib
import importlib
import os
import py_compile
import shutil
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT_DIRECTORY = "custom_components/zte_sms_messenger"


@pytest.fixture
def packaging_tools(monkeypatch: pytest.MonkeyPatch) -> dict[str, ModuleType]:
    """Support pytest importlib mode without importing any integration package."""
    monkeypatch.syspath_prepend(str(ROOT))
    return {
        name: importlib.import_module(f"scripts.{name}")
        for name in ("project_files", "validate_project", "build_archive")
    }


@pytest.fixture
def project_copy(tmp_path: Path, packaging_tools: dict[str, ModuleType]) -> Path:
    for name in packaging_tools["project_files"].SOURCE_FILES:
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    return tmp_path


@pytest.mark.parametrize("entrypoint", ["validate_project", "build_archive"])
@pytest.mark.parametrize("missing", [f"{COMPONENT_DIRECTORY}/archive.py", "README.md"])
def test_missing_mandatory_source_is_rejected(
    packaging_tools: dict[str, ModuleType], project_copy: Path, entrypoint: str, missing: str
) -> None:
    (project_copy / missing).unlink()

    with pytest.raises(ValueError, match="Missing mandatory source file"):
        getattr(packaging_tools[entrypoint], entrypoint)(project_copy)

    assert not (project_copy / "dist").exists()


@pytest.mark.parametrize("entrypoint", ["validate_project", "build_archive"])
@pytest.mark.parametrize(
    "unexpected", ["backup.json", "__pycache__/backup.json", "__pycache__/unknown.cpython-313.pyc"]
)
def test_unexpected_assets_are_rejected_even_inside_cache_directory(
    packaging_tools: dict[str, ModuleType], project_copy: Path, entrypoint: str, unexpected: str
) -> None:
    path = project_copy / COMPONENT_DIRECTORY / unexpected
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"synthetic": "not a source asset"}', encoding="utf-8")

    with pytest.raises(ValueError, match="Unexpected integration asset"):
        getattr(packaging_tools[entrypoint], entrypoint)(project_copy)


@pytest.mark.parametrize("entrypoint", ["validate_project", "build_archive"])
def test_symlink_cannot_replace_mandatory_source(
    packaging_tools: dict[str, ModuleType], project_copy: Path, entrypoint: str
) -> None:
    target = project_copy / "outside.py"
    target.write_text("# Synthetic external file\n", encoding="utf-8")
    link = project_copy / COMPONENT_DIRECTORY / "archive.py"
    link.unlink()
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("This platform does not allow creating test symlinks")

    with pytest.raises(ValueError, match="Symlinks and junctions are not allowed"):
        getattr(packaging_tools[entrypoint], entrypoint)(project_copy)


def test_cache_directory_symlink_is_rejected(
    packaging_tools: dict[str, ModuleType], project_copy: Path
) -> None:
    target = project_copy / "outside-cache"
    target.mkdir()
    link = project_copy / COMPONENT_DIRECTORY / "__pycache__"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("This platform does not allow creating test symlinks")

    with pytest.raises(ValueError, match="Symlinks and junctions are not allowed"):
        packaging_tools["build_archive"].build_archive(project_copy)


def test_zip_is_deterministic_and_contains_only_reviewed_source(
    packaging_tools: dict[str, ModuleType], project_copy: Path
) -> None:
    model = project_copy / COMPONENT_DIRECTORY / "model.py"
    py_compile.compile(str(model), doraise=True)
    (project_copy / ".env").write_text("SYNTHETIC_SECRET=exclude-me\n", encoding="utf-8")
    reports = project_copy / "reports"
    reports.mkdir()
    (reports / "synthetic.json").write_text("{}", encoding="utf-8")
    tools = packaging_tools["project_files"]
    assert packaging_tools["validate_project"].validate_project(project_copy)

    target = packaging_tools["build_archive"].build_archive(project_copy)
    first_bytes = target.read_bytes()
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == list(tools.SOURCE_FILES)
        assert len(archive.namelist()) == 13
        for name in tools.SOURCE_FILES:
            assert archive.read(name) == (project_copy / name).read_bytes()
        assert archive.testzip() is None

    for name in tools.SOURCE_FILES:
        os.utime(project_copy / name, (1700000000, 1700000000))
    packaging_tools["build_archive"].build_archive(project_copy)

    assert target.read_bytes() == first_bytes
    expected = f"{hashlib.sha256(first_bytes).hexdigest()}  {target.name}\n"
    assert target.with_suffix(".zip.sha256").read_text(encoding="utf-8") == expected
