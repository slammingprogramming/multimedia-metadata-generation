# Troubleshooting

- If `POST /search` returns no results, ensure assets have been ingested and processed.
- If provider calls fail, the heuristic offline provider remains available for summaries and embeddings.
- If FTS queries fail on SQLite, verify the database was initialized with FTS5 support.
- If `parquet` export fails, install `pyarrow` or the `.[parquet]` extra.

