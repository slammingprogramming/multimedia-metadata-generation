from __future__ import annotations

from pathlib import Path

from mmmeta.extractors.subtitles import parse_subtitle_file


def test_parse_subtitle_file(tmp_path: Path) -> None:
    path = tmp_path / "sample.srt"
    path.write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nhello world\n\n2\n00:00:01,000 --> 00:00:02,000\nsecond line\n",
        encoding="utf-8",
    )
    result = parse_subtitle_file(path)
    assert result.metadata["subtitle"]["segment_count"] == 2
    assert "hello world" in result.search_text

