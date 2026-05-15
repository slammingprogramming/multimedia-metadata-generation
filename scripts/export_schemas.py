from __future__ import annotations

import json
from pathlib import Path

from mmmeta.schemas.metadata import NormalizedAssetMetadata


def main() -> None:
    out = Path("src/mmmeta/schemas/json/normalized_asset.schema.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(NormalizedAssetMetadata.model_json_schema(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

