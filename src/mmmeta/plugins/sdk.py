from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

StageFunc = Callable[..., Any]


@dataclass(slots=True)
class PluginRegistration:
    pipelines: dict[str, list[str]] = field(default_factory=dict)
    stages: dict[str, StageFunc] = field(default_factory=dict)
    providers: dict[str, object] = field(default_factory=dict)
    exporters: dict[str, object] = field(default_factory=dict)
    metadata_extractors: dict[str, object] = field(default_factory=dict)
    vectorstores: dict[str, object] = field(default_factory=dict)
