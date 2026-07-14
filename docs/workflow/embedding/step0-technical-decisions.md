# Embedding — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

- **Model Selection**: `all-MiniLM-L6-v2` from SentenceTransformers.
  - **Rationale:** Standard, fast, CPU-efficient, and produces 384-dimensional vector embeddings, matching the approved retriever design choices.
- **Initialization**: Load the model synchronously in the constructor, keeping it in memory.
- **Testing**: Add unit tests checking query embedding, text list embedding, and chunk list embedding output shape.
