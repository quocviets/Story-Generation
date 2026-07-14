"""Story chunking module -- reads chapter files and splits them recursively.

Per docs/workflow/chunking/step1-contract.md:
- Reads `chapter_*.md` files in sorted order.
- Extracts first markdown header as title.
- Recursively splits text without cutting words.
- Outputs structured dictionaries.
- Logs statistics to match verification expectations.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def split_text_recursive(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text recursively using delimiters to avoid cutting words."""
    delimiters = ["\n\n", "\n", " ", ""]

    def split_helper(txt: str, delim_idx: int) -> list[str]:
        if len(txt) <= chunk_size or delim_idx >= len(delimiters):
            return [txt]

        delim = delimiters[delim_idx]
        if delim == "":
            # Fallback to character splitting
            chunks = []
            start = 0
            while start < len(txt):
                end = min(start + chunk_size, len(txt))
                chunks.append(txt[start:end])
                if end == len(txt):
                    break
                start += chunk_size - overlap
                if start >= end:
                    start = end - 1
            return chunks

        # Split by current delimiter
        splits = txt.split(delim)
        pieces = []
        for p in splits:
            if len(p) > chunk_size:
                pieces.extend(split_helper(p, delim_idx + 1))
            else:
                pieces.append(p)

        # Merge pieces back to chunks
        chunks = []
        current_chunk = []
        current_len = 0

        for p in pieces:
            if not p:
                continue
            added = len(p) + (len(delim) if current_len > 0 else 0)
            if current_len > 0 and current_len + added > chunk_size:
                chunks.append(delim.join(current_chunk))
                # Keep elements within overlap budget
                overlap_chunk = []
                overlap_len = 0
                for prev in reversed(current_chunk):
                    prev_added = len(prev) + (len(delim) if overlap_len > 0 else 0)
                    if overlap_len + prev_added <= overlap:
                        overlap_chunk.insert(0, prev)
                        overlap_len += prev_added
                    else:
                        break
                current_chunk = overlap_chunk
                current_len = overlap_len
                added = len(p) + (len(delim) if current_len > 0 else 0)

            current_chunk.append(p)
            current_len += added

        if current_chunk:
            chunks.append(delim.join(current_chunk))

        return chunks

    raw_chunks = split_helper(text, 0)
    # Strip spaces and filter empty chunks
    return [c.strip() for c in raw_chunks if c.strip()]


def chunk_story(
    story_dir: Path | str,
    chunk_size: int = 1000,
    overlap: int = 100,
) -> list[dict[str, Any]]:
    """Read a story directory and return recursive character text split chunks."""
    story_path = Path(story_dir)
    if not story_path.exists() or not story_path.is_dir():
        raise ValueError(f"story_dir '{story_dir}' does not exist or is not a directory.")

    story_id = story_path.name
    logger.info("Story ID: %s", story_id)

    # Find all chapter files and deduplicate (Windows filesystems are case-insensitive)
    chapter_files = set(story_path.glob("chapter_*.md")) | set(story_path.glob("chapter_*.MD"))
    
    # Parse chapter numbers and sort files
    sorted_chapters: list[tuple[int, Path]] = []
    for file in chapter_files:
        match = re.search(r"chapter_(\d+)", file.name, re.IGNORECASE)
        if match:
            chap_num = int(match.group(1))
            sorted_chapters.append((chap_num, file))

    sorted_chapters.sort(key=lambda x: x[0])
    logger.info("Found %s chapters.", len(sorted_chapters))

    all_chunks = []
    for chap_num, file in sorted_chapters:
        logger.info("Chapter: %s", chap_num)
        
        try:
            content = file.read_text(encoding="utf-8")
        except Exception as exc:
            raise IOError(f"Failed to read chapter file {file}: {exc}") from exc

        # Extract title from the first header line
        title = file.stem
        for line in content.splitlines():
            line_str = line.strip()
            if line_str.startswith("#"):
                title = line_str.lstrip("#").strip()
                break

        # Split content
        text_chunks = split_text_recursive(content, chunk_size, overlap)
        logger.info("Chunks:")

        for idx, text in enumerate(text_chunks, 1):
            chunk_dict = {
                "story_id": story_id,
                "chapter": chap_num,
                "chunk_id": idx,
                "title": title,
                "source": file.name,
                "content": text,
            }
            all_chunks.append(chunk_dict)

    logger.info("Total Chunks: %s", len(all_chunks))
    return all_chunks
