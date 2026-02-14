#!/usr/bin/env python3
"""
Anonymize text without calling an LLM.

Useful for testing PII detection, inspecting vault mappings, or
preprocessing data before sending to an LLM separately.

Usage:
    python scripts/anonymize_only.py --prompt "Call John Doe at 555-123-4567"
    python scripts/anonymize_only.py --prompt-file data.txt --use-faker
    python scripts/anonymize_only.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.anonymization.scanner import anonymize_text, create_anonymize_scanner
from src.vault.vault import create_vault
from src.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--prompt",
        type=str,
        help="The prompt text to anonymize.",
    )
    parser.add_argument(
        "--prompt-file",
        type=str,
        help="Path to a file containing the prompt text.",
    )
    parser.add_argument(
        "--use-faker",
        action="store_true",
        help="Use realistic fake data instead of [REDACTED_*] placeholders.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Entity detection confidence threshold (default: 0.5).",
    )
    parser.add_argument(
        "--use-onnx",
        action="store_true",
        help="Use ONNX runtime for faster inference.",
    )
    parser.add_argument(
        "--language",
        type=str,
        default="en",
        choices=["en", "zh"],
        help="Language for entity detection (default: en).",
    )
    parser.add_argument(
        "--output-json",
        action="store_true",
        help="Output results as JSON.",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO).",
    )

    args = parser.parse_args()
    setup_logging(args.log_level)

    if args.prompt:
        prompt = args.prompt
    elif args.prompt_file:
        prompt = Path(args.prompt_file).read_text().strip()
    else:
        parser.error("Either --prompt or --prompt-file is required.")

    vault = create_vault()
    scanner = create_anonymize_scanner(
        vault,
        use_faker=args.use_faker,
        threshold=args.threshold,
        use_onnx=args.use_onnx,
        language=args.language,
    )

    sanitized_prompt, is_valid, risk_score = anonymize_text(scanner, prompt)

    if args.output_json:
        output = {
            "original_prompt": prompt,
            "anonymized_prompt": sanitized_prompt,
            "pii_detected": not is_valid,
            "risk_score": risk_score,
            "vault_mappings": [
                {"placeholder": p, "original": o}
                for p, o in vault.get()
            ],
        }
        print(json.dumps(output, indent=2))
    else:
        print("--- Original ---")
        print(prompt)
        print()
        print("--- Anonymized ---")
        print(sanitized_prompt)
        print()
        print(f"PII Detected: {not is_valid}")
        print(f"Risk Score: {risk_score}")
        print()
        if vault.get():
            print("--- Vault Mappings ---")
            for placeholder, original in vault.get():
                print(f"  {placeholder} -> {original}")


if __name__ == "__main__":
    main()
