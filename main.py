import json
from pathlib import Path
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.identity import DefaultAzureCredential

from agents import (
    classifier_agent,
    summarizer_agent,
    triage_agent,
    human_review_agent,
)

DOC_INTEL_ENDPOINT = "https://osf-doc-intelligence.cognitiveservices.azure.com/"
INPUT_FILE = "sample_docs/DIDNT FIND ANY.pdf"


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


def run_workflow(extracted_text: str) -> dict:
    classification = classifier_agent(extracted_text)
    summary = summarizer_agent(extracted_text, classification)
    triage = triage_agent(extracted_text, classification, summary)
    human_review = human_review_agent(extracted_text, classification, summary, triage)

    return {
        "classification_agent": classification,
        "summarizer_agent": summary,
        "triage_agent": triage,
        "validation_exception_agent": human_review,
    }


if __name__ == "__main__":
    Path("outputs").mkdir(exist_ok=True)

    input_path = Path(INPUT_FILE)
    output_base = input_path.stem

    print("Extracting document with Document Intelligence...")
    extracted_text = extract_text_with_document_intelligence(INPUT_FILE)

    extracted_text_path = f"outputs/{output_base}_extracted_text.txt"
    with open(extracted_text_path, "w", encoding="utf-8") as f:
        f.write(extracted_text)

    print("Running multi-agent workflow...")
    result = run_workflow(extracted_text)

    output_json_path = f"outputs/{output_base}_workflow_output.json"
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))
    print(f"\nSaved extracted text to {extracted_text_path}")
    print(f"Saved workflow output to {output_json_path}")