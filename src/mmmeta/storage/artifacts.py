from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mmmeta.core.utils import sha256_file


@dataclass(slots=True)
class StoredArtifact:
    path: Path
    sha256: str


class LocalArtifactStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def put_file(self, source: Path) -> StoredArtifact:
        digest = sha256_file(source)
        target = self.root / digest[:2] / digest[2:4] / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(source.read_bytes())
        return StoredArtifact(path=target, sha256=digest)

    def put_text(self, name: str, payload: str) -> StoredArtifact:
        temp = _write_temp(self.root, name, payload)
        digest = sha256_file(temp)
        target = self.root / digest[:2] / digest[2:4] / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8")
        temp.unlink(missing_ok=True)
        return StoredArtifact(path=target, sha256=digest)


def _write_temp(root: Path, name: str, payload: str) -> Path:
    temp = root / f".{name}.tmp"
    temp.write_text(payload, encoding="utf-8")
    return temp
