# 1. Overall Architecture

## Purpose

AI Story Engine là hệ thống chịu trách nhiệm lập kế hoạch, sinh nội dung và duy trì tính nhất quán của một câu chuyện dài.

Hệ thống được thiết kế theo kiến trúc Pipeline, trong đó mỗi module chỉ đảm nhiệm một nhiệm vụ duy nhất.

---

## Overall Pipeline

```text
User Input
      │
      ▼
Story Planner
      │
      ▼
Event Planner
      │
      ▼
Chapter Planner
      │
      ▼
Retriever (RAG)
      │
      ▼
Prompt Builder
      │
      ▼
LLM Writer
      │
      ▼
Story Analyzer
      │
      ▼
Memory Manager
      │
      ▼
Database Update
```

---

## Module Responsibilities

| Module | Responsibility |
|---------|----------------|
| Story Planner | Xây dựng kế hoạch tổng thể của câu chuyện |
| Event Planner | Chọn Event cần thực hiện |
| Chapter Planner | Lập kế hoạch cho chapter hiện tại |
| Retriever | Truy xuất thông tin liên quan từ Memory |
| Prompt Builder | Xây dựng Prompt cho LLM |
| LLM Writer | Sinh nội dung chapter |
| Story Analyzer | Phân tích chapter sau khi sinh |
| Memory Manager | Cập nhật Story State và Memory |
| Database Update | Đồng bộ PostgreSQL, Vector Database và Cache |

---

## Design Principles

- Single Responsibility: Mỗi module chỉ đảm nhiệm một nhiệm vụ.
- Stateless Pipeline: Các module không lưu trạng thái cục bộ.
- Source of Truth: PostgreSQL là nguồn dữ liệu chính.
- Semantic Retrieval: Context được lấy từ Vector Database.
- Extensible Architecture: Có thể bổ sung module mới mà không ảnh hưởng Pipeline.

---

## Future Modules

- Continuity Checker
- Timeline Manager
- Character Consistency Checker
- World State Manager
- Power System Manager
- Relationship Manager
- NPC Behavior Manager

# 2. Memory System

## Purpose

Memory System chịu trách nhiệm quản lý toàn bộ dữ liệu của câu chuyện, bao gồm lưu trữ, truy xuất và đồng bộ dữ liệu giữa các thành phần của hệ thống.

Mỗi loại dữ liệu sẽ được lưu trên một hệ thống phù hợp nhằm tối ưu hiệu năng và khả năng mở rộng.

---

## Overall Architecture

```text
                         Memory System
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
        ▼                      ▼                      ▼
   PostgreSQL             Vector Database          Redis
        │                      │                      │
 Source of Truth        Semantic Retrieval     Working Memory
```

---

## Component Responsibilities

| Component | Responsibility |
|-----------|----------------|
| PostgreSQL | Lưu trạng thái chính thức của câu chuyện |
| Vector Database | Lưu Embedding phục vụ Semantic Retrieval |
| Redis | Lưu Working Context và Cache |

---

# 2.1 Source of Truth

## PostgreSQL

PostgreSQL lưu toàn bộ trạng thái hiện tại của câu chuyện.

Ví dụ:

- Story
- Character
- Event
- Milestone
- Timeline
- Story State
- World Configuration

Mọi thay đổi đều được cập nhật vào PostgreSQL trước.

---

# 2.2 Semantic Retrieval

## Embedding Pipeline

Story Analyzer sẽ chuyển thông tin của câu chuyện thành Embedding để phục vụ Semantic Search.

```text
Story Analyzer
        │
        ▼
Extract Information
        │
        ▼
Chunking
        │
        ▼
Embedding
        │
        ▼
Vector Database
```

---

## Embedding Collections

```text
Vector Database
│
├── Character Embeddings
├── Event Embeddings
├── World Embeddings
├── Chapter Embeddings
└── Lore Embeddings
```

Mỗi Collection lưu Embedding của một loại dữ liệu nhằm tăng độ chính xác khi Retrieval.

Lưu ý:

Vector Database **không lưu Story State**.

Vector Database chỉ lưu Embedding của dữ liệu phục vụ Semantic Search.

---

## Retrieval Pipeline

```text
User Request
      │
      ▼
Retriever
      │
      ▼
Embedding Search
      │
      ▼
Relevant Context
      │
      ▼
Prompt Builder
```

Retriever chỉ truy xuất dữ liệu.

Retriever không cập nhật Database.

---

# 2.3 Working Memory

## Redis

Redis lưu dữ liệu tạm thời trong quá trình Generate.

Ví dụ:

- Prompt Cache
- Retrieval Cache
- Working Context
- Draft
- Generation History

Redis không lưu dữ liệu lâu dài.

---

# 2.4 Memory Update

Sau khi một Chapter được sinh:

```text
Generated Chapter
        │
        ▼
Story Analyzer
        │
        ▼
Memory Manager
        │
        ├──────────────┬──────────────┐
        ▼              ▼              ▼
 PostgreSQL      Vector Database     Redis
```

Memory Manager chịu trách nhiệm đồng bộ dữ liệu giữa các hệ thống.

---

# 2.5 Storage Strategy

## MVP

```text
PostgreSQL
      +
ChromaDB
      +
Redis
```

---

## Production

```text
PostgreSQL
      +
Qdrant
      +
Redis
```

---

## Why Qdrant?

Qdrant phù hợp với Production vì:

- Khả năng mở rộng tốt.
- Metadata Filtering mạnh.
- Hỗ trợ cập nhật Embedding hiệu quả.
- Phù hợp với dữ liệu lớn.

ChromaDB phù hợp với:

- MVP
- Prototype
- Local Development

---

## Design Principles

- PostgreSQL là Source of Truth.
- Vector Database chỉ lưu Embedding.
- Redis chỉ lưu Working Memory.
- Mỗi hệ thống chỉ đảm nhiệm một vai trò duy nhất.
# 3. Planning System

## Purpose

Planning System chịu trách nhiệm lập kế hoạch cho câu chuyện.

Hệ thống được chia thành nhiều tầng, mỗi tầng chỉ giải quyết một phạm vi lập kế hoạch cụ thể.

Planning System không sinh nội dung chapter.

Nó chỉ tạo kế hoạch và chuyển cho Prompt Builder.

---

## Overall Workflow

```text
Story State
      │
      ▼
Story Planner
      │
      ▼
Event Planner
      │
      ▼
Chapter Planner
      │
      ▼
Planning Result
```

---

## 3.1 Story Planner

### Responsibility

Story Planner chịu trách nhiệm lập kế hoạch ở mức toàn bộ câu chuyện.

Story Planner quyết định:

- Hướng phát triển của câu chuyện.
- Arc tiếp theo (Future).
- Event chính cần diễn ra.
- Tiến độ tổng thể của Story.

Story Planner không quan tâm chi tiết của từng Chapter.

---

### Input

- Story State
- User Instruction
- Story Progress

---

### Output

```text
Current Story Goal

↓

Current Event
```

---

## 3.2 Event Planner

### Responsibility

Event Planner chịu trách nhiệm quản lý Event hiện tại.

Event Planner sẽ:

- Kiểm tra Trigger.
- Kiểm tra Objective.
- Kiểm tra Milestone.
- Chọn Event tiếp theo.

---

### Input

- Story State
- Current Event
- Trigger
- Priority

---

### Output

```text
Selected Event

↓

Current Milestone
```

---

## 3.3 Chapter Planner

### Responsibility

Chapter Planner lập kế hoạch cho Chapter tiếp theo.

Chapter Planner quyết định:

- Goal
- Required Characters
- Required Locations
- Tone
- Ending

Chapter Planner không sinh nội dung.

---

### Input

- Current Event
- Current Milestone
- Story State
- User Instruction

---

### Output

```json
{
    "chapter": 15,
    "event_id": "EVT_003",
    "milestone_id": "MS_002",
    "goal": "Arthur gặp Elder Chen và nhận nhiệm vụ.",
    "required_characters": [
        "Arthur",
        "Elder Chen"
    ],
    "required_locations": [
        "Outer Sect Hall"
    ],
    "tone": "calm",
    "ending": "cliffhanger"
}
```

Planning Result sẽ được Prompt Builder sử dụng để tạo Prompt cho LLM.

---

## Planning Flow

```text
Load Story State
        │
        ▼
Story Planner
        │
        ▼
Event Planner
        │
        ▼
Evaluate Trigger
        │
        ▼
Calculate Priority
        │
        ▼
Select Event
        │
        ▼
Select Milestone
        │
        ▼
Chapter Planner
        │
        ▼
Planning Result
```

---

## Design Principles

- Planning chỉ quyết định **điều gì sẽ xảy ra**.
- Planning không sinh nội dung.
- Planning không gọi LLM.
- Planning không cập nhật Database.
- Mỗi lần Generate chỉ tạo kế hoạch cho một Chapter.

# 4. Retrieval System

## Purpose

Retrieval System chịu trách nhiệm truy xuất những thông tin liên quan từ Vector Database để cung cấp ngữ cảnh (Context) cho Prompt Builder.

Retriever không sinh dữ liệu mới và không cập nhật Database.

---

## Retrieval Pipeline

```text
User Request
      │
      ▼
Generate Query
      │
      ▼
Embedding
      │
      ▼
Semantic Search
      │
      ▼
Retrieved Context
      │
      ▼
Prompt Builder
```

---

## Input

Retriever sử dụng các nguồn thông tin sau:

- User Instruction
- Planning Result
- Story State

---

## Output

Retriever trả về danh sách Context phù hợp.

Ví dụ:

```json
[
    {
        "type": "Character",
        "id": "Arthur",
        "score": 0.92
    },
    {
        "type": "Event",
        "id": "EVT_003",
        "score": 0.89
    },
    {
        "type": "Lore",
        "id": "Magic_System",
        "score": 0.85
    }
]
```

---

## Retrieval Flow

```text
Planning Result
        │
        ▼
Build Query
        │
        ▼
Embedding Model
        │
        ▼
Vector Database
        │
        ▼
Top-K Results
        │
        ▼
Context Ranking
        │
        ▼
Retrieved Context
```

---

## Retrieval Sources

Retriever có thể tìm kiếm từ nhiều Collection khác nhau.

```text
Vector Database
│
├── Character Embeddings
├── Event Embeddings
├── World Embeddings
├── Chapter Embeddings
└── Lore Embeddings
```

Trong MVP, Retriever sẽ tìm kiếm trên toàn bộ Collection.

Sau này có thể bổ sung Metadata Filter để tối ưu tốc độ và độ chính xác.

---

## Top-K Retrieval

Retriever chỉ lấy K kết quả có độ tương đồng cao nhất.

Ví dụ:

```text
Top K = 5
```

Kết quả sẽ được sắp xếp theo Similarity Score giảm dần.

---

## Responsibilities

Retriever chịu trách nhiệm:

- Xây dựng Query.
- Sinh Query Embedding.
- Thực hiện Semantic Search.
- Trả về Context phù hợp.

Retriever không:

- Sinh nội dung.
- Cập nhật Database.
- Quyết định Event.
- Chỉnh sửa Story State.

---

## Design Principles

- Retrieval chỉ sử dụng Semantic Search.
- Không thay đổi dữ liệu trong Database.
- Chỉ trả về Context liên quan.
- Prompt Builder quyết định cách sử dụng Context.
# 5. Prompt Builder

## Purpose

Prompt Builder chịu trách nhiệm xây dựng Prompt hoàn chỉnh cho LLM.

Nó tổng hợp toàn bộ Context từ Engine thành một Prompt thống nhất.

Prompt Builder không quyết định nội dung câu chuyện và không cập nhật dữ liệu.

---

## Overall Workflow

```text
Planning Result
       │
       ├──────────────┐
       │              │
       ▼              ▼
Story State    Retrieved Context
       │              │
       └──────┬───────┘
              ▼
      User Instruction
              │
              ▼
        Prompt Builder
              │
              ▼
         Final Prompt
              │
              ▼
          LLM Writer
```

---

## Input

Prompt Builder sử dụng các nguồn dữ liệu sau:

- Planning Result
- Story State
- Retrieved Context
- User Instruction

---

## Prompt Structure

```text
System Prompt
      │
      ▼
Story State
      │
      ▼
Planning Result
      │
      ▼
Retrieved Context
      │
      ▼
User Instruction
      │
      ▼
Writing Constraints
      │
      ▼
Final Prompt
```

---

## Responsibilities

Prompt Builder chịu trách nhiệm:

- Ghép các thành phần của Prompt.
- Chuẩn hóa định dạng Prompt.
- Loại bỏ Context trùng lặp.
- Sắp xếp Context theo mức độ quan trọng.
- Sinh Final Prompt.

Prompt Builder không:

- Sinh nội dung truyện.
- Thay đổi Story State.
- Truy xuất Vector Database.
- Gọi Database.

---

## Prompt Sections

Final Prompt gồm các phần sau:

### 1. System Prompt

Quy định vai trò của LLM.

Ví dụ:

- Là AI Story Writer.
- Tuân thủ Planning Result.
- Không phá vỡ Story State.

---

### 2. Story State

Thông tin hiện tại của câu chuyện.

Ví dụ:

- Current Chapter
- Current Event
- Current Milestone
- Current Characters
- Current Locations

---

### 3. Planning Result

Kế hoạch của chapter.

Ví dụ:

- Goal
- Required Characters
- Required Locations
- Tone
- Ending

---

### 4. Retrieved Context

Context được Retriever lấy từ Vector Database.

Ví dụ:

- Character Memories
- Event Memories
- Lore
- Previous Chapters

---

### 5. User Instruction

Yêu cầu của người dùng.

Ví dụ:

- Viết tiếp.
- Viết dài hơn.
- Thêm yếu tố hài hước.

---

### 6. Writing Constraints

Các quy tắc mà LLM phải tuân thủ.

Ví dụ:

- Không thay đổi Story State.
- Không tự tạo Character mới nếu Planner không yêu cầu.
- Không bỏ qua Goal của Chapter.
- Giữ tính nhất quán của câu chuyện.

---

## Output

Prompt Builder trả về một Final Prompt duy nhất.

```text
Planning Result
        │
Story State
        │
Retrieved Context
        │
User Instruction
        │
Writing Constraints
        │
        ▼
     Final Prompt
```

Final Prompt sẽ được gửi trực tiếp tới LLM Writer.

---

## Design Principles

- Chỉ xây dựng Prompt.
- Không sinh nội dung.
- Không chỉnh sửa dữ liệu.
- Không truy xuất Database.
- Mỗi Chapter chỉ sinh một Final Prompt.

# 6. LLM Writer

## Purpose

LLM Writer chịu trách nhiệm giao tiếp với Large Language Model (LLM) để sinh nội dung chapter.

LLM Writer chỉ nhận Final Prompt và trả về Generated Chapter.

Nó không tham gia lập kế hoạch, truy xuất dữ liệu hay cập nhật hệ thống.

---

## Overall Workflow

```text
Final Prompt
      │
      ▼
LLM Writer
      │
      ▼
Language Model
      │
      ▼
Generated Chapter
```

---

## Input

- Final Prompt

---

## Output

- Generated Chapter

---

## Responsibilities

LLM Writer chịu trách nhiệm:

- Gửi Prompt đến LLM.
- Nhận kết quả từ LLM.
- Kiểm tra lỗi khi gọi API.
- Trả kết quả về Story Analyzer.

LLM Writer không:

- Lập kế hoạch.
- Truy xuất Memory.
- Cập nhật Database.
- Phân tích nội dung.

---

## Generate Flow

```text
Receive Prompt
      │
      ▼
Call Language Model
      │
      ▼
Receive Response
      │
      ▼
Validate Response
      │
      ▼
Generated Chapter
```

---

## Error Handling

```text
Call Model
     │
     ▼
Success ?
     │
 ┌───┴────┐
 │        │
No       Yes
 │        │
 ▼        ▼
Retry   Return Chapter
```

Nếu vượt quá số lần Retry thì trả lỗi về Engine.

---

## Design Principles

- Chỉ giao tiếp với LLM.
- Không chứa Business Logic.
- Không cập nhật Database.
- Không chỉnh sửa nội dung do LLM sinh ra.


# 7. Story Analyzer

## Purpose

Story Analyzer chịu trách nhiệm phân tích Chapter vừa được sinh và chuyển nội dung tự nhiên thành dữ liệu có cấu trúc.

Story Analyzer không cập nhật Database.

Nó chỉ tạo ra **Story Update** để Memory Manager xử lý.

---

## Overall Workflow

```text
Generated Chapter
        │
        ▼
Story Parser
        │
        ▼
Structured Facts
        │
        ▼
Story Analyzer
        │
        ▼
Story Update
        │
        ▼
Memory Manager
```

---

## Story Parser

Story Parser chỉ đọc Chapter **một lần**.

Nó trích xuất toàn bộ thông tin quan trọng thành dữ liệu có cấu trúc để các Analyzer sử dụng.

---

## Story Parser Output

Ví dụ:

```json
{
    "characters": [
        "Arthur",
        "Luna"
    ],
    "locations": [
        "Academy"
    ],
    "events": [
        "Meet Luna",
        "Receive Mission"
    ],
    "items": [
        "Ancient Sword"
    ],
    "relationships": [
        {
            "source": "Arthur",
            "target": "Luna",
            "change": "Trust +10"
        }
    ],
    "timeline": {
        "day": 15
    }
}
```

Các Analyzer sẽ sử dụng Structured Facts thay vì đọc lại Chapter.

---

## Internal Architecture

```text
                  Structured Facts
                         │
      ┌──────────────────┼──────────────────┐
      │                  │                  │
      ▼                  ▼                  ▼
 Character         Event Analyzer     World Analyzer
  Analyzer
      │                  │
      ▼                  ▼
 Milestone        Relationship Analyzer
  Analyzer
      │                  │
      └──────────┬───────┘
                 ▼
         Timeline Analyzer
                 │
                 ▼
          Merge Results
                 │
                 ▼
           Story Update
```

---

## Analyzer Responsibilities

| Analyzer | Responsibility |
|----------|----------------|
| Character Analyzer | Cập nhật Character |
| Event Analyzer | Cập nhật Event |
| Milestone Analyzer | Cập nhật Milestone |
| Relationship Analyzer | Cập nhật Relationship |
| World Analyzer | Cập nhật World |
| Timeline Analyzer | Cập nhật Timeline |

---

## Story Update

Story Update là kết quả cuối cùng của Story Analyzer.

```text
Story Update
│
├── Character Updates
├── Event Updates
├── Milestone Updates
├── Relationship Updates
├── World Updates
├── Timeline Updates
└── Story Flags
```

Story Update sẽ được Memory Manager sử dụng để cập nhật hệ thống.

---

## Design Principles

- Story Parser chỉ đọc Chapter một lần.
- Các Analyzer chỉ làm việc với Structured Facts.
- Mỗi Analyzer chỉ xử lý một loại dữ liệu.
- Story Analyzer không cập nhật Database.
- Story Update là đầu ra duy nhất của Story Analyzer.
# 8. Memory Manager

## Purpose

Memory Manager chịu trách nhiệm áp dụng toàn bộ thay đổi của Story Update vào hệ thống lưu trữ.

Đây là module duy nhất được phép cập nhật Database.

Memory Manager không phân tích nội dung và không sinh dữ liệu mới.

---

## Overall Workflow

```text
Story Update
      │
      ▼
Validate Update
      │
      ▼
Apply Changes
      │
      ▼
Update Story State
      │
      ▼
Sync Storage
      │
      ▼
Complete
```

---

## Input

Memory Manager sử dụng:

- Story Update
- Current Story State

---

## Output

Memory Manager cập nhật:

- Story State
- PostgreSQL
- Vector Database
- Redis Cache

---

## Internal Workflow

```text
Story Update
      │
      ▼
Validate Update
      │
      ▼
Update Story State
      │
      ▼
Update PostgreSQL
      │
      ▼
Update Vector Database
      │
      ▼
Refresh Redis Cache
      │
      ▼
Done
```

---

## Validate Update

Kiểm tra dữ liệu trước khi cập nhật.

Ví dụ:

- Character tồn tại.
- Event tồn tại.
- Milestone hợp lệ.
- Không có dữ liệu xung đột.

Nếu dữ liệu không hợp lệ:

```text
Reject Update
```

---

## Update Story State

Story State luôn được cập nhật trước.

Ví dụ:

- Character State
- Event Progress
- Timeline
- Story Flags

---

## Update PostgreSQL

Đồng bộ Story State xuống Database.

Ví dụ:

- Character
- Event
- Milestone
- Relationship
- Timeline

---

## Update Vector Database

Chỉ cập nhật những Embedding bị ảnh hưởng.

Ví dụ:

- Character Embeddings
- Event Embeddings
- Chapter Embeddings
- Lore Embeddings

Không cần Re-Embedding toàn bộ Story.

---

## Refresh Redis Cache

Làm mới các dữ liệu tạm.

Ví dụ:

- Working Context
- Retrieval Cache
- Prompt Cache

---

## Responsibilities

Memory Manager chịu trách nhiệm:

- Kiểm tra Story Update.
- Cập nhật Story State.
- Đồng bộ PostgreSQL.
- Đồng bộ Vector Database.
- Làm mới Redis Cache.

Memory Manager không:

- Sinh nội dung.
- Phân tích Chapter.
- Lập kế hoạch.
- Truy xuất Context.

---

## Design Principles

- Story State luôn được cập nhật trước.
- PostgreSQL là Source of Truth.
- Chỉ Re-Embedding dữ liệu thay đổi.
- Redis chỉ lưu dữ liệu tạm.
- Mỗi Story Update chỉ được xử lý một lần.

# 9. Story State

## Purpose

Story State đại diện cho trạng thái hiện tại của toàn bộ câu chuyện.

Đây là nguồn dữ liệu trung tâm (Single Source of Current State) được sử dụng xuyên suốt trong AI Story Engine.

Mọi module đều đọc Story State để đưa ra quyết định.

Chỉ Memory Manager được phép cập nhật Story State.

---

## Overall Architecture

```text
                         Story State
                              │
      ┌───────────────┬────────┼────────┬───────────────┐
      │               │        │        │               │
      ▼               ▼        ▼        ▼               ▼
 Story Info     Character    Event    World      Timeline
                   State      State     State       State
      │
      ▼
Relationship State
      │
      ▼
Story Flags
```

---

## Module Interaction

```text
                 Story State
                      ▲
                      │
     ┌────────────────┼────────────────┐
     │                │                │
     ▼                ▼                ▼
 Planning       Retrieval      Prompt Builder
     │                                 │
     └────────────────┬────────────────┘
                      ▼
                 LLM Writer
                      │
                      ▼
               Story Analyzer
                      │
                      ▼
               Memory Manager
                      │
                      ▼
               Update Story State
```

---

## Internal Structure

```text
Story State
│
├── Story
├── Characters
├── Events
├── World
├── Timeline
├── Relationships
└── Flags
```

---

## Story Information

Thông tin chung của câu chuyện.

Ví dụ:

- Story ID
- Current Chapter
- Current Arc (Future)
- Current Event
- Story Progress

---

## Character States

Lưu trạng thái hiện tại của các Character.

Ví dụ:

- Current Location
- Current Status
- Current Power
- Current Goal
- Current Inventory

---

## Event States

Lưu trạng thái của các Event.

Ví dụ:

- Current Event
- Planned Events
- Completed Events
- Event Progress

---

## World State

Lưu trạng thái của thế giới.

Ví dụ:

- Nations
- Organizations
- Cities
- Dungeons
- Global Events

---

## Timeline State

Lưu thời gian hiện tại.

Ví dụ:

- Day
- Month
- Year
- Season
- Current Time

---

## Relationship State

Lưu quan hệ giữa các Character.

Ví dụ:

- Friendship
- Romance
- Hostility
- Family
- Master - Disciple

---

## Story Flags

Lưu các trạng thái đặc biệt ảnh hưởng đến cốt truyện.

Ví dụ:

- Main Quest Started
- Secret Revealed
- Kingdom At War
- Boss Defeated

---

## Lifecycle

```text
Planning System
        │
        ▼
Read Story State
        │
        ▼
Generate Chapter
        │
        ▼
Story Analyzer
        │
        ▼
Story Update
        │
        ▼
Memory Manager
        │
        ▼
Update Story State
```

Story State luôn phản ánh trạng thái mới nhất sau mỗi Chapter.

---

## Design Principles

- Story State chỉ lưu trạng thái hiện tại.
- Không lưu lịch sử Chapter.
- Không lưu Prompt.
- Không lưu Embedding.
- Không lưu Cache.
- Là nguồn dữ liệu trung tâm của toàn bộ AI Story Engine.
- Chỉ Memory Manager được phép cập nhật Story State.

# 10. Milestone System

## Purpose

Milestone là đơn vị nhỏ nhất của một Event.

Mỗi Milestone đại diện cho một mục tiêu cụ thể mà câu chuyện cần hoàn thành.

Planner sẽ chọn Milestone hiện tại để lập kế hoạch cho Chapter tiếp theo.

Story Analyzer sẽ xác nhận Milestone đã hoàn thành hay chưa.

---

## Lifecycle

```text
PLANNED
    │
    ▼
AVAILABLE
    │
    ▼
ONGOING
    │
    ▼
DONE
```

### State Description

| State | Description |
|--------|-------------|
| PLANNED | Đã được tạo nhưng chưa đủ điều kiện bắt đầu |
| AVAILABLE | Có thể bắt đầu |
| ONGOING | Đang được thực hiện |
| DONE | Đã hoàn thành |

---

## Milestone Definition

Đây là phần dữ liệu cố định của Milestone.

```text
+-----------------------------------------------------------------------+
|                     Milestone Definition                              |
+-----------------------------------------------------------------------+
| milestone_id        (Unique ID)                                       |
| title               (Tên Milestone)                                   |
| description         (Mô tả mục tiêu)                                  |
| objective           (Mục tiêu cần đạt)                                |
| order               (Thứ tự trong Event)                              |
| completion_rule     (Điều kiện để hoàn thành)                         |
| next_milestone      (Milestone tiếp theo - Optional)                  |
+-----------------------------------------------------------------------+
```

---

## Milestone State

Đây là trạng thái hiện tại của Milestone.

```text
+--------------------------------------------------------------+
|                     Milestone State                          |
+--------------------------------------------------------------+
| milestone_id      (Milestone tương ứng)                      |
| status            (PLANNED / AVAILABLE / ONGOING / DONE)     |
| outcome           (Kết quả sau khi hoàn thành)               |
| updated_at        (Lần cập nhật gần nhất)                    |
+--------------------------------------------------------------+
```

---

## Completion Rule

Completion Rule là điều kiện để Story Analyzer xác nhận Milestone đã hoàn thành.

Ví dụ:

- Arthur gặp Luna.
- Arthur nhận nhiệm vụ.
- Boss bị đánh bại.
- Đến Academy.
- Tìm thấy Ancient Sword.

Nếu điều kiện xảy ra trong Chapter thì Milestone sẽ chuyển sang DONE.

---

## Milestone Flow

```text
Planner
    │
    ▼
Select Milestone
    │
    ▼
Generate Chapter
    │
    ▼
Story Analyzer
    │
    ▼
Completion Rule Satisfied?
    │
 ┌──┴─────┐
 │        │
No       Yes
 │        │
 ▼        ▼
Keep     DONE
State
    │
    ▼
Memory Manager
    │
    ▼
Update Milestone State
```

---

## Milestone Outcome

Sau khi Milestone hoàn thành, Story Analyzer tạo Outcome.

Ví dụ:

- Quest Accepted
- Boss Defeated
- Boss Escaped
- Arthur Injured
- Secret Revealed

Outcome sẽ được Event Planner sử dụng để quyết định Milestone hoặc Event tiếp theo.

---

## Design Principles

- Milestone là đơn vị nhỏ nhất của Event.
- Một Event bao gồm một hoặc nhiều Milestone.
- Milestone không có Priority.
- Milestone không có Progress.
- Story Analyzer xác nhận Milestone hoàn thành.
- Memory Manager cập nhật Milestone State.

# 11. Trigger System

## Purpose

Trigger xác định điều kiện để một Event hoặc Milestone được phép bắt đầu.

Trigger không quyết định Event nào sẽ được chọn, mà chỉ xác định Event đó có đủ điều kiện để tham gia quá trình lập kế hoạch hay không.

Trigger được Event Planner đánh giá mỗi khi Planning System chạy.

---

## Trigger Evaluation Flow

```text
Story State
      │
      ▼
Load Trigger
      │
      ▼
Evaluate Conditions
      │
      ▼
TRUE / FALSE
      │
 ┌────┴────┐
 │         │
TRUE      FALSE
 │         │
 ▼         ▼
Available Ignore
```

Nếu Trigger trả về **TRUE**, Event hoặc Milestone sẽ trở thành ứng viên để Planner lựa chọn.

Nếu Trigger trả về **FALSE**, Event sẽ bị bỏ qua.

---

## Trigger Definition

Trigger mô tả tập hợp các điều kiện cần kiểm tra.

```text
+-----------------------------------------------------------------------+
|                         Trigger Definition                            |
+-----------------------------------------------------------------------+
| trigger_id          (Unique ID)                                       |
| name                (Tên Trigger)                                     |
| description         (Mô tả điều kiện)                                 |
| conditions          (Danh sách điều kiện cần kiểm tra)                |
| operator            (AND / OR)                                        |
+-----------------------------------------------------------------------+
```

---

## Trigger Conditions

Một Trigger có thể bao gồm một hoặc nhiều điều kiện.

Ví dụ:

```text
Arthur Joined Academy

AND

Current Chapter >= 10

AND

Current Event = "Academy Arc"
```

Hoặc

```text
Boss Defeated

OR

Quest Failed
```

---

## Condition Types

Trigger có thể kiểm tra nhiều loại dữ liệu khác nhau trong Story State.

### Story Conditions

- Current Chapter
- Story Progress
- Current Arc

### Character Conditions

- Character Exists
- Character Status
- Character Location
- Character Power
- Character Relationship

### Event Conditions

- Event Status
- Event Completed
- Event Progress

### Milestone Conditions

- Milestone Completed
- Milestone Available

### Timeline Conditions

- Day
- Month
- Season
- Time

### World Conditions

- Nation Status
- Organization Status
- Global Event

### Story Flags

- Quest Activated
- Secret Revealed
- Boss Defeated

---

## Trigger Evaluation

Planner sẽ đọc Story State và lần lượt kiểm tra từng Condition.

```text
Story State
      │
      ▼
Condition 1
      │
Condition 2
      │
Condition 3
      │
      ▼
TRUE / FALSE
```

Nếu Trigger sử dụng:

```text
AND
```

Tất cả Condition phải đúng.

Nếu Trigger sử dụng:

```text
OR
```

Chỉ cần một Condition đúng.

---

## Trigger Responsibilities

Trigger chịu trách nhiệm:

- Kiểm tra điều kiện bắt đầu.
- Xác định Event có hợp lệ hay không.
- Trả về TRUE hoặc FALSE.

Trigger không:

- Chọn Event.
- Tính Priority.
- Cập nhật Story State.
- Thay đổi dữ liệu.

---

## Design Principles

- Trigger chỉ là điều kiện kiểm tra.
- Trigger không lưu trạng thái.
- Trigger luôn được đánh giá từ Story State mới nhất.
- Trigger có thể được tái sử dụng giữa nhiều Event hoặc Milestone.

# 12. Event System

## Purpose

Event là đơn vị điều khiển chính của cốt truyện.

Mỗi Event đại diện cho một mục tiêu hoặc một giai đoạn mà câu chuyện cần hoàn thành.

Một Event được tạo thành từ một hoặc nhiều Milestone.

Planner sẽ lựa chọn Event để thực hiện.

Story Analyzer sẽ cập nhật trạng thái của Event sau mỗi Chapter.

---

## Overall Architecture

```text
                    Event
                      │
      ┌───────────────┼───────────────┐
      │               │               │
      ▼               ▼               ▼
  Trigger        Milestones      Objective
                      │
                      ▼
                 Event State
```

---

## Event Lifecycle

```text
PLANNED
    │
    │ Trigger = TRUE
    ▼
ONGOING
    │
    │ Objective Completed
    ▼
COMPLETED
    │
    ▼
ARCHIVED
```

### State Description

| State | Description |
|--------|-------------|
| PLANNED | Event đã được tạo nhưng chưa đủ điều kiện bắt đầu |
| ONGOING | Event đang được thực hiện |
| COMPLETED | Event đã hoàn thành |
| ARCHIVED | Event không còn ảnh hưởng tới Story |

---

## Event Definition

Event Definition mô tả phần dữ liệu cố định của Event.

```text
+-----------------------------------------------------------------------+
|                        Event Definition                               |
+-----------------------------------------------------------------------+
| event_id            (Unique ID)                                       |
| name                (Tên Event)                                       |
| event_type          (Combat, Romance, Mystery...)                     |
| description         (Mô tả Event)                                     |
| objective           (Mục tiêu cuối cùng của Event)                    |
| trigger_id          (Trigger điều khiển Event)                        |
| milestones          (Danh sách Milestone)                             |
| base_priority       (Độ ưu tiên mặc định)                             |
| dependencies        (Các Event phải hoàn thành trước)                 |
| main_characters     (Nhân vật chính tham gia)                         |
| side_characters     (Nhân vật phụ tham gia)                           |
| locations           (Địa điểm chính)                                  |
+-----------------------------------------------------------------------+
```

---

## Event State

Event State mô tả trạng thái hiện tại của Event.

```text
+--------------------------------------------------------------+
|                      Event State                             |
+--------------------------------------------------------------+
| event_id              (Event tương ứng)                      |
| status                (PLANNED / ONGOING / COMPLETED)         |
| current_milestone      (Milestone đang thực hiện)             |
| completed_milestones   (Danh sách Milestone đã hoàn thành)    |
| progress               (0 → 100%)                             |
| outcome                (Kết quả hiện tại của Event)           |
| updated_at             (Lần cập nhật gần nhất)                |
+--------------------------------------------------------------+
```

---

## Event Progress

Progress được tính hoàn toàn từ Milestone.

```text
Progress =
Completed Milestones
────────────────────── × 100%
Total Milestones
```

Ví dụ:

```text
Total Milestones = 5

Completed = 2

Progress = 40%
```

---

## Event Flow

```text
Planner
    │
    ▼
Select Event
    │
    ▼
Select Current Milestone
    │
    ▼
Generate Chapter
    │
    ▼
Story Analyzer
    │
    ▼
Milestone Completed ?
    │
 ┌──┴─────┐
 │        │
No       Yes
 │        │
 ▼        ▼
Keep     Update Event State
 │
 ▼
Memory Manager
```

---

## Event Completion

Một Event được coi là hoàn thành khi:

```text
Objective Completed

OR

All Milestones Completed
```

Sau khi Event hoàn thành:

```text
Event
    │
    ▼
COMPLETED
    │
    ▼
Planner chọn Event tiếp theo
```

---

## Responsibilities

Event chịu trách nhiệm:

- Gom nhiều Milestone thành một mục tiêu lớn.
- Quản lý vòng đời của Event.
- Theo dõi Progress.
- Cung cấp Objective cho Planner.

Event không:

- Sinh Chapter.
- Kiểm tra Trigger.
- Cập nhật Database.
- Phân tích nội dung.

---

## Design Principles

- Một Event gồm một hoặc nhiều Milestone.
- Trigger quyết định Event có được bắt đầu hay không.
- Progress được tính từ Milestone.
- Planner chỉ chọn một Event tại một thời điểm.
- Chỉ Memory Manager được phép cập nhật Event State.

# 13. Character System

## Purpose

Character đại diện cho một thực thể có khả năng tham gia vào câu chuyện.

Một Character có thể là:

- Main Character
- Supporting Character
- Villain
- NPC
- Creature

Character chỉ lưu trạng thái hiện tại.

Toàn bộ lịch sử thay đổi sẽ được lưu trong Chapter Memory và Vector Database.

---

## Overall Architecture

```text
                    Character
                         │
      ┌──────────────────┼──────────────────┐
      │                  │                  │
      ▼                  ▼                  ▼
 Basic Info         Dynamic State      Relationships
      │                  │
      ▼                  ▼
 Metadata          Runtime Data
```

---

## Responsibilities

Character chịu trách nhiệm lưu:

- Thông tin cơ bản.
- Trạng thái hiện tại.
- Quan hệ với Character khác.
- Mục tiêu hiện tại.
- Inventory.
- Ability.
- Metadata.

Character không lưu:

- Chapter.
- Prompt.
- Event History.
- Embedding.

---

## Character Definition

```text
+-----------------------------------------------------------------------+
|                        Character Definition                           |
+-----------------------------------------------------------------------+
| character_id        (Unique ID)                                       |
| name                (Tên nhân vật)                                    |
| alias               (Tên khác - Optional)                             |
| role                (Main / Supporting / Villain / NPC ...)           |
| description         (Giới thiệu ngắn)                                 |
| personality         (Tính cách)                                       |
| background          (Bối cảnh)                                        |
+-----------------------------------------------------------------------+
```

---

## Character State

```text
+-----------------------------------------------------------------------+
|                          Character State                              |
+-----------------------------------------------------------------------+
| character_id        (Character tương ứng)                             |
| current_location    (Địa điểm hiện tại)                               |
| current_goal        (Mục tiêu hiện tại)                               |
| current_status      (Alive / Dead / Injured / Missing ...)             |
| inventory           (Danh sách Item đang sở hữu)                       |
| abilities           (Danh sách Ability hiện có)                        |
| attributes          (Thuộc tính động)                                 |
| updated_at          (Lần cập nhật gần nhất)                            |
+-----------------------------------------------------------------------+
```

---

## Dynamic Attributes

Character không hard-code thuộc tính.

Thay vào đó sử dụng danh sách Attribute.

Ví dụ:

```text
Strength = 15

Mana = 200

Cultivation = Trúc Cơ

Magic Rank = Advanced Mage

Affinity = Fire

Authority = Duke
```

Các Attribute sẽ phụ thuộc vào World Configuration.

---

## Character Lifecycle

```text
Created
    │
    ▼
Active
    │
    ▼
Inactive
    │
    ▼
Removed
```

---

## Used By

Các module sử dụng Character:

- Planning System
- Retrieval System
- Prompt Builder
- Story Analyzer
- Memory Manager

---

## Design Principles

- Character không phụ thuộc World Setting.
- Không hard-code hệ thống sức mạnh.
- Toàn bộ thuộc tính mở rộng thông qua Attribute.
- Character chỉ lưu trạng thái hiện tại.
- Chỉ Memory Manager được phép cập nhật Character State.

## Future Work

- World Configuration
- Timeline System
- Relationship System
- Story Flags