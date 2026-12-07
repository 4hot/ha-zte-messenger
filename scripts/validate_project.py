"""Validate the integration's local metadata without importing Home Assistant."""

import json
from pathlib import Path
from typing import Any

if __package__:
    from .project_files import COMPONENT_DIRECTORY, ROOT, source_files
else:
    from project_files import COMPONENT_DIRECTORY, ROOT, source_files


def read_json(path: Path, root: Path = ROOT) -> dict[str, Any]:
    """Read a JSON object; malformed or unexpected data fails CI."""
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path.relative_to(root)}")
    return value


def leaf_keys(value: dict[str, Any], prefix: str = "") -> set[str]:
    """Compare translation structure without exposing translated values."""
    keys: set[str] = set()
    for key, child in value.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(child, dict):
            keys.update(leaf_keys(child, path))
        elif isinstance(child, str):
            keys.add(path)
        else:
            raise ValueError(f"Translation value must be text: {path}")
    return keys


def validate_project(root: Path = ROOT) -> str:
    """Validate source structure and versioned UI assets without network calls."""
    root = root.resolve()
    files = source_files(root)
    component = root / COMPONENT_DIRECTORY
    manifest = read_json(component / "manifest.json", root)
    if manifest.get("domain") != component.name:
        raise ValueError("Manifest domain must match the integration directory")
    version = manifest.get("version")
    if not isinstance(version, str) or not version:
        raise ValueError("Manifest must define a version")
    if manifest.get("requirements") != []:
        raise ValueError("Review runtime dependencies before adding any to this integration")
    for path in files:
        if path.suffix == ".json":
            read_json(path, root)
    expected = leaf_keys(read_json(component / "strings.json", root))
    for translation in (component / "translations").glob("*.json"):
        actual = leaf_keys(read_json(translation, root))
        if actual != expected:
            raise ValueError(f"Translation keys differ: {translation.name}")
    init_source = (component / "__init__.py").read_text(encoding="utf-8")
    if f"?v={version}" not in init_source:
        raise ValueError("Frontend cache version must match manifest.version")
    return f"Integration metadata OK: {manifest['domain']} {version}"


def main() -> None:
    print(validate_project())


if __name__ == "__main__":
    main()
