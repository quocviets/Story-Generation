# Prompt Builder — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

### 1. Sync vs Async
- **Decision:** Synchronous.
- **Rationale:** Prompt Builder is a pure text-formatting module. It processes internal data objects into a formatted final prompt string. It does not perform network, database, or disk I/O itself. Keeping it synchronous simplifies implementation, testing, and debugging.

### 2. Templating Engine Selection
- **Decision:** Native Python string formatting (using f-strings and Python's built-in formatting functions) rather than an external template engine like Jinja2.
- **Rationale:** Aligns with the YAGNI principle. Keeps the repository dependency-free for templates. Formatting lists of data (e.g., characters or retrieved context blocks) will be handled via dedicated formatting helper functions in Python before interpolation.

### 3. Template Location & Loading Strategy
- **Decision:** Dynamic loading from the `prompts/` directory.
- **Rationale:** Separates prompt structures from python source code, allowing rapid template modification without backend logic redeployment. Reads files on request (caching can be introduced later if performance measurements warrant it).

### 4. Data Interface Shape
- **Decision:** Defined typed interfaces using Python standard TypedDicts/dataclasses.
- **Inputs:**
  - `user_request` (str)
  - `story_state` (dict)
  - `planning_result` (str)
  - `retrieved_context` (list of dicts)
- **Output:**
  - `final_prompt` (str)

### 5. Testing Strategy
- **Decision:** Synchronous `pytest` unit tests with mocked input payloads to verify template interpolation, list formatting, and robust handling of missing or empty fields.
