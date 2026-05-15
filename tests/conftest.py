from __future__ import annotations

import os
from pathlib import Path

import pytest

from mmmeta.core.application import AppContext
from mmmeta.core.config import load_settings


@pytest.fixture()
async def app_context(tmp_path: Path) -> AppContext:
    os.environ["MMMETA_DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    os.environ["MMMETA_STORAGE__ARTIFACT_ROOT"] = str(tmp_path / "artifacts")
    os.environ["MMMETA_STORAGE__EXPORT_ROOT"] = str(tmp_path / "exports")
    os.environ["MMMETA_SECURITY__API_KEYS"] = '["dev-key"]'
    load_settings.cache_clear()
    return await AppContext.create()
