# Embedding — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/embedding/__init__.py | Package marker, exposes `SentenceTransformerEmbedding`. |
| app/embedding/embedding.py | Implementation of the `SentenceTransformerEmbedding` client class. |
| tests/test_embedding.py | Unit tests verifying embedding generation shape and error states. |

## 2. Files to Modify

None.

## 3. Public Interface

As described in the contract.

## 4. Testing Plan

Verify:
- Loading the model works.
- `embed_query` on a string returns a list of length 384.
- `embed_texts` on a list of length 2 returns a list of length 2, containing lists of length 384.
- Empty query raises `ValueError`.
- `embed_chunks` correctly maps chunk contents to embeddings.
