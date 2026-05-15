# Pipelines

Built-in pipeline names:

- `default`
- `media_ingest`
- `metadata_extraction`
- `subtitle_parsing`
- `ocr_extraction`
- `whisper_transcription`
- `translation`
- `scene_analysis`
- `embedding_generation`
- `semantic_chunking`
- `llm_summarization`
- `metadata_normalization`
- `json_export`
- `vector_indexing`
- `search_indexing`
- `deduplication`
- `thumbnail_generation`
- `frame_extraction`
- `dataset_export`

All pipelines reuse real stage implementations and can be extended through plugins.

