"""
Anonymize scanner configuration and execution.

This module wraps the LLM Guard Anonymize input scanner, which detects PII
entities using NER models, regex patterns, and the Presidio framework. Detected
entities are replaced with consistent placeholders (e.g., [REDACTED_PERSON_1])
or realistic fake data, and the original values are stored in a shared Vault.
"""

import logging
from typing import Dict, List, Optional, Tuple

from llm_guard.input_scanners import Anonymize
from llm_guard.vault import Vault

logger = logging.getLogger(__name__)

# Default PII entity types detected by the scanner
DEFAULT_ENTITY_TYPES: List[str] = [
    "CREDIT_CARD",
    "CRYPTO",
    "EMAIL_ADDRESS",
    "IBAN_CODE",
    "IP_ADDRESS",
    "PERSON",
    "PHONE_NUMBER",
    "US_SSN",
    "US_BANK_NUMBER",
    "CREDIT_CARD_RE",
    "UUID",
    "EMAIL_ADDRESS_RE",
    "US_SSN_RE",
]


def create_anonymize_scanner(
    vault: Vault,
    *,
    hidden_names: Optional[List[str]] = None,
    allowed_names: Optional[List[str]] = None,
    entity_types: Optional[List[str]] = None,
    preamble: str = "",
    use_faker: bool = False,
    threshold: float = 0.5,
    use_onnx: bool = False,
    language: str = "en",
) -> Anonymize:
    """
    Create and configure an Anonymize input scanner.

    Args:
        vault: Shared Vault instance for storing placeholder-to-original mappings.
        hidden_names: Custom names to always anonymize (e.g., internal project names).
        allowed_names: Names to skip during anonymization (e.g., public figures).
        entity_types: PII entity types to detect. If None, uses DEFAULT_ENTITY_TYPES.
        preamble: Text to prepend to the sanitized prompt.
        use_faker: If True, replaces PII with realistic fake data instead of
            bracket-style placeholders like [REDACTED_PERSON_1].
        threshold: Minimum confidence score (0.0-1.0) for entity detection.
            Lower values catch more entities but may produce false positives.
        use_onnx: If True, uses ONNX runtime for faster NER model inference.
        language: Language for entity detection ("en" or "zh").

    Returns:
        Configured Anonymize scanner instance.

    Example:
        >>> from llm_guard.vault import Vault
        >>> vault = Vault()
        >>> scanner = create_anonymize_scanner(vault, use_faker=True)
    """
    logger.info(
        "Creating Anonymize scanner (use_faker=%s, threshold=%.2f, language=%s, use_onnx=%s)",
        use_faker,
        threshold,
        language,
        use_onnx,
    )

    scanner = Anonymize(
        vault,
        hidden_names=hidden_names,
        allowed_names=allowed_names,
        entity_types=entity_types,
        preamble=preamble,
        use_faker=use_faker,
        threshold=threshold,
        use_onnx=use_onnx,
        language=language,
    )

    logger.info("Anonymize scanner created successfully")
    return scanner


def anonymize_text(
    scanner: Anonymize, prompt: str
) -> Tuple[str, bool, float]:
    """
    Run the Anonymize scanner on a text prompt.

    Detects PII entities in the prompt and replaces them with placeholders
    or fake data. The original values are stored in the Vault for later
    deanonymization.

    Args:
        scanner: Configured Anonymize scanner instance.
        prompt: Raw text that may contain PII.

    Returns:
        A tuple of:
            - sanitized_prompt: Text with PII replaced by placeholders.
            - is_valid: False if PII was detected, True otherwise.
            - risk_score: Maximum confidence score of detected entities (0.0-1.0).

    Example:
        >>> sanitized, is_valid, score = anonymize_text(scanner, "Call John at 555-123-4567")
        >>> print(sanitized)
        'Call [REDACTED_PERSON_1] at [REDACTED_PHONE_NUMBER_1]'
    """
    logger.info("Anonymizing prompt (%d characters)", len(prompt))
    sanitized_prompt, is_valid, risk_score = scanner.scan(prompt)

    if not is_valid:
        logger.warning(
            "PII detected and anonymized (risk_score=%.2f)", risk_score
        )
    else:
        logger.info("No PII detected in prompt")

    return sanitized_prompt, is_valid, risk_score
