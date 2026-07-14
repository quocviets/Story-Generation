# Chunking — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

- **Splitter Implementation**: Pure Python recursive character text splitting.
  - **Rationale:** Avoids importing heavy LangChain dependencies, keeping the application lightweight, fast, and easy to deploy while achieving exact recursive splitting behaviors (splitting on boundaries `\n\n`, `\n`, ` `, and `""`).
- **File Parsing**: Read markdown files matched by `chapter_*.md` glob in the story directory, sorting them numerically to preserve correct chapter ordering.
- **Title Extraction**: Use the first heading (e.g. `# Title` or `## Title`) in the markdown file as the chapter `title`, falling back to the filename if no heading is found.
- **Testing**: Run against the existing `tests/test_story_chunking.py` test suite.
