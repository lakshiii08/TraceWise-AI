# TraceWise AI — Product Requirements Document

**Project Name:** TraceWise AI  
**Tagline:** Investigate Smarter. Detect Earlier. Stay Protected.  
**Category:** Multi-Agent AI / Cybersecurity / Fraud Intelligence  
**Version:** 1.0  
**Development Approach:** AI-first, agent-driven architecture

---

# 1. Project Overview

TraceWise AI is an autonomous, multi-agent fraud investigation and cyber threat intelligence platform.

The system investigates potentially fraudulent digital content, including:

- Suspicious URLs and websites.
- Phishing emails.
- Fake internship and job offers.
- Fraudulent messages.
- Suspicious payment screenshots.
- Potential investment and shopping scams.

Unlike traditional fraud detection tools that return a simple risk score, TraceWise AI deploys specialized AI agents that independently investigate different aspects of a case, exchange findings, correlate evidence, and generate explainable investigation reports.

The platform must demonstrate genuine agentic capabilities through autonomous task planning, tool usage, inter-agent communication, evidence collection, verification, and controlled execution.

# 2. Problem Statement

Digital fraud is becoming increasingly sophisticated. Individuals frequently encounter suspicious messages, websites, employment opportunities, and payment requests.

Existing detection solutions often have limitations:

1. They provide basic scam classifications without detailed explanations.
2. They do not correlate evidence across multiple sources.
3. They lack transparent investigation workflows.
4. They rarely provide actionable next steps.
5. They do not maintain structured investigation histories.
6. They often rely on a single model response rather than collaborative investigation.

TraceWise AI addresses these gaps through an explainable, autonomous multi-agent investigation architecture.

# 3. Project Objectives

The system must:

1. Investigate suspicious digital content autonomously.
2. Coordinate multiple specialized AI agents.
3. Retrieve external intelligence through tools and APIs.
4. Extract and correlate relevant evidence.
5. Produce explainable risk assessments.
6. Maintain investigation history and case memory.
7. Generate actionable protection recommendations.
8. Provide transparent agent execution logs.
9. Support human approval before consequential actions.
10. Prevent unsupported claims and fabricated evidence.

# 4. User Roles

## 4.1 Individual User

- Submit suspicious content.
- Upload screenshots and email files.
- Investigate URLs.
- View risk assessments.
- Access investigation reports.
- Review recommended protective actions.
- View previous investigations.

## 4.2 Administrator

- Manage users.
- Monitor investigation activity.
- Manage agent configurations.
- Monitor API usage.
- Review system errors.
- Configure investigation policies.

# 5. Core Functional Requirements

## FR-01: User Authentication

The application must provide:

- User registration.
- Secure login and logout.
- JWT-based authentication.
- Password hashing.
- Protected application routes.
- Role-based access control.

## FR-02: Investigation Submission

Users must be able to submit:

- URLs.
- Text messages.
- Email content.
- Screenshots.
- Supported document attachments.

Each submission must generate a unique investigation ID.

## FR-03: Multi-Agent Orchestration

The platform must implement a central orchestrator using LangGraph.

The orchestrator must:

1. Receive an investigation request.
2. Identify the type of suspicious content.
3. Create an investigation plan.
4. Assign subtasks to specialized agents.
5. Collect agent outputs.
6. Resolve conflicting findings.
7. Request additional investigation when necessary.
8. Produce the final structured report.

The orchestrator must maintain shared investigation state.

## FR-04: Detection Agent

Responsibilities:

- Identify suspicious indicators.
- Analyze URLs and message content.
- Detect phishing language.
- Identify suspicious domains and redirects.
- Extract indicators of compromise.
- Classify the investigation category.

Output:
- Detection findings.
- Suspicious indicators.
- Evidence references.
- Confidence level.

## FR-05: Intelligence Agent

Responsibilities:

- Investigate domain information.
- Retrieve threat intelligence.
- Check domain reputation using supported APIs.
- Examine DNS and certificate information where available.
- Retrieve relevant security intelligence.
- Identify known malicious indicators.

Possible integrations:

- Google Safe Browsing.
- VirusTotal API.
- URLhaus.
- WHOIS/RDAP.
- DNS lookup services.

The agent must distinguish verified results from unavailable or inconclusive data.

## FR-06: Reasoning Agent

Responsibilities:

- Analyze outputs from other agents.
- Identify relationships between indicators.
- Compare independent findings.
- Identify inconsistencies.
- Assess the strength of evidence.
- Recommend additional investigation.

The agent must not invent evidence or treat model-generated assumptions as verified facts.

## FR-07: Evidence Agent

Responsibilities:

- Collect evidence from all agents.
- Normalize findings.
- Attach source references.
- Maintain evidence provenance.
- Organize evidence chronologically.
- Generate an investigation summary.

Each evidence record must contain:

- Evidence ID.
- Investigation ID.
- Evidence type.
- Description.
- Source.
- Collection timestamp.
- Verification status.
- Associated risk indicators.

## FR-08: Protection Agent

Responsibilities:

- Generate user-specific protective recommendations based on the investigation.
- Explain why the content may be dangerous.
- Recommend safe next steps.
- Generate complaint drafts.
- Recommend relevant official reporting channels.
- Suggest account protection measures.

The agent must never automatically send complaints, contact suspected entities, transfer money, or modify user accounts.

All consequential actions require explicit user approval.

## FR-09: Risk Assessment Engine

The platform must calculate a structured risk assessment using evidence-based indicators.

Risk categories:

- LOW
- MEDIUM
- HIGH
- CRITICAL
- INCONCLUSIVE

The system must distinguish:

- Evidence-based risk.
- Model confidence.
- Missing information.
- Unverified indicators.

Risk scoring must be implemented using deterministic application logic rather than relying exclusively on LLM-generated scores.

## FR-10: Investigation Report

Every completed investigation must generate a report containing:

1. Investigation overview.
2. Submitted content.
3. Risk classification.
4. Risk score.
5. Detected indicators.
6. Agent findings.
7. Verified evidence.
8. Evidence sources.
9. Contradictory or missing information.
10. Explanation of the assessment.
11. Recommended actions.

Reports must be viewable inside the application.

## FR-11: Investigation History

Users must be able to:

- View previous investigations.
- Search investigation records.
- Filter by risk category.
- Open previous reports.
- Review investigation timestamps.
- Compare findings across cases.

## FR-12: Case Memory

The system must maintain contextual information from previous investigations.

Capabilities:

- Retrieve relevant previous cases.
- Identify repeated suspicious indicators.
- Detect recurring domains or entities.
- Retrieve relevant historical evidence.
- Provide context to new investigations.

Case memory must respect user-level data isolation and privacy permissions.

## FR-13: Agent Execution Dashboard

The frontend must display:

- Current investigation status.
- Active agent.
- Agent execution steps.
- Tool calls.
- Evidence collected.
- Agent outputs.
- Verification status.
- Errors and retries.
- Final investigation result.

Users must be able to understand what the agents are doing instead of seeing only a loading animation.

# 6. Advanced AI Features

## 6.1 Multi-Agent Collaboration

Agents must communicate through a shared state managed by the orchestrator.

The system must support:

- Task delegation.
- Parallel execution where appropriate.
- Sequential execution where dependencies exist.
- Agent result aggregation.
- Retry mechanisms.
- Conflict detection.
- Final verification.

## 6.2 Retrieval-Augmented Generation

Implement RAG to retrieve relevant information from trusted cybersecurity knowledge sources.

Requirements:

- Document ingestion.
- Text chunking.
- Embedding generation.
- Vector storage.
- Semantic retrieval.
- Source attribution.
- Context-grounded responses.

Suggested technologies:
- LangChain.
- ChromaDB.
- Gemini embeddings or compatible embedding models.

## 6.3 Evidence Relationship Graph

Integrate Neo4j to represent relationships between:

- Domains.
- URLs.
- Organizations.
- Email addresses.
- Phone numbers.
- Suspicious entities.
- Investigations.
- Evidence records.

The graph must support relationship exploration and visualization.

Only verified or appropriately labelled inferred relationships may be presented as established facts.

## 6.4 Multimodal Investigation

The platform must support:

- Screenshot analysis.
- OCR-based text extraction.
- Email content analysis.
- URL extraction from screenshots.
- Image-based suspicious content identification.

Suggested technology:
- PaddleOCR.
- Gemini multimodal models.

## 6.5 Explainable AI

Every final risk assessment must explain:

- What was detected.
- Which evidence supports the conclusion.
- Which agents contributed.
- What information remains uncertain.
- Why a particular risk category was assigned.

# 7. Technical Architecture

## Frontend

- Next.js.
- React.
- TypeScript.
- Tailwind CSS.
- Recharts.
- React Flow.

## Backend

- Python 3.12+.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- JWT authentication.

## AI Layer

- LangGraph.
- LangChain.
- Gemini API or compatible LLM.
- ChromaDB.
- Embedding models.
- PaddleOCR.

## Databases

- PostgreSQL: Primary application database.
- Neo4j: Evidence relationship graph.
- ChromaDB: Vector storage.

## External Integrations

- Google Safe Browsing.
- VirusTotal.
- URLhaus.
- DNS/RDAP services.

All external integrations must support graceful failure when APIs are unavailable.

# 8. Database Requirements

The system must maintain the following entities:

### Users
- id
- name
- email
- password_hash
- role
- created_at

### Investigations
- id
- user_id
- input_type
- submitted_content
- status
- risk_category
- risk_score
- created_at
- completed_at

### Agents
- id
- name
- description
- configuration
- enabled

### AgentExecutions
- id
- investigation_id
- agent_id
- execution_status
- input_data
- output_data
- execution_time
- error_message

### Evidence
- id
- investigation_id
- evidence_type
- description
- source
- verification_status
- collected_at

### Recommendations
- id
- investigation_id
- recommendation
- priority
- status

### InvestigationMemory
- id
- user_id
- investigation_id
- memory_content
- embedding_reference
- created_at

# 9. API Requirements

The backend must expose REST APIs.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/auth/register | Register |
| POST | /api/auth/login | Login |
| POST | /api/investigations | Create investigation |
| GET | /api/investigations | List investigations |
| GET | /api/investigations/{id} | Get investigation |
| POST | /api/investigations/{id}/analyze | Start analysis |
| GET | /api/investigations/{id}/status | Check progress |
| GET | /api/investigations/{id}/agents | Agent execution logs |
| GET | /api/investigations/{id}/evidence | Retrieve evidence |
| GET | /api/investigations/{id}/report | Retrieve report |
| GET | /api/dashboard/analytics | Dashboard statistics |

The system should support real-time investigation updates using Server-Sent Events or WebSockets.

# 10. Frontend Requirements

The application must contain the following pages:

### 10.1 Landing Page
- Product introduction.
- Main features.
- How it works.
- Agent architecture overview.
- Security information.
- Call-to-action.

### 10.2 Authentication
- Sign up.
- Login.
- Forgot password.

### 10.3 Main Dashboard
- Total investigations.
- Risk distribution.
- Recent investigations.
- Investigation statistics.
- Quick investigation entry.

### 10.4 New Investigation
- URL input.
- Text input.
- Email input.
- Screenshot upload.
- Investigation submission.

### 10.5 Live Investigation
- Agent execution visualization.
- Active agent information.
- Tool execution logs.
- Evidence collection.
- Investigation progress.

### 10.6 Investigation Report
- Risk score.
- Risk category.
- Evidence timeline.
- Agent findings.
- Relationship graph.
- Recommendations.
- Exportable report.

### 10.7 Investigation History
- Search.
- Filters.
- Previous reports.
- Investigation status.

### 10.8 Admin Panel
- User management.
- Agent monitoring.
- System health.
- API usage.
- Error monitoring.

# 11. Security and Privacy Requirements

The platform must implement:

- HTTPS.
- Secure password hashing.
- JWT authentication.
- Role-based authorization.
- Input validation.
- File type and size validation.
- Rate limiting.
- API key protection.
- Secure environment variables.
- User data isolation.
- Audit logging.
- Retention and deletion policies.

Submitted URLs and files must be treated as untrusted input.

The system must prevent:

- Server-side request forgery.
- Unsafe URL fetching.
- Arbitrary file execution.
- Prompt injection through submitted content.
- Unauthorized tool execution.
- Cross-user data exposure.

External URL investigation must use restricted network access and safe fetching policies.

# 12. Non-Functional Requirements

### Performance
- Responsive interface.
- Asynchronous investigation execution.
- Appropriate API timeouts.
- Efficient database queries.

### Reliability
- Agent retry mechanisms.
- Graceful API failure handling.
- Investigation state persistence.
- Recovery from interrupted investigations.

### Scalability
- Modular agent architecture.
- Background task processing.
- Independent service components.
- Configurable LLM providers.

### Explainability
- Traceable agent execution.
- Evidence-backed conclusions.
- Source attribution.
- Transparent uncertainty.

# 13. Deployment Requirements

Frontend:
- Vercel.

Backend:
- Render or Railway.

Database:
- Managed PostgreSQL.

Graph:
- Neo4j Aura.

Vector Database:
- ChromaDB or a compatible hosted alternative.

The application must support:

- Separate development and production environments.
- Environment-based configurations.
- Database migrations.
- Health-check endpoints.
- Logging and monitoring.
- API documentation through Swagger.

# 14. Testing Requirements

The project must include:

### Unit Testing
- Individual agent functions.
- Risk scoring logic.
- Evidence normalization.
- Authentication.
- API validation.

### Integration Testing
- Agent orchestration.
- External API integrations.
- Database operations.
- RAG retrieval.
- Investigation report generation.

### Security Testing
- Authentication bypass attempts.
- Prompt injection tests.
- Malicious URL handling.
- File upload validation.
- Unauthorized access attempts.

### Evaluation Testing
Test against curated datasets containing:

- Benign URLs.
- Known malicious URLs.
- Phishing emails.
- Legitimate job offers.
- Fraudulent job offers.
- Suspicious and legitimate messages.

Measure:
- Precision.
- Recall.
- False positive rate.
- Investigation completion rate.
- Evidence attribution accuracy.
- Agent execution reliability.

# 15. MVP Acceptance Criteria

The MVP is considered complete when:

1. A user can register and log in.
2. A user can submit a suspicious URL or message.
3. The orchestrator creates an investigation plan.
4. At least three specialized agents execute meaningful tasks.
5. Agents can use external tools.
6. Findings are stored with evidence references.
7. A deterministic risk assessment is generated.
8. The user can observe agent execution.
9. A complete investigation report is generated.
10. Investigation history is saved.
11. The application is deployed and accessible.
12. Automated tests verify core functionality.

# 16. Future Enhancements

- Browser extension.
- WhatsApp message investigation through user-authorized sharing.
- Email integration.
- Multilingual scam detection.
- Community threat intelligence.
- Organization-level fraud monitoring.
- Advanced graph-based threat correlation.
- Continuous threat monitoring.
- Additional specialized investigation agents.

# 17. Development Principles

1. Build working functionality before adding advanced features.
2. Do not create fake AI agent simulations.
3. Every agent must have a clearly defined responsibility.
4. Agents must use actual tools where appropriate.
5. LLMs must not fabricate evidence.
6. Risk scoring must be deterministic and explainable.
7. Preserve investigation state between executions.
8. Implement secure defaults.
9. Keep the architecture modular.
10. Every major feature must have automated tests.

---

**Final Product Vision**

TraceWise AI is not simply a scam detection chatbot.

It is an autonomous digital investigation system where specialized AI agents collaborate to investigate suspicious content, retrieve intelligence, correlate evidence, verify findings, and produce transparent, actionable reports.