# LiabilityIQ: Functional Requirements & Delivery Plan

This document provides **detailed functional requirements**, a **high-level timeline**, **prerequisites**, and **approach** for building a LiabilityIQ-style system—both **standalone** and **integrated into Guidewire ClaimCenter**.

---

## 1. Detailed Functional Requirements

### 1.1 Document Ingestion & Retrieval

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-DOC-001 | System SHALL retrieve all documents associated with a claim from the configured source (file system, DMS, ClaimCenter Document Manager). | Must | Source configurable per environment. |
| FR-DOC-002 | System SHALL support at least: PDF, DOCX, TXT, JPG, PNG. | Must | Extensibility for other formats (e.g. TIFF, EML). |
| FR-DOC-003 | System SHALL enforce a configurable max file size (e.g. 50 MB) and timeout for text extraction. | Should | Config in YAML/env. |
| FR-DOC-004 | System SHALL record document metadata: claim_id, document_id, received_date, source, checksum. | Must | For audit and idempotency. |
| FR-DOC-005 | System SHALL classify each document by type using a configurable document taxonomy (e.g. FNOL, Claimant Statement, Police Report). | Must | Taxonomy is a prerequisite (see §3). |
| FR-DOC-006 | System SHALL store or reference extracted text and optional structured fields for downstream processing. | Must | Required for summarization and BED check. |

### 1.2 Normalization & Fact Extraction

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-NORM-001 | System SHALL normalize dates, locations, and entity names to a canonical form where possible. | Should | Reduces conflict false positives. |
| FR-NORM-002 | System SHALL extract entities: claimants, drivers, vehicles, incident date/time, location, policy number, police event number, damage areas. | Must | Feeds consolidated facts and timeline. |
| FR-NORM-003 | System SHALL support AI-based extraction (e.g. LLM) with configurable fallback to rules/patterns when AI disabled or unavailable. | Must | Config: `ai.enabled`, provider, model. |
| FR-NORM-004 | System SHALL produce a consolidated facts model with fact-to-document mapping for traceability. | Must | Required for conflicts and liability. |
| FR-NORM-005 | System SHALL build a master timeline from document dates and extracted events. | Must | One timeline per claim. |

### 1.3 Baseline Expectations (BED / Rubric)

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-BED-001 | System SHALL evaluate each claim against a **Baseline Expectations Document (BED)** defining required documents, expected fields, and quality/completeness thresholds. | Must | BED is a prerequisite (see §3). |
| FR-BED-002 | BED SHALL be versioned and effective-dated; system SHALL use the configured BED version for scoring. | Should | Enables change control and audit. |
| FR-BED-003 | System SHALL score each requirement on: existence, completeness, quality; and produce an overall readiness score (e.g. 0–100) and confidence level (High/Medium/Low). | Must | Weights configurable (e.g. existence 0.3, completeness 0.4, quality 0.3). |
| FR-BED-004 | System SHALL output a requirement-level scoring dashboard with rationale and rule hits/misses. | Must | For consultant review and tuning. |
| FR-BED-005 | BED SHALL support claim type and stage (e.g. Motor, Pre-Adjudication) so only relevant requirements apply. | Should | Enables multi-LOB and stage-specific rubrics. |

### 1.4 Gap, Conflict & Risk Detection

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-GAP-001 | System SHALL identify **gaps**: missing required documents or fields per BED, with severity (High/Medium/Low) and required_item. | Must | |
| FR-GAP-002 | System SHALL identify **conflicts**: same fact with different values across documents (e.g. date, location), with conflicting documents and values. | Must | |
| FR-GAP-003 | System SHALL identify **risks**: late FNOL, prior claims, statement similarity, stale documents, etc., per configurable rules. | Must | Rules in config/BED. |
| FR-GAP-004 | All findings SHALL reference evidence (document IDs, paragraphs) for auditability. | Must | |

### 1.5 Preliminary Liability Assessment

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-LIA-001 | System SHALL produce a **preliminary liability assessment** (not a final determination) using a defined **liability rubric** (see §3). | Must | Rubric is a prerequisite. |
| FR-LIA-002 | Assessment SHALL include: recommended_liability (e.g. Claimant at Fault, Third Party at Fault, Shared Liability, Insufficient Information), confidence level and score, and optional liability percentage split. | Must | |
| FR-LIA-003 | Assessment SHALL include: key factors, supporting evidence, contradicting evidence, missing information, assessment rationale, and consultant guidance. | Must | |
| FR-LIA-004 | Liability logic SHALL consider: incident type, parties, road rules (e.g. Australian road rules), contributory negligence, and evidence strength. | Should | Domain rules configurable/extensible. |
| FR-LIA-005 | System SHALL display a clear disclaimer that the output is preliminary and for consultant assistance only. | Must | |

### 1.6 Recommendations & Next Steps

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-REC-001 | System SHALL generate prioritized recommendations (High/Medium/Low) linked to gaps, conflicts, and risks. | Must | |
| FR-REC-002 | Each recommendation SHALL include: action, description, rationale, and optional templated outreach. | Should | |
| FR-REC-003 | System SHALL surface “Your next steps” (e.g. top 3–5 actions) in the dossier overview. | Must | |

### 1.7 Dossier Output & UX

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-DOS-001 | System SHALL generate a **claim dossier** (HTML and/or other formats) containing: executive summary, readiness index, consolidated facts, liability assessment, gaps, conflicts, risks, recommendations, scoring dashboard, timeline, document summaries. | Must | |
| FR-DOS-002 | Dossier SHALL provide an at-a-glance strip: status (e.g. Ready to proceed / Action required), liability, critical issue count, next action. | Must | |
| FR-DOS-003 | Dossier SHALL organize content into a small set of tabs (e.g. Overview, Liability, Issues, Detail, Documents) to reduce cognitive load. | Should | |
| FR-DOS-004 | Detail sections (e.g. Readiness, Facts, Timeline, Gaps, Conflicts, Risks, Recommendations) SHALL be collapsible; liability factors and evidence SHALL be expandable. | Should | |
| FR-DOS-005 | System SHALL support ClaimCenter-style branding (colors, layout) for consistency when embedded. | Should | |
| FR-DOS-006 | Dossier SHALL be exportable or viewable without requiring live connection to processing engine (e.g. static HTML or PDF). | Should | |

### 1.8 Processing & API

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-API-001 | System SHALL expose an API to trigger **process claim** (ingest → normalize → BED → gaps/conflicts/risks → liability → recommendations → dossier). | Must | For both standalone and ClaimCenter integration. |
| FR-API-002 | System SHALL expose an API to **retrieve dossier** (HTML or JSON) for a claim. | Must | |
| FR-API-003 | System SHALL support idempotent processing (same claim_id can be re-run; result overwritten or versioned). | Should | |
| FR-API-004 | Processing SHALL be configurable to run synchronously or asynchronously with status/polling. | Should | Async for large batches. |

### 1.9 Integration (ClaimCenter-Specific)

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-INT-001 | When integrated, system SHALL read claim and document list from ClaimCenter (via REST/API or event). | Must | |
| FR-INT-002 | When integrated, system SHALL write or attach the generated dossier to the claim (e.g. Document Manager, activity, or custom object). | Must | |
| FR-INT-003 | When integrated, UI SHALL be accessible from within ClaimCenter (embedded screen, tab, or deep link) with consistent look and feel. | Must | |
| FR-INT-004 | When integrated, system SHALL use ClaimCenter security (user/role) for access control where applicable. | Should | |
| FR-INT-005 | When integrated, system SHALL align with ClaimCenter data model (claim number, exposure, etc.) as agreed. | Must | |

### 1.10 Non-Functional

| ID | Requirement | Priority | Notes |
|----|-------------|----------|--------|
| FR-NF-001 | Configuration (BED path, AI provider, thresholds) SHALL be externalized (file/env) and not hard-coded. | Must | |
| FR-NF-002 | API keys and secrets SHALL be stored in environment or secure vault, not in code. | Must | |
| FR-NF-003 | System SHALL support deployment in read-only or serverless environments (e.g. no local file writes for state where not required). | Should | |
| FR-NF-004 | For production: authentication, authorization, HTTPS, input sanitization, and rate limiting SHALL be in place. | Must | |

---

## 2. High-Level Timeline of Activity

Two tracks: **Standalone** (web app + API, no ClaimCenter) and **Integrated** (ClaimCenter-native). Integrated assumes Standalone core exists or is built first.

### 2.1 Prerequisites (Before Build)

| Phase | Activity | Duration (est.) | Dependency |
|-------|----------|------------------|-------------|
| **P0** | Define and agree **document taxonomy** (document types, required for BED). | 1–2 weeks | Business + SME |
| **P0** | Author **BED (rubric)** for target segment (e.g. Motor Pre-Adjudication): requirements, fields, quality criteria, thresholds. | 2–4 weeks | SME, Legal/Compliance |
| **P0** | Define **liability rubric**: outcome set (e.g. Claimant/TP/Shared/Insufficient), factors, road rules, confidence bands. | 2–3 weeks | Claims, Legal |
| **P0** | Secure **AI/LLM** provider and API key; agree model and guardrails. | 1 week | IT, Security |
| **P0 (Integrated)** | ClaimCenter environment (dev/sandbox), API access, and integration approach (REST, events, UI embed). | 2–4 weeks | IT, Guidewire |

### 2.2 Standalone Build (Not Integrated into ClaimCenter)

| Phase | Activity | Duration (est.) | Output |
|-------|----------|------------------|--------|
| **1 – Foundation** | Project setup, config (YAML/env), document retriever (file/DMS), taxonomy + classifier, text extraction (PDF/DOCX/etc.). | 3–4 weeks | Ingestion pipeline, config |
| **2 – BED & Scoring** | BED loader, existence/completeness/quality scoring, readiness index, scoring dashboard. | 2–3 weeks | BED engine, readiness output |
| **3 – Analysis** | Normalizer, fact extraction (AI + fallback), consolidated facts, timeline; gap/conflict/risk detection. | 3–4 weeks | Facts, gaps, conflicts, risks |
| **4 – Liability** | Liability rubric implementation, liability analyzer (factors, evidence, rationale), consultant guidance. | 3–4 weeks | Preliminary liability assessment |
| **5 – Recommendations & Dossier** | Recommendations engine (linked to gaps/conflicts/risks), dossier generator (HTML), at-a-glance + tabs + collapsibles. | 2–3 weeks | Dossier output |
| **6 – Web & API** | Flask (or equivalent) app: dashboard, process claim, view dossier; REST API for process and get dossier. | 2–3 weeks | Working standalone app |
| **7 – Hardening** | Error handling, idempotency, config validation, logging, security (auth, HTTPS, sanitization). | 2 weeks | Production-ready standalone |

**Total standalone (after prerequisites):** ~18–24 weeks (≈4.5–6 months).

### 2.3 Integrated into ClaimCenter

| Phase | Activity | Duration (est.) | Dependency |
|-------|----------|------------------|-------------|
| **I1 – Integration design** | Agree integration pattern: API-only (ClaimCenter calls LiabilityIQ), or full embed (UI + data). Document APIs, auth, claim/document IDs. | 1–2 weeks | Standalone API |
| **I2 – Data integration** | ClaimCenter → LiabilityIQ: claim context + document list; fetch document content (ClaimCenter Doc Manager or gateway). | 3–4 weeks | ClaimCenter API, Doc Manager |
| **I3 – Processing & storage** | Trigger process from ClaimCenter (button/activity/batch); store dossier (Doc Manager attachment or external store + link). | 2–3 weeks | I2 |
| **I4 – UI integration** | Embed dossier UI in ClaimCenter (iframe, GW custom screen, or PCF). Match theme and navigation. | 3–4 weeks | ClaimCenter UI stack |
| **I5 – End-to-end & UAT** | End-to-end tests, UAT with claims users, performance and security review. | 2–3 weeks | I1–I4 |

**Total integration (after standalone core):** ~11–16 weeks (≈3–4 months).

### 2.4 Combined Timeline (Visual)

```
Prerequisites (P0)     [==== 4–8 weeks ====]  Taxonomy, BED, Liability rubric, AI, (ClaimCenter access)
Standalone build       [=================== 18–24 weeks ===================]
                       Foundation → BED → Analysis → Liability → Dossier → Web/API → Hardening
Integrated build       (starts when API ready) [======== 11–16 weeks =========]
                       Design → Data → Process/Store → UI embed → E2E/UAT
```

- **Standalone only:** ~6–9 months from kick-off (including prerequisites).
- **Standalone + Integrated:** ~9–12 months from kick-off (parallel possible where integration starts after API stable).

---

## 3. Prerequisites in Detail

### 3.1 Document Taxonomy

- **What:** Canonical list of document types (e.g. FNOL, Claimant Statement, Police Report, Repair Quote).
- **Why:** Required for BED (which documents are required), classification, and reporting.
- **Who:** Claims SME + operations; align with existing ClaimCenter document types if integrating.

### 3.2 Baseline Expectations Document (BED / Rubric)

- **What:** Structured specification (e.g. YAML) per claim type/stage containing:
  - Requirement ID, name, category (Existence/Completeness/Quality).
  - Required document types and expected fields.
  - Quality criteria and thresholds (completeness, quality).
  - Weights and readiness bands (e.g. High ≥80, Medium ≥60, Low <60).
- **Why:** Ensures consistent, auditable “decision readiness” and gap detection.
- **Who:** Claims SME, Legal/Compliance; version-controlled.

### 3.3 Liability Rubric

- **What:** Definition of:
  - **Outcomes:** e.g. Claimant at Fault, Third Party at Fault, Shared Liability, Insufficient Information (and optionally No Fault / Single Vehicle).
  - **Factors:** e.g. right of way, traffic violation, contributory negligence; how they map to parties and confidence.
  - **Rules:** e.g. Australian road rules for roundabout, give way, rear-end, parked vehicle; exceptions and complexity.
  - **Evidence:** What counts as supporting vs contradicting; how missing information is stated.
- **Why:** Ensures preliminary liability is consistent, explainable, and aligned with legal/claims standards.
- **Who:** Claims, Legal; optional actuarial input for percentage splits.

### 3.4 AI/LLM Access

- **What:** Provider (e.g. OpenAI), model (e.g. GPT-4o-mini), API key, and guardrails (no PII in prompts if required, rate limits).
- **Why:** Used for summarization, entity extraction, risk/recommendations, liability narrative; fallback to rules when disabled.

### 3.5 ClaimCenter Integration (When Integrated)

- **What:** Environment (dev/sandbox), API/event access, document retrieval mechanism, UI embed method (iframe, custom screen, PCF), and security model.
- **Why:** Required to read claims/documents and write/attach dossiers and to present UI inside ClaimCenter.

---

## 4. High-Level Approach

### 4.1 Architecture

- **Standalone:** Stateless processing service (e.g. Flask/FastAPI) + optional queue for async; document source and BED/config externalized; dossier can be generated on-demand or cached.
- **Integrated:** Same core engine; ClaimCenter is the document and claim source; integration layer (API client, auth, mapping) sits between ClaimCenter and LiabilityIQ.

### 4.2 Build vs Buy

- **Build:** Document ingestion, BED engine, scoring, gap/conflict/risk rules, liability rubric logic, recommendations, dossier generator, web/API. Custom to your taxonomy, BED, and liability rules.
- **Buy/Reuse:** LLM for summarization and extraction; optional NLP/entity libraries; ClaimCenter itself for claim/document storage when integrated.

### 4.3 Team (Typical)

- **Product/Ops:** BED and liability rubric ownership, UAT.
- **Claims SME:** Taxonomy, BED content, liability rules, acceptance criteria.
- **Backend:** Ingestion, BED, analysis, liability, API (Python or other).
- **Frontend:** Dossier UI, ClaimCenter embed (if applicable).
- **Integration (if ClaimCenter):** Guidewire/ClaimCenter APIs, auth, document retrieval, UI embed.
- **Security/Compliance:** API keys, PII, audit, access control.

### 4.4 Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| BED/rubric not stable | Version BED; run pilot on one segment; iterate with SME. |
| AI cost/latency | Use smaller/faster model where possible; fallback to rules; cache. |
| ClaimCenter API limits or changes | Abstract integration behind adapter; maintain compatibility matrix. |
| Dossier too complex for users | Keep “at-a-glance” and “next steps” first; collapsible detail; user feedback. |

---

## 5. Summary

- **Functional requirements** above cover document ingestion, normalization, BED scoring, gaps/conflicts/risks, preliminary liability, recommendations, dossier output, API, and (when applicable) ClaimCenter integration.
- **Timeline:** Prerequisites 4–8 weeks; **standalone** 18–24 weeks; **integrated** additional 11–16 weeks after API-ready.
- **Prerequisites:** Document taxonomy, **BED (rubric)**, **liability rubric**, AI/LLM access, and (for integration) ClaimCenter environment and integration approach.
- **Approach:** Build core engine and BED/liability logic; reuse LLM where helpful; add web/API for standalone, then integration and UI embed for ClaimCenter.

Using this, you can scope sprints, align stakeholders on prerequisites, and track delivery for both standalone and ClaimCenter-integrated options.
