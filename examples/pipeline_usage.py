#!/usr/bin/env python3
"""
Pipeline example: Using the PIIAnonymizationPipeline class.

This example shows how to use the high-level pipeline API that
handles the entire workflow in a single call.

Requirements:
    pip install llm-guard openai
    export OPENAI_API_KEY="your-api-key"
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline import PIIAnonymizationPipeline, PipelineConfig
from src.utils.logging_config import setup_logging

setup_logging("INFO")


def main():
    # Configure the pipeline
    config = PipelineConfig(
        use_faker=False,
        threshold=0.5,
        matching_strategy="exact",
        llm_model="gpt-3.5-turbo",
    )

    pipeline = PIIAnonymizationPipeline(config)

    prompt = (
        "Please send a confirmation email to Jane Smith at jane.smith@company.com. "
        "Her phone number is 415-555-0198 and her employee ID is stored under SSN 123-45-6789."
    )

    # Use a mock LLM for demonstration
    def mock_llm(anonymized_prompt: str) -> str:
        return (
            f"I'll send the confirmation email. Here's a draft:\n\n"
            f"Subject: Account Confirmation\n"
            f"The confirmation has been sent to the user mentioned in the prompt: "
            f"{anonymized_prompt[:80]}..."
        )

    result = pipeline.run(prompt, llm_callable=mock_llm)

    print("=" * 60)
    print("Pipeline Results")
    print("=" * 60)
    print(f"\nPII Detected: {result.pii_detected}")
    print(f"Risk Score: {result.risk_score}")
    print(f"Vault Mappings: {len(result.vault_mappings)}")
    for placeholder, original in result.vault_mappings:
        print(f"  {placeholder} -> {original}")
    print(f"\nOriginal: {result.original_prompt[:100]}...")
    print(f"\nAnonymized: {result.anonymized_prompt[:100]}...")
    print(f"\nLLM Response: {result.llm_response[:100]}...")
    print(f"\nDeanonymized: {result.deanonymized_response[:100]}...")


if __name__ == "__main__":
    main()
