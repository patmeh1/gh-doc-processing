# Multi-Agent Document Intelligence Pipeline

A production-oriented multi-agent document intelligence workflow built with:

- Azure Document Intelligence
- Azure OpenAI / Microsoft Foundry
- Multi-agent orchestration
- Structured workflow decisioning
- Human-in-the-loop validation

This project demonstrates how enterprise document workflows evolve from simple OCR pipelines into intelligent automation systems capable of classification, routing, validation, exception handling, and trusted downstream decisioning.

The current implementation focuses on healthcare intake workflows involving:

- lab orders
- imaging orders
- referrals
- insurance cards
- mixed multi-page packets
- scanned and handwritten documents

---

# Architecture

```text
Document Source (Fax / PDF / Scan / EMR)
↓
Azure Document Intelligence
(OCR + layout + forms + checkbox extraction)
↓
Classification Agent
↓
Summarization Agent
↓
Triage Agent
↓
Validation / Exception Agent
↓
Structured Decision Payload
↓
Queue / Workflow / Human Review / Epic / Downstream Automation
```

---

# Why Multi-Agent Instead of One Prompt?

Most enterprise document workflows fail after OCR.

OCR extracts text.

But operational systems still need to answer:

- What type of document is this?
- Is the packet complete?
- Is the extraction trustworthy?
- Can this safely proceed to automation?
- Should this route to human review?
- Is this a lab order, referral, or mixed packet?

This repository demonstrates a decomposition approach where specialized agents own bounded workflow responsibilities.

Benefits:

- separation of concerns
- structured outputs
- auditability
- safer automation
- easier debugging
- observability
- retry isolation
- progressive automation maturity

---

# Why Azure Document Intelligence?

Azure Document Intelligence acts as the extraction substrate before reasoning begins.

Instead of relying on raw PDF ingestion into an LLM, Document Intelligence provides:

- OCR optimized for scanned documents
- layout-aware parsing
- table extraction
- checkbox detection
- form understanding
- multi-page packet extraction
- positional context
- confidence signals
- async document processing

Extraction and reasoning are intentionally separated.

```python
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.identity import DefaultAzureCredential

def extract_text_with_document_intelligence(file_path: str) -> str:
    client = DocumentIntelligenceClient(
        endpoint=DOC_INTEL_ENDPOINT,
        credential=DefaultAzureCredential()
    )

    with open(file_path, "rb") as document:
        poller = client.begin_analyze_document(
            model_id="prebuilt-layout",
            body=document,
        )

    result = poller.result()

    print(f"Pages processed by Document Intelligence: {len(result.pages)}")

    for page in result.pages:
        print(f"Processed page: {page.page_number}")

    return result.content
```

At this stage:

> Document Intelligence extracts. Agents reason.

That separation matters.

---

# Multi-Agent Workflow

## 1. Classification Agent

### Purpose

Determine workflow type before downstream routing.

Examples:

- lab_order
- imaging_order
- referral
- insurance_card
- mixed_packet
- unknown

### Responsibilities

- identify workflow type
- reduce bad routing
- detect workflow ambiguity
- flag mixed packets

### Example

```python
def classifier_agent(extracted_text: str) -> dict:
    system_prompt = """
You are a healthcare document intake classification agent for external provider lab and imaging order workflows.

Classify the document type using only the extracted text.

Pay special attention to whether this is a:
- lab order
- imaging order
- referral
- insurance card
- mixed packet
- unknown

Return only valid JSON.
"""
```

### Example Output

```json
{
  "document_type": "lab_order",
  "confidence": 0.93,
  "destination_department": "lab_intake",
  "classification_risk": "low"
}
```

---

## 2. Summarization Agent

### Purpose

Convert noisy OCR output into operational context.

This agent extracts:

- patient identity
- provider details
- service requested
- insurance/member information
- action items
- operational uncertainties

### Example

```python
def summarizer_agent(extracted_text: str, classification: dict) -> dict:
```

### Example Output

```json
{
  "patient_name": "John Doe",
  "order_or_service_requested": "MRI Brain",
  "insurance_or_member_details": "BCBS PPO",
  "notable_uncertainties": [
    "Handwritten phone number partially illegible"
  ]
}
```

---

## 3. Triage Agent

### Purpose

Determine automation readiness and workflow routing.

This agent effectively acts as intelligent Dispatcher logic.

### Responsibilities

- recommend workflow route
- determine automation readiness
- identify blockers
- prioritize workflows
- detect routing ambiguity

### Example

```python
def triage_agent(
    extracted_text: str,
    classification: dict,
    summary: dict
) -> dict:
```

### Example Output

```json
{
  "recommended_route": "lab_queue",
  "automation_decision": "human_review_required",
  "priority": "high",
  "automation_blockers": [
    "Missing CPT code"
  ]
}
```

This transforms extraction into workflow decisioning.

---

## 4. Validation / Exception Agent

### Purpose

Determine whether the document is operationally complete enough for downstream automation.

This is the trust layer of the pipeline.

### Checks Include

- missing critical fields
- malformed values
- packet completeness
- multi-page extraction gaps
- checkbox ambiguity
- provider signature presence
- duplicate-check readiness
- low-confidence extraction risk

### Example

```python
def human_review_agent(
    extracted_text: str,
    classification: dict,
    summary: dict,
    triage: dict,
) -> dict:
```

### Example Output

```json
{
  "requires_human_review": true,
  "review_severity": "high",
  "automation_recommendation": "hold_for_human_review",
  "human_review_reason": "Packet may be incomplete."
}
```

This prevents unsafe automation.

---

# Human-in-the-Loop Workflows

Human review is not treated as failure.

Instead, it becomes a supervision and improvement loop.

```text
Prebuilt Extraction
↓
Agent Validation
↓
Human Correction
↓
Store Corrected Mappings
↓
Repeated Failure Patterns
↓
Custom Extraction Training
↓
Lower Exception Rates
```

This creates progressive automation maturity over time.

---

# Decision Payload Pattern

The final workflow output is not chat text.

It becomes structured workflow state for downstream systems.

### Example

```json
{
  "document_type": "lab_order",
  "recommended_route": "lab_queue",
  "automation_decision": "ready_for_automation",
  "review_severity": "low"
}
```

This payload can feed:

- UiPath Dispatcher
- workflow queues
- Epic integrations
- reporting systems
- audit pipelines
- exception review queues

---

# Example Workflow

```bash
python main.py
```

### Example Runtime Flow

```text
Extracting document with Document Intelligence...
Pages processed by Document Intelligence: 3

Running multi-agent workflow...

Saved extracted text to outputs/sample_extracted_text.txt
Saved workflow output to outputs/sample_workflow_output.json
```

---

# Environment Variables

```bash
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_DEPLOYMENT=
```

Authentication uses:

```python
DefaultAzureCredential()
```

This enables:

- Azure CLI auth
- Managed Identity
- workload identity
- enterprise authentication flows

---

# Future Enhancements

Potential next steps:

- cross-document entity resolution
- Epic/FHIR validation tools
- SQL-backed rule evaluation
- confidence scoring policies
- custom extraction models
- async queue orchestration
- Ray/AKS distributed processing
- workflow observability dashboards
- multi-region scaling
- RAG-based packet enrichment

---

# Key Design Philosophy

The goal is not maximum AI.

The goal is trusted automation.

Good document intelligence systems should answer:

> “Can this safely proceed?”

not just:

> “What text exists?”

This repository demonstrates how extraction, reasoning, validation, and decisioning can be combined into production-oriented multi-agent AI workflows.