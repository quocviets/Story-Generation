# Chunking — Step 1: Module Contract

Status: Approved

## Responsibility

Reads all chapter markdown files (`chapter_*.md`) from a story directory, splits the text recursively to avoid cutting words, and outputs a list of structured chunks with metadata.

## Inputs

- `story_dir` (Path or str): Path to the story directory.
- `chunk_size` (int, default=1000): Maximum size of each text chunk.
- `overlap` (int, default=100): Overlap character count between adjacent chunks.

## Outputs

- `chunks` (list of dicts): List of dictionaries, each containing:
  - `story_id` (str): Directory name of the story.
  - `chapter` (int): Number parsed from filename (e.g. `chapter_002.md` -> 2).
  - `chunk_id` (int): 1-based index of the chunk in the chapter.
  - `title` (str): Chapter title extracted from the first header or fallback.
  - `source` (str): Filename (e.g. `chapter_001.md`).
  - `content` (str): Split chunk text content (stripped).

## Must NOT

- Must NOT generate embeddings (Embedding module responsibility).
- Must NOT store or index vectors (Vector Store responsibility).
- Must NOT perform database queries or business operations.

## Errors

- Raise `ValueError` if `story_dir` does not exist or is not a directory.
- Propagate file system errors.
