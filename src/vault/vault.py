"""
Vault initialization for PII anonymization workflows.

The Vault is an in-memory store that maps placeholder strings (e.g.,
[REDACTED_PERSON_1]) back to their original PII values. A single Vault
instance must be shared between the Anonymize and Deanonymize scanners
so that replacements made during anonymization can be reversed after
the LLM responds.
"""

import logging
from typing import List, Optional, Tuple

from llm_guard.vault import Vault

logger = logging.getLogger(__name__)


def create_vault(
    existing_mappings: Optional[List[Tuple[str, str]]] = None,
) -> Vault:
    """
    Create and return a new Vault instance.

    Args:
        existing_mappings: Optional list of (placeholder, original_value) tuples
            to pre-populate the vault. Defaults to None for an empty vault.

    Returns:
        A Vault instance ready to be shared between Anonymize and Deanonymize scanners.

    Example:
        >>> vault = create_vault()
        >>> vault.get()
        []
        >>> vault = create_vault([("[REDACTED_PERSON_1]", "John Doe")])
        >>> vault.get()
        [('[REDACTED_PERSON_1]', 'John Doe')]
    """
    vault = Vault(tuples=existing_mappings)
    count = len(existing_mappings) if existing_mappings else 0
    logger.info("Vault created with %d pre-existing mappings", count)
    return vault
