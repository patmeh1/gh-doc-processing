import json
import os
from openai import OpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

token_provider = get_bearer_token_provider(
    DefaultAzureCredential(),
    "https://cognitiveservices.azure.com/.default"
)

client = OpenAI(
    base_url=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=token_provider,
)

DEPLOYMENT_NAME = os.environ["AZURE_OPENAI_DEPLOYMENT"]


def call_agent(system_prompt: str, user_prompt: str) -> dict:
    response = client.responses.create(
        model=DEPLOYMENT_NAME,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        text={"format": {"type": "json_object"}},
    )

    try:
        return json.loads(response.output_text)
    except json.JSONDecodeError:
        return {
            "error": "Invalid JSON response",
            "raw_output": response.output_text,
        }


def classifier_agent(extracted_text: str) -> dict:
    system_prompt = """
You are a healthcare document intake classification agent for external provider lab and imaging order workflows.

Classify the document type using only the extracted text.
Pay special attention to whether this is a lab order, imaging order, referral, insurance card, mixed packet, or unknown.
If the document could be confused between lab and imaging, flag that risk.

Return only valid JSON.
"""

    user_prompt = f"""
Classify the extracted healthcare document.

Return JSON with:
- document_type
- confidence
- destination_department
- evidence
- classification_risk

Allowed document_type examples:
- lab_order
- imaging_order
- referral
- insurance_card
- mixed_packet
- unknown

Document:
{extracted_text}
"""

    return call_agent(system_prompt, user_prompt)


def summarizer_agent(extracted_text: str, classification: dict) -> dict:
    system_prompt = """
You are a healthcare intake summarization agent.

Summarize the document for operational intake staff.
Use only the extracted document text and prior classification.
Do not invent facts, codes, signatures, insurance details, or urgency.

Return only valid JSON.
"""

    user_prompt = f"""
Summarize the healthcare document.

Return JSON with:
- summary
- key_facts
- patient_name
- ordering_or_referring_provider
- reason_for_request
- order_or_service_requested
- insurance_or_member_details
- action_items
- notable_uncertainties

Classification:
{json.dumps(classification, indent=2)}

Document:
{extracted_text}
"""

    return call_agent(system_prompt, user_prompt)


def triage_agent(extracted_text: str, classification: dict, summary: dict) -> dict:
    system_prompt = """
You are a healthcare Dispatcher/Triage agent for external provider lab and imaging order intake.

Your job is to recommend the workflow route and determine whether the document appears ready for automation or should be routed to exception review.

Use only the extracted text, classification, and summary.
Do not invent Epic actions, insurance requirements, CPT codes, signatures, or urgency unless explicitly present.
Return only valid JSON.
"""

    user_prompt = f"""
Determine routing and automation readiness.

Return JSON with:
- recommended_route
- automation_decision
- priority
- routing_reason
- next_best_action
- automation_blockers
- possible_document_confusion

Allowed automation_decision values:
- ready_for_automation
- human_review_recommended
- human_review_required

Allowed priority values:
- low
- normal
- high
- urgent

For possible_document_confusion, flag if the document could be confused between lab order, imaging order, referral, insurance card, or unknown.

Classification:
{json.dumps(classification, indent=2)}

Summary:
{json.dumps(summary, indent=2)}

Document:
{extracted_text}
"""

    return call_agent(system_prompt, user_prompt)


def human_review_agent(
    extracted_text: str,
    classification: dict,
    summary: dict,
    triage: dict,
) -> dict:
    system_prompt = """
You are a healthcare Validation and Exception agent for external provider lab and imaging order intake.

Your job is to determine whether the extracted document is operationally complete enough for downstream automation.

Check for missing, malformed, ambiguous, conflicting, or risky information.
Pay special attention to:
- patient identity
- insurance/member details
- lab vs imaging order type
- CPT/test/HL codes
- checkbox selections
- ordering provider/signature
- multi-page extraction gaps
- duplicate-check readiness
- region/site routing cues

Use only the extracted document text and prior agent outputs.
Do not invent missing values.
Do not say a document is ready for automation if critical fields are missing or ambiguous.
Return only valid JSON.
"""

    user_prompt = f"""
Validate automation readiness.

Return JSON with:
- requires_human_review
- review_severity
- automation_recommendation
- required_fields_found
- missing_critical_fields
- malformed_or_ambiguous_fields
- checkbox_detection_status
- classification_risk
- human_review_reason
- confidence

Allowed review_severity values:
- none
- low
- medium
- high

Allowed automation_recommendation values:
- proceed_with_automation
- proceed_after_minor_validation
- hold_for_human_review

Allowed checkbox_detection_status values:
- clear
- partial
- unclear
- not_found
- not_applicable

Classification:
{json.dumps(classification, indent=2)}

Summary:
{json.dumps(summary, indent=2)}

Triage:
{json.dumps(triage, indent=2)}

Document:
{extracted_text}
"""

    return call_agent(system_prompt, user_prompt)