# Story Analyzer — Step 0: Technical Decision Review

Status: Approved

## Technical Decisions

### 1. Extraction Mechanism (LLM-based)
- **Decision:** LLM-based structured information extraction using prompt templates.
- **Rationale:** Processing natural language chapter text to extract characters, events, locations, and state changes cannot be reliably done with regular expressions. An LLM prompt asking for JSON format is standard and robust.

### 2. Sync vs Async
- **Decision:** Asynchronous.
- **Rationale:** Calling downstream LLM APIs for information extraction is a network-bound, high-latency task. An async signature matches the async behavior of the `LLM Writer`.

### 3. Consolidated Prompt (Single LLM Call)
- **Decision:** Merge Character, Event, Milestone, World, and Timeline extractions into a single structured JSON extraction prompt.
- **Rationale:** Running separate LLM calls for each sub-analyzer (e.g. 5+ distinct LLM calls per chapter) would be slow and expensive. A single consolidated LLM call retrieving a structured JSON object is the most cost-effective and fastest solution for the MVP.

### 4. Dependency Injection
- **Decision:** Inject the `LLMClient` (or LLM API provider) via the constructor:
  ```python
  class StoryAnalyzer:
      def __init__(self, llm_client: Any) -> None:
          ...
  ```
- **Rationale:** Keeps the analyzer decoupled from specific model configurations and environment setups, allowing mock-based unit tests.

### 5. Testing Strategy
- **Decision:** Unit tests using `unittest.mock` to mock LLM Client responses, verifying correct JSON parsing, format validation, and error propagation.
