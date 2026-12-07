"""The reviewed source inventory of the supplied v0.1.4 integration."""

from importlib.util import source_from_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT_DIRECTORY = "custom_components/zte_sms_messenger"
COMPONENT_FILES = (
    "__init__.py",
    "archive.py",
    "config_flow.py",
    "const.py",
    "frontend/zte-sms-messenger.js",
    "manifest.json",
    "model.py",
    "strings.json",
    "translations/en.json",
    "translations/ru.json",
    "websocket_api.py",
)
SOURCE_FILES = tuple(
    sorted(["README.md", "hacs.json", *(f"{COMPONENT_DIRECTORY}/{p}" for p in COMPONENT_FILES)])
)
_COMPONENT_SOURCES = {f"{COMPONENT_DIRECTORY}/{p}" for p in COMPONENT_FILES}
_SOURCE_DIRECTORIES = {
    parent.as_posix()
    for name in _COMPONENT_SOURCES
    for parent in Path(name).parents
    if parent.as_posix() != "."
}
_PYTHON_DIRECTORIES = {
    Path(name).parent.as_posix() for name in _COMPONENT_SOURCES if name.endswith(".py")
}


def _reject_link(path: Path, root: Path) -> None:
    if path.is_symlink() or path.is_junction():
        raise ValueError(f"Symlinks and junctions are not allowed: {path.relative_to(root)}")


def _is_python_cache(path: Path, root: Path) -> bool:
    """Accept only bytecode cache paths corresponding to inventoried Python files."""
    if path.parent.name != "__pycache__" or path.suffix != ".pyc":
        return False
    try:
        source = Path(source_from_cache(str(path)))
    except ValueError:
        return False
    return source.relative_to(root).as_posix() in _COMPONENT_SOURCES


def source_files(root: Path = ROOT) -> tuple[Path, ...]:
    """Require the complete source layout and reject extra integration assets."""
    root = root.resolve()
    files = tuple(root / name for name in SOURCE_FILES)
    for path in files:
        for candidate in (path, *path.parents):
            if candidate == root:
                break
            _reject_link(candidate, root)
        if not path.is_file():
            raise ValueError(f"Missing mandatory source file: {path.relative_to(root)}")

    component = root / COMPONENT_DIRECTORY
    for path in component.rglob("*"):
        _reject_link(path, root)
        name = path.relative_to(root).as_posix()
        if path.is_dir():
            if name in _SOURCE_DIRECTORIES:
                continue
            if path.name == "__pycache__" and (
                path.parent.relative_to(root).as_posix() in _PYTHON_DIRECTORIES
            ):
                continue
        elif path.is_file():
            if name in _COMPONENT_SOURCES or _is_python_cache(path, root):
                continue
        raise ValueError(f"Unexpected integration asset: {name}")
    return files
