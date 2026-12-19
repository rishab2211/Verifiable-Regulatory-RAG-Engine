# Decisions

Each entry: what we chose, why, and the number or problem behind it.

## Task 1: Setup
- **One Postgres for vectors, keyword search and page text.** Fewer services to run, and one SQL query can combine them. Cost: a dedicated vector database may scale better at many millions of chunks.
- **A separate `pages` table.** The citation check needs the full page text, not the chunk the model was shown.
- **`tsv` is a generated column.** Postgres keeps it in step with the content, so our code cannot forget to update it.
- **Port 5433.** Another project's Postgres already uses 5432.
