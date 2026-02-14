"""
Deanonymize scanner configuration and execution.

This module wraps the LLM Guard Deanonymize output scanner, which restores
placeholder tokens in LLM responses with the original PII values stored in
the shared Vault during anonymization.
"""

import logging
from typing import Tuple

from llm_guard.output_scanners import Deanonymize
from llm_guard.output_scanners.deanonymize import MatchingStrategy
from llm_guard.vault import Vault

logger = logging.getLogger(__name__)


def create_deanonymize_scanner(
    vault: Vault,
    *,
    matching_strategy: str = "exact",
) -> Deanonymize:
    """
    Create and configure a Deanonymize output scanner.

    Args:
        vault: The same Vault instance used by the Anonymize scanner.
            It must be populated during the anonymization step before
            deanonymization can restore values.
        matching_strategy: Strategy for finding placeholders in LLM output.
            Options:
                - "exact": Exact string match (fastest, default).
                - "case_insensitive": Matches regardless of letter case.
                - "fuzzy": Fuzzy matching for when the LLM slightly alters placeholders.
                - "combined_exact_fuzzy": Tries exact first, then fuzzy.

    Returns:
        Configured Deanonymize scanner instance.

    Example:
        >>> from llm_guard.vault import Vault
        >>> vault = Vault()
        >>> scanner = create_deanonymize_scanner(vault, matching_strategy="combined_exact_fuzzy")
    """
    strategy = MatchingStrategy(matching_strategy)
    logger.info(
        "Creating Deanonymize scanner (matching_strategy=%s)", strategy.value
    )

    scanner = Deanonymize(vault, matching_strategy=strategy)

    logger.info("Deanonymize scanner created successfully")
    return scanner


def deanonymize_text(
    scanner: Deanonymize,
    anonymized_prompt: str,
    llm_output: str,
) -> Tuple[str, bool, float]:
    """
    Run the Deanonymize scanner on an LLM output.

    Locates placeholder tokens in the LLM response and replaces them with
    the original PII values from the Vault.

    Args:
        scanner: Configured Deanonymize scanner instance.
        anonymized_prompt: The anonymized prompt that was sent to the LLM.
        llm_output: The raw output from the LLM containing placeholders.

    Returns:
        A tuple of:
            - deanonymized_output: Text with placeholders replaced by original values.
            - is_valid: Always True for deanonymization.
            - risk_score: Always -1.0 (not applicable for deanonymization).

    Example:
        >>> output = "Hello [REDACTED_PERSON_1], your account is ready."
        >>> restored, is_valid, score = deanonymize_text(scanner, anon_prompt, output)
        >>> print(restored)
        'Hello John Doe, your account is ready.'
    """
    logger.info("Deanonymizing LLM output (%d characters)", len(llm_output))
    deanonymized_output, is_valid, risk_score = scanner.scan(
        anonymized_prompt, llm_output
    )

    if deanonymized_output != llm_output:
        logger.info("Placeholders restored in output")
    else:
        logger.info("No placeholders found in output to restore")

    return deanonymized_output, is_valid, risk_score
