# InterviewAI system diagrams

## Application architecture

```mermaid
flowchart TD
  Browser["Browser · HTML, CSS and JavaScript"]
  Flask["Flask routes · CSRF and Flask-Login"]
  Store["SQLite · accounts and practice data"]
  PDF["PyMuPDF · parse resume and export report"]
  AI["AI service · schemas and demo mode"]
  OpenAI["OpenAI Responses API"]
  Speech["Browser speech services"]
  Browser --> Flask
  Browser --> Speech
  Flask --> Store
  Flask --> PDF
  Flask --> AI
  AI -->|Consent and configured key| OpenAI
```

## Entity relationship diagram

```mermaid
erDiagram
  USERS ||--o| RESUMES : saves
  USERS ||--o{ INTERVIEWS : starts
  RESUMES o|--o{ INTERVIEWS : personalizes
  INTERVIEWS ||--o{ QUESTIONS : contains
  QUESTIONS ||--o| ANSWERS : receives
  ANSWERS ||--|| FEEDBACK : has
  INTERVIEWS ||--o| PERFORMANCE_REPORTS : produces

  USERS {
    int id PK
    text email UK
    text password_hash
  }
  RESUMES {
    int id PK
    int user_id FK,UK
    text analysis
    text source
  }
  INTERVIEWS {
    int id PK
    int user_id FK
    int resume_id FK
    int total
    int consent
    int completed_at
  }
  QUESTIONS {
    int id PK
    int interview_id FK
    int position
    text content
  }
  ANSWERS {
    int id PK
    int question_id FK,UK
    text body
    text language
    int skipped
  }
  FEEDBACK {
    int answer_id PK,FK
    real score
    text detail
  }
  PERFORMANCE_REPORTS {
    int interview_id PK,FK
    real score
    text summary
  }
```

## Data flow

```mermaid
flowchart TD
  Student["Student"]
  Resume["Validate PDF and extract text"]
  Setup["Validate interview settings"]
  Question["Generate next question"]
  Answer["Validate answer or skip"]
  Score["Evaluate answer"]
  Complete{"Final question?"}
  Storage[("SQLite practice records")]
  Report["Generate roadmap and result"]
  Student -->|PDF and consent choice| Resume
  Resume -->|Save analysis| Storage
  Student -->|Role, type and consent choice| Setup
  Setup --> Question
  Storage -->|Opted-in saved skills| Question
  Question -->|One question| Student
  Student --> Answer
  Answer --> Score
  Score -->|Answer and feedback| Storage
  Score --> Complete
  Complete -->|No| Question
  Complete -->|Yes| Report
  Report -->|Store summary and score| Storage
  Report -->|Result and PDF| Student
```
