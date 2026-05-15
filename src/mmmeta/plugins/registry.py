from __future__ import annotations

import importlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from packaging.requirements import Requirement

from mmmeta.plugins.sdk import PluginRegistration


@dataclass(slots=True)
class PluginManifest:
    name: str
    version: str
    module: str
    dependencies: list[str]
    description: str


class PluginRegistry:
    def __init__(self) -> None:
        self.registration = PluginRegistration()
        self.manifests: dict[str, PluginManifest] = {}

    def discover(self, paths: list[Path]) -> None:
        for base in paths:
            if not base.exists():
                continue
            for manifest_path in base.rglob("plugin.json"):
                manifest = self._load_manifest(manifest_path)
                self.manifests[manifest.name] = manifest
                self._validate_dependencies(manifest.dependencies)
                package_root = str(manifest_path.parent)
                if package_root not in sys.path:
                    sys.path.insert(0, package_root)
                module = importlib.import_module(manifest.module)
                if hasattr(module, "register_plugin"):
                    module.register_plugin(self.registration)

    def _load_manifest(self, path: Path) -> PluginManifest:
        data = json.loads(path.read_text(encoding="utf-8"))
        return PluginManifest(
            name=str(data["name"]),
            version=str(data["version"]),
            module=str(data["module"]),
            dependencies=[str(item) for item in data.get("dependencies", [])],
            description=str(data.get("description", "")),
        )

    def _validate_dependencies(self, dependencies: list[str]) -> None:
        for raw in dependencies:
            Requirement(raw)
