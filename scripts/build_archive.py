"""Build and verify a source-only integration ZIP; never deploy it."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

if __package__:
    from .project_files import COMPONENT_DIRECTORY, ROOT, SOURCE_FILES, source_files
else:
    from project_files import COMPONENT_DIRECTORY, ROOT, SOURCE_FILES, source_files


def build_archive(root: Path = ROOT) -> Path:
    """Package the existing integration layout without tests, caches or secrets."""
    root = root.resolve()
    files = source_files(root)
    component = root / COMPONENT_DIRECTORY
    version = json.loads((component / "manifest.json").read_text(encoding="utf-8"))["version"]
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]*", version):
        raise ValueError("Manifest version must be safe to use in an archive filename")
    output = root / "dist"
    if output.is_symlink() or output.is_junction():
        raise ValueError("Archive output directory must not be a symlink or junction")
    output.mkdir(exist_ok=True)
    target = output / f"zte-sms-messenger-v{version}.zip"
    checksum = target.with_suffix(".zip.sha256")
    if any(path.is_symlink() or path.is_junction() for path in (target, checksum)):
        raise ValueError("Archive outputs must not be symlinks or junctions")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(
                path.relative_to(root).as_posix(), date_time=(1980, 1, 1, 0, 0, 0)
            )
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(target) as archive:
        if archive.namelist() != list(SOURCE_FILES):
            raise RuntimeError("Archive source inventory differs from the reviewed layout")
        if archive.testzip() is not None:
            raise RuntimeError("Archive integrity check failed")
        archived_manifest = json.loads(
            archive.read("custom_components/zte_sms_messenger/manifest.json")
        )
        if archived_manifest["version"] != version:
            raise RuntimeError("Archive version differs from source")
        for path in files:
            if archive.read(path.relative_to(root).as_posix()) != path.read_bytes():
                raise RuntimeError("Archive content differs from source")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    checksum.write_text(f"{digest}  {target.name}\n", encoding="utf-8", newline="\n")
    return target


def main() -> None:
    target = build_archive()
    print(f"Verified integration ZIP: {target.name} ({len(SOURCE_FILES)} source files)")


if __name__ == "__main__":
    main()
