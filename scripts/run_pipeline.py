#!/usr/bin/env python3
"""
Run the PII Anonymization & Deanonymization pipeline.

This script executes the full workflow:
  1. Initialize a Vault for storing PII mappings
  2. Configure the Anonymize scanner
  3. Configure the Deanonymize scanner
  4. Anonymize the user prompt (replace PII with placeholders)
  5. Send the anonymized prompt to an LLM
  6. Deanonymize the LLM response (restore original PII)

Usage:
    python scripts/run_pipeline.py --prompt "Send email to John Doe at john@example.com"
    python scripts/run_pipeline.py --prompt-file input.txt --config config/default.yaml
    python scripts/run_pipeline.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline import PIIAnonymizationPipeline, PipelineConfig
from src.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load pipeline configuration from a YAML file."""
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def build_pipeline_config(raw_config: dict) -> PipelineConfig:
    """Convert a raw YAML config dict into a PipelineConfig."""
    anon = raw_config.get("anonymization", {})
    deanon = raw_config.get("deanonymization", {})
    llm = raw_config.get("llm", {})

    return PipelineConfig(
        use_faker=anon.get("use_faker", False),
        threshold=anon.get("threshold", 0.5),
        use_onnx=anon.get("use_onnx", False),
        language=anon.get("language", "en"),
        entity_types=anon.get("entity_types") or None,
        hidden_names=anon.get("hidden_names") or None,
        allowed_names=anon.get("allowed_names") or None,
        preamble=anon.get("preamble", ""),
        matching_strategy=deanon.get("matching_strategy", "exact"),
        llm_model=llm.get("model", "gpt-3.5-turbo"),
        llm_temperature=llm.get("temperature", 0.0),
        llm_max_tokens=llm.get("max_tokens", 512),
        llm_system_message=llm.get(
            "system_message", "You are a helpful assistant."
        ),
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--prompt",
        type=str,
        help="The prompt text to process.",
    )
    parser.add_argument(
        "--prompt-file",
        type=str,
        help="Path to a file containing the prompt text.",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to the pipeline config YAML file (default: config/default.yaml).",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Skip the LLM call. Useful for testing anonymization only.",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO).",
    )
    parser.add_argument(
        "--output-json",
        action="store_true",
        help="Output results as JSON instead of human-readable text.",
    )

    args = parser.parse_args()
    setup_logging(args.log_level)

    # Get the prompt
    if args.prompt:
        prompt = args.prompt
    elif args.prompt_file:
        prompt = Path(args.prompt_file).read_text().strip()
    else:
        parser.error("Either --prompt or --prompt-file is required.")

    # Load config
    config_path = Path(args.config)
    if config_path.exists():
        raw_config = load_config(str(config_path))
        pipeline_config = build_pipeline_config(raw_config)
        logger.info("Loaded config from %s", config_path)
    else:
        pipeline_config = PipelineConfig()
        logger.info("Using default config (config file not found: %s)", config_path)

    # Build and run pipeline
    pipeline = PIIAnonymizationPipeline(pipeline_config)

    if args.no_llm:
        # Use a mock LLM that echoes back the anonymized prompt
        def mock_llm(p: str) -> str:
            return f"[Mock LLM Response] Received prompt: {p}"

        result = pipeline.run(prompt, llm_callable=mock_llm)
    else:
        result = pipeline.run(prompt)

    # Output results
    if args.output_json:
        output = {
            "original_prompt": result.original_prompt,
            "anonymized_prompt": result.anonymized_prompt,
            "llm_response": result.llm_response,
            "deanonymized_response": result.deanonymized_response,
            "pii_detected": result.pii_detected,
            "risk_score": result.risk_score,
            "vault_mappings": [
                {"placeholder": p, "original": o}
                for p, o in result.vault_mappings
            ],
        }
        print(json.dumps(output, indent=2))
    else:
        print("=" * 60)
        print("PII Anonymization & Deanonymization Pipeline Results")
        print("=" * 60)
        print()
        print("--- Original Prompt ---")
        print(result.original_prompt)
        print()
        print("--- Anonymized Prompt ---")
        print(result.anonymized_prompt)
        print()
        print(f"PII Detected: {result.pii_detected}")
        print(f"Risk Score: {result.risk_score}")
        print()
        if result.vault_mappings:
            print("--- Vault Mappings ---")
            for placeholder, original in result.vault_mappings:
                print(f"  {placeholder} -> {original}")
            print()
        print("--- LLM Response ---")
        print(result.llm_response)
        print()
        print("--- Deanonymized Response ---")
        print(result.deanonymized_response)
        print()


if __name__ == "__main__":
    main()
