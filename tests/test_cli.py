from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from mmmeta.cli.main import app

runner = CliRunner()


def test_validate_subtitles(tmp_path: Path) -> None:
    subtitle = tmp_path / "sample.srt"
    subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\nhello\n", encoding="utf-8")
    result = runner.invoke(app, ["validate", str(subtitle)])
    assert result.exit_code == 0
    assert "segment_count" in result.stdout

