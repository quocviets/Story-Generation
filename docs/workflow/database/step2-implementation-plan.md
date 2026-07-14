# Database — Step 2: Implementation Plan

Status: Approved

## 1. Files to Create

| File | Purpose |
|---|---|
| app/database/__init__.py | Package marker, exposes `VectorStore`. |
| app/database/vector_store.py | Implementation of the `VectorStore` class wrapping psycopg + pgvector. |
| tests/test_vector_store.py | Unit tests verifying query execution, psycopg calls, and result mapping. |

## 2. Files to Modify

None.

## 3. Public Interface

As described in the contract.

## 4. Testing Plan

Verify:
- `count` issues the correct `SELECT COUNT(*)` statement.
- `add_documents` runs the upsert `INSERT ... ON CONFLICT` statement.
- `search` queries with `embedding <=> %s` and returns mapped records.
- SQL connections are safely handled and exceptions are propagated.
