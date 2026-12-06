# Dates outside the UTC range

A local ISO 8601 timestamp can parse successfully but fall outside Python's date
range after applying its offset. Treat that timestamp like any other invalid
timestamp, not as a failure of the whole file.

- Without `--strict`, reject only the affected record as `invalid_timestamp`,
  retaining its input row number, and analyze later valid records.
- With `--strict`, stop on that same record with the usual row diagnostic and
  exit code 2.
- Keep timezone requirements, valid UTC conversion and report schema unchanged.

The CLI tests cover CSV above the upper boundary and JSONL below the lower
boundary. Each checks the report and exit codes with and without `--strict`.
