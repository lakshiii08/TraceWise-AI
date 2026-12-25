# TraceWise AI — Technical Design Document

**Project:** TraceWise AI  
**Tagline:** Investigate Smarter. Detect Earlier. Stay Protected.  
**Version:** 1.0  
**Architecture:** Modular Multi-Agent AI System  
**Backend:** FastAPI + Python 3.12+  
**Frontend:** Next.js + TypeScript  
**Agent Orchestration:** LangGraph  
**Primary Database:** PostgreSQL

---

# 1. System Overview

TraceWise AI is an autonomous multi-agent digital fraud investigation platform.

The platform receives suspicious digital content and coordinates multiple specialized AI agents to investigate, retrieve intelligence, correlate evidence, assess risks, and generate actionable reports.

The system follows a modular architecture consisting of:

1. Presentation Layer.
2. API and Authentication Layer.
3. Investigation Orchestration Layer.
4. Specialized AI Agent Layer.
5. External Intelligence and Tool Layer.
6. Evidence and Risk Assessment Layer.
7. Data Persistence Layer.

The application must be designed so that each agent can be developed, tested, replaced, and scaled independently.

# 2. High-Level System Architecture

```mermaid
flowchart TB
    U[User] --> FE[Next.js Frontend]
    FE --> API[FastAPI Backend]

    API --> AUTH[Authentication]
    API --> INV[Investigation Service]

    INV --> ORCH[LangGraph Orchestrator]

    ORCH --> DET[Detection Agent]
    ORCH --> INT[Intelligence Agent]
    ORCH --> REA[Reasoning Agent]
    ORCH --> EVD[Evidence Agent]
    ORCH --> PRO[Protection Agent]

    DET --> TOOLS[External Intelligence Tools]
    INT --> TOOLS

    TOOLS --> EXT[Threat Intelligence APIs]

    DET --> STATE[Shared Investigation State]
    INT --> STATE
    REA --> STATE
    EVD --> STATE
    PRO --> STATE

    STATE --> RISK[Risk Assessment Engine]
    RISK --> REPORT[Report Generator]

    REPORT --> DB[(PostgreSQL)]
    EVD --> NEO[(Neo4j)]
    REA --> VDB[(ChromaDB)]

    REPORT --> FE
```

# 3. Technology Stack

## 3.1 Frontend

| Technology | Purpose |
|---|---|
| Next.js | Application framework |
| React | Component-based UI |
| TypeScript | Type safety |
| Tailwind CSS | Styling |
| Recharts | Analytics visualizations |
| React Flow | Agent workflow visualization |
| Zustand | Client-side state management |
| TanStack Query | API state and caching |

## 3.2 Backend

| Technology | Purpose |
|---|---|
| Python 3.12+ | Core backend language |
| FastAPI | REST API |
| Pydantic | Data validation |
| SQLAlchemy | ORM |
| Alembic | Database migrations |
| PostgreSQL | Primary database |
| Redis | Cache and optional task coordination |

## 3.3 AI and Agent Layer

| Technology | Purpose |
|---|---|
| LangGraph | Agent orchestration |
| LangChain | Tool and model integrations |
| Gemini API | LLM provider |
| ChromaDB | Vector storage |
| Neo4j | Evidence relationship graph |
| PaddleOCR | Screenshot text extraction |

LLM providers must be configurable so the system is not tightly coupled to one provider.

# 4. Backend Architecture

The backend must follow a modular layered architecture.

### Layer 1: API Layer

Responsibilities:

- Handle HTTP requests.
- Validate input.
- Authenticate users.
- Return structured responses.
- Manage API errors.

### Layer 2: Service Layer

Responsibilities:

- Create investigations.
- Manage investigation lifecycle.
- Coordinate persistence.
- Initiate orchestration.
- Generate reports.

### Layer 3: Orchestration Layer

Responsibilities:

- Plan investigation tasks.
- Coordinate specialized agents.
- Maintain shared state.
- Handle conditional execution.
- Aggregate findings.
- Manage failures.

### Layer 4: Agent Layer

Responsibilities:

- Execute specialized investigation tasks.
- Invoke authorized tools.
- Produce structured findings.
- Communicate through shared state.

### Layer 5: Data Layer

Responsibilities:

- Persist users.
- Store investigations.
- Store evidence.
- Store agent execution logs.
- Store reports.
- Retrieve investigation history.

# 5. Multi-Agent Architecture

## 5.1 Central Orchestrator

The orchestrator is the central controller of the system.

It must use LangGraph to define the investigation workflow.

Responsibilities:

1. Receive investigation input.
2. Classify the input.
3. Create an investigation plan.
4. Select required agents.
5. Dispatch agent tasks.
6. Collect structured findings.
7. Evaluate missing evidence.
8. Request further investigation when necessary.
9. Execute final verification.
10. Generate the final report.

The orchestrator must use conditional routing rather than blindly executing every agent in every case.

For example, screenshot investigations may require OCR before URL intelligence analysis.

## 5.2 Shared Investigation State

All agents must operate on a shared, typed investigation state.

Suggested structure:

```python
class InvestigationState(TypedDict):
    investigation_id: str
    user_id: str
    input_type: str
    submitted_content: str

    extracted_indicators: list
    investigation_plan: list

    detection_findings: dict
    intelligence_findings: dict
    reasoning_findings: dict
    evidence_findings: dict
    protection_findings: dict

    tool_results: list
    evidence_records: list

    risk_score: float
    risk_category: str

    missing_information: list
    errors: list

    current_stage: str
    status: str
    final_report: dict
```

Implementation notes:

- Use typed schemas for production.
- Avoid unrestricted shared-state mutation.
- Use explicit reducers for parallel agent outputs.
- Persist important state transitions.
- Keep secrets and sensitive credentials outside shared state.

## 5.3 Detection Agent

**Purpose:** Identify suspicious indicators in submitted content.

Input:

- Submitted URL.
- Text message.
- Email content.
- OCR-extracted text.

Processing:

1. Analyze text structure.
2. Extract URLs.
3. Extract domains.
4. Identify suspicious patterns.
5. Identify social engineering indicators.
6. Produce structured findings.

Output:

```json
{
  "agent": "detection",
  "indicators": [],
  "suspicious_patterns": [],
  "findings": [],
  "confidence": 0.0,
  "limitations": []
}
```

The agent must distinguish pattern detection from verified malicious activity.

## 5.4 Intelligence Agent

**Purpose:** Retrieve external threat intelligence.

Tools:

- Google Safe Browsing.
- VirusTotal.
- URLhaus.
- DNS lookup.
- RDAP lookup.

Processing:

1. Receive extracted indicators.
2. Select appropriate tools.
3. Execute authorized queries.
4. Normalize responses.
5. Record source and collection timestamp.
6. Return structured intelligence.

Output:

```json
{
  "agent": "intelligence",
  "sources": [],
  "domain_information": {},
  "reputation_results": [],
  "verified_indicators": [],
  "unavailable_sources": []
}
```

External intelligence must be labelled according to its actual verification status.

## 5.5 Reasoning Agent

**Purpose:** Correlate findings and identify inconsistencies.

Processing:

1. Receive findings from Detection and Intelligence Agents.
2. Compare independent evidence.
3. Identify corroborating indicators.
4. Detect conflicting findings.
5. Identify evidence gaps.
6. Recommend additional investigation.

Output:

```json
{
  "agent": "reasoning",
  "correlated_findings": [],
  "contradictions": [],
  "evidence_gaps": [],
  "reasoning_summary": "",
  "recommended_next_steps": []
}
```

The reasoning agent must never convert an unverified claim into a confirmed fact.

## 5.6 Evidence Agent

**Purpose:** Maintain structured and traceable investigation evidence.

Responsibilities:

- Collect agent findings.
- Normalize evidence.
- Store source attribution.
- Maintain timestamps.
- Track verification status.
- Create evidence relationships.
- Prepare the evidence summary.

Every evidence item must have a unique identifier.

## 5.7 Protection Agent

**Purpose:** Convert investigation results into practical protective actions.

Responsibilities:

- Explain the identified risks.
- Suggest protective steps.
- Generate complaint drafts.
- Recommend official reporting resources.
- Identify appropriate account protection measures.

The agent must not execute consequential actions without explicit user approval.

# 6. LangGraph Workflow

The investigation workflow must be dynamic and conditional.

```mermaid
flowchart TD
    A[Start Investigation] --> B[Input Classification]
    B --> C[Create Investigation Plan]
    C --> D[Detection Agent]
    D --> E{External Investigation Needed?}

    E -->|Yes| F[Intelligence Agent]
    E -->|No| G[Reasoning Agent]
    F --> G

    G --> H{Evidence Sufficient?}
    H -->|No| I[Additional Investigation]
    I --> G

    H -->|Yes| J[Evidence Agent]
    J --> K[Risk Assessment Engine]
    K --> L[Protection Agent]
    L --> M[Final Verification]
    M --> N[Generate Report]
    N --> O[Save and Complete]
```

Workflow rules:

- The orchestrator decides which agents are required.
- Independent tasks may run in parallel.
- Dependent tasks must execute sequentially.
- Additional investigation must have a bounded retry limit.
- Agent failures must be recorded.
- Missing external intelligence must not cause fabricated findings.
- Final reports must include unresolved uncertainties.

# 7. Agent Tool Architecture

Agents must access external services through a centralized tool registry.

Suggested structure:

```text
tools/
├── registry.py
├── url_tools.py
├── domain_tools.py
├── reputation_tools.py
├── dns_tools.py
├── rdap_tools.py
├── email_tools.py
├── ocr_tools.py
└── knowledge_tools.py
```

Every tool must define:

- Tool name.
- Description.
- Input schema.
- Output schema.
- Permission requirements.
- Timeout.
- Error handling.
- Execution logging.

Tools must return structured data rather than unprocessed strings wherever possible.

# 8. Risk Assessment Architecture

Risk assessment must use deterministic application logic.

The LLM may explain evidence but must not independently determine the final numeric risk score.

The risk engine must consider:

1. Verified threat intelligence.
2. Suspicious domain indicators.
3. Phishing patterns.
4. Suspicious redirection behavior.
5. Corroborating evidence.
6. Conflicting evidence.
7. Evidence quality.
8. Missing information.

Suggested risk categories:

| Score | Category |
|---|---|
| 0–24 | LOW |
| 25–49 | MEDIUM |
| 50–74 | HIGH |
| 75–100 | CRITICAL |

An INCONCLUSIVE assessment must also be supported when evidence is insufficient.

The final score must be explainable through a breakdown of contributing indicators. Do not treat the absence of threat intelligence as proof of safety.

# 9. Database Architecture

## 9.1 PostgreSQL

PostgreSQL is the primary source of truth.

Tables:

```text
users
investigations
agents
agent_executions
evidence
recommendations
investigation_memory
investigation_reports
tool_executions
audit_logs
```

### Relationships

```mermaid
erDiagram
    USERS ||--o{ INVESTIGATIONS : creates
    INVESTIGATIONS ||--o{ AGENT_EXECUTIONS : contains
    INVESTIGATIONS ||--o{ EVIDENCE : collects
    INVESTIGATIONS ||--o{ RECOMMENDATIONS : generates
    INVESTIGATIONS ||--o| INVESTIGATION_REPORTS : produces
    INVESTIGATIONS ||--o{ TOOL_EXECUTIONS : invokes
    AGENTS ||--o{ AGENT_EXECUTIONS : performs
    USERS ||--o{ INVESTIGATION_MEMORY : owns
```

Use UUID primary keys and UTC timestamps.

Important constraints:

- Every investigation belongs to a user.
- Every agent execution belongs to an investigation.
- Evidence must retain source provenance.
- Users can only access their own investigation data.
- Agent executions must retain their execution status.

## 9.2 Neo4j

Neo4j stores the investigation relationship graph.

Suggested nodes:

- Investigation.
- Domain.
- URL.
- EmailAddress.
- Organization.
- PhoneNumber.
- Evidence.

Suggested relationships:

- CONTAINS.
- REFERENCES.
- ASSOCIATED_WITH.
- OBSERVED_IN.
- SUPPORTED_BY.

Relationships must retain provenance and confidence labels.

Do not merge entities solely because their names look similar.

## 9.3 ChromaDB

ChromaDB stores embeddings for cybersecurity knowledge retrieval and permitted investigation memory.

Collections:

- cybersecurity_knowledge.
- investigation_context.

Every retrieved document must preserve its source metadata.

# 10. RAG Architecture

The RAG pipeline must follow:

```mermaid
flowchart LR
    A[Trusted Documents] --> B[Document Loader]
    B --> C[Text Chunking]
    C --> D[Embedding Model]
    D --> E[ChromaDB]

    F[Agent Query] --> G[Query Embedding]
    G --> E
    E --> H[Relevant Context]
    H --> I[LLM]
    I --> J[Grounded Response]
```

Requirements:

- Use trusted knowledge sources.
- Preserve source metadata.
- Use configurable chunk sizes and overlap.
- Apply semantic retrieval.
- Provide source references.
- Prevent retrieved content from overriding system instructions.
- Evaluate retrieval relevance.

# 11. API Architecture

Base URL:

`/api/v1`

## Authentication

```text
POST /auth/register
POST /auth/login
POST /auth/logout
GET  /auth/me
```

## Investigations

```text
POST /investigations
GET  /investigations
GET  /investigations/{id}
POST /investigations/{id}/analyze
GET  /investigations/{id}/status
GET  /investigations/{id}/report
```

## Agents

```text
GET /investigations/{id}/agents
GET /investigations/{id}/agents/{execution_id}
```

## Evidence

```text
GET /investigations/{id}/evidence
GET /investigations/{id}/evidence/{evidence_id}
```

## Analytics

```text
GET /dashboard/analytics
GET /admin/system-health
```

## Real-Time Updates

Use Server-Sent Events:

```text
GET /investigations/{id}/stream
```

Events must include:

- investigation.started
- investigation.progress
- agent.started
- agent.completed
- agent.failed
- tool.started
- tool.completed
- evidence.added
- investigation.completed
- investigation.failed

Every event must contain an investigation ID, event ID, timestamp, and relevant structured payload.

# 12. Frontend Architecture

The frontend must follow a component-driven architecture.

Suggested structure:

```text
frontend/src/
├── app/
│   ├── page.tsx
│   ├── login/
│   ├── register/
│   ├── dashboard/
│   ├── investigate/
│   ├── investigations/
│   └── admin/
│
├── components/
│   ├── layout/
│   ├── dashboard/
│   ├── investigation/
│   ├── agents/
│   ├── evidence/
│   ├── reports/
│   └── ui/
│
├── services/
│   ├── api.ts
│   ├── auth.ts
│   ├── investigations.ts
│   └── analytics.ts
│
├── hooks/
├── stores/
├── types/
└── lib/
```

## 12.1 Design Direction

The product should look like a professional cybersecurity intelligence platform.

Visual style:

- Dark navy and charcoal background.
- Electric blue and cyan accents.
- Restrained violet highlights.
- High-contrast typography.
- Clean data visualization.
- Subtle gradients.
- Minimal animation.
- Clear information hierarchy.

Avoid excessive neon effects and decorative animations.

## 12.2 Landing Page

Sections:

1. Navigation.
2. Hero section.
3. Problem statement.
4. How TraceWise works.
5. Multi-agent architecture.
6. Core features.
7. Security and privacy.
8. Call-to-action.
9. Footer.

## 12.3 Dashboard

Display:

- Total investigations.
- Active investigations.
- Risk distribution.
- Recent investigations.
- Investigation trends.
- Quick investigation action.

## 12.4 Investigation Interface

Provide tabs or sections for:

- Overview.
- Agent activity.
- Evidence.
- Intelligence.
- Relationships.
- Final report.

The interface must distinguish active, completed, failed, and pending agent tasks.

## 12.5 Live Agent Visualization

Use React Flow to visualize the workflow.

Show:

- Orchestrator.
- Active agents.
- Completed agents.
- Pending agents.
- Failed agents.
- Tool connections.
- Evidence transfer.

The UI must be driven by actual backend execution events. Never simulate agent activity with hardcoded progress.

## 12.6 Investigation Report

Display:

- Risk category.
- Numeric risk score.
- Confidence and limitations.
- Evidence summary.
- Agent findings.
- Threat intelligence results.
- Evidence relationship graph.
- Recommended actions.

# 13. Real-Time Execution Architecture

The backend must execute investigations asynchronously.

Recommended flow:

1. User submits investigation.
2. Backend creates a database record.
3. Backend schedules investigation execution.
4. LangGraph begins processing.
5. Each agent emits execution events.
6. Events are persisted or recoverable.
7. SSE streams events to the frontend.
8. Final report is stored.
9. Investigation status changes to completed.

For the initial version, FastAPI background tasks may be sufficient for a controlled MVP.

For production reliability, use a durable background worker and Redis-backed task queue or another persistent execution mechanism.

# 14. Security Architecture

Security is a core requirement.

## Authentication

- Hash passwords using Argon2id.
- Use short-lived JWT access tokens.
- Implement secure refresh/session handling if required.
- Enforce role-based permissions.

## API Security

- Validate request schemas.
- Implement rate limits.
- Restrict upload types and sizes.
- Use HTTPS.
- Protect API secrets.

## URL Investigation Security

- Block localhost and private IP ranges.
- Restrict outbound network access.
- Validate DNS resolution.
- Revalidate redirect destinations.
- Prevent DNS rebinding.
- Limit redirects and response sizes.
- Restrict content types.
- Never execute downloaded files.

External URL fetching must occur in an isolated, restricted service.

## AI Security

- Treat user input as untrusted.
- Treat retrieved documents as untrusted.
- Protect system instructions against prompt injection.
- Require tool-level authorization.
- Validate agent-generated structured outputs.
- Never allow LLMs to execute arbitrary code.
- Require approval before consequential actions.

# 15. Error Handling and Recovery

Each agent must support:

- Execution timeout.
- Retry policy.
- Structured error output.
- Failure status.
- Partial result preservation.

The orchestrator must distinguish:

- Agent failure.
- External API failure.
- Insufficient evidence.
- Invalid user input.
- Investigation timeout.

A failed external API must not automatically make the investigation fail if sufficient alternative evidence is available.

The system must preserve partial investigation results.

# 16. Deployment Architecture

```mermaid
flowchart TB
    USER[User Browser] --> V[Vercel - Next.js]
    V --> API[FastAPI Backend]

    API --> PG[(Managed PostgreSQL)]
    API --> REDIS[(Redis)]
    API --> WORKER[Background Worker]

    WORKER --> LG[LangGraph]
    LG --> LLM[LLM Provider]
    LG --> THREAT[Threat Intelligence APIs]
    LG --> NEO[(Neo4j Aura)]
    LG --> CHROMA[(ChromaDB)]

    WORKER --> PG
    API --> PG
```

Deployment targets:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render / Railway |
| PostgreSQL | Managed PostgreSQL |
| Redis | Managed Redis |
| Neo4j | Neo4j Aura |
| Vector DB | ChromaDB or hosted alternative |
| LLM | Gemini API |

All services must have independent environment configuration.

# 17. Testing Architecture

## Unit Tests

- Individual agent logic.
- Tool input validation.
- Risk calculation.
- Evidence normalization.
- Authentication.
- Database models.

## Integration Tests

- Orchestrator workflow.
- Agent communication.
- External API integrations.
- Database persistence.
- Report generation.
- SSE streaming.

## AI Evaluation

Evaluate:

- Detection precision.
- Detection recall.
- False positives.
- False negatives.
- Evidence attribution.
- Reasoning consistency.
- Agent task completion.
- RAG retrieval quality.

Use curated and reproducible test datasets.

# 18. Performance and Scalability

The system should:

- Execute independent agents concurrently where safe.
- Cache appropriate external intelligence results.
- Use database indexing.
- Paginate investigation history.
- Persist execution events.
- Limit concurrent LLM requests.
- Apply request timeouts.
- Support horizontal scaling of workers.

Do not use an unbounded number of agents or investigation loops.

# 19. Implementation Strategy

Implement the project in the following order:

**Stage 1 — Foundation**

- Repository setup.
- Backend.
- Frontend.
- PostgreSQL.
- Authentication.

**Stage 2 — Core Intelligence**

- Investigation engine.
- LangGraph orchestrator.
- Detection Agent.
- Intelligence Agent.
- Evidence Agent.

**Stage 3 — Investigation Results**

- Risk assessment.
- Evidence storage.
- Report generation.
- Investigation history.

**Stage 4 — User Experience**

- Dashboard.
- Live agent visualization.
- Real-time updates.
- Report interface.

**Stage 5 — Advanced Intelligence**

- Reasoning Agent.
- Protection Agent.
- RAG.
- Investigation memory.
- Neo4j.
- OCR and multimodal support.

**Stage 6 — Production**

- Security testing.
- AI evaluation.
- Deployment.
- Monitoring.
- Documentation.

# 20. Architectural Principles

1. Modular and loosely coupled architecture.
2. Actual tool-using AI agents.
3. Deterministic risk calculation.
4. Evidence-backed AI reasoning.
5. Explicit data provenance.
6. Human approval for consequential actions.
7. Secure-by-default external integrations.
8. Persistent investigation state.
9. Observable agent execution.
10. Scalable and testable implementation.

---

# Final Architecture Goal

TraceWise AI must function as a coordinated autonomous investigation system.

The orchestrator plans investigations, specialized agents execute independent responsibilities, external tools retrieve real intelligence, the evidence layer preserves provenance, and the risk engine produces explainable assessments.

The frontend must expose this entire process through a transparent, interactive investigation interface.

**The goal is not to make AI appear autonomous. The goal is to engineer a system that genuinely performs autonomous, evidence-driven investigation under controlled permissions.**