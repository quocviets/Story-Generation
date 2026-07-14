# Memory Manager — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

### 1. Sync vs Async
- **Decision:** Synchronous.
- **Rationale:** Memory Manager operations (database writes, cache refreshes) are I/O bound but are executed within the synchronous pipeline segment following a user's chapter acceptance. A synchronous approach keeps the transactional sequence straightforward and simplifies unit/integration testing.

### 2. Dependency Injection and Storage Gateway
- **Decision:** Inject interfaces for storage, vector indexing, caching, and embedding.
  ```python
  class MemoryManager:
      def __init__(self, persistence_gateway, vector_store, cache_client, embedding_provider):
          ...
  ```
- **Rationale:** Decouples the core business logic of Memory Manager (validation, state transition) from concrete technology details (SQL query syntax, Redis protocols, SentenceTransformers calls). This makes unit testing with mocks extremely clean.

### 3. Transaction Management & Consistency
- **Decision:** PostgreSQL transactional block with rollback, followed by vector store and cache writes.
- **Rationale:** If PostgreSQL fails, the entire sync halts immediately. If PostgreSQL succeeds but downstream systems (pgvector, Redis) fail, we roll back the PostgreSQL transaction and raise an error. This ensures we do not have dangling story state updates in PostgreSQL.

### 4. Embedding Provider Role
- **Decision:** Pass the same `embedding_provider` used in the Retriever into the `MemoryManager`.
- **Rationale:** When characters, lore, or milestones are updated, the Memory Manager needs to generate new embeddings for these text blocks before writing them to the vector store. Decoupling this through the embedding interface matches established codebase patterns.

### 5. Testing Strategy
- **Decision:** Unit tests under `tests/test_memory_manager.py` using `unittest.mock` to mock all four injected components, ensuring correct validation, state update ordering, and error rollback.
