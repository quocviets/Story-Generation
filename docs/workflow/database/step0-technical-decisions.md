# Database — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

- **Database Stack**: PostgreSQL with `pgvector` extension.
  - **Rationale:** Approved at the Retriever Step 0 review as a replacement for ChromaDB, facilitating transactional memory management and vector search.
- **Connection Driver**: `psycopg` (version 3) + `pgvector-python` helper.
  - **Rationale:** Standard, modern, fast Python interface for PostgreSQL.
- **Connection Parameter Sourcing**: Read from environment variables with defaults:
  - `DB_HOST`: default `localhost`
  - `DB_PORT`: default `5432`
  - `DB_NAME`: default `moon`
  - `DB_USER`: default `postgres`
  - `DB_PASSWORD`: default `postgres`
- **Table Schema**:
  - Table name: `story_memory`
  - Columns: `id` (VARCHAR PK), `story_id` (VARCHAR), `chapter` (INT), `chunk_id` (INT), `title` (TEXT), `source` (TEXT), `content` (TEXT), `embedding` (VECTOR(384)).
- **Testing**: Mock the psycopg connection/cursor in unit tests to verify query composition, parameters passing, and error handling.
