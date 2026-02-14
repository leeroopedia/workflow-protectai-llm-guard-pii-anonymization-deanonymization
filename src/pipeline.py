"""
End-to-end PII Anonymization-Deanonymization pipeline.

Orchestrates the full workflow: vault creation, scanner configuration,
prompt anonymization, LLM call, and output deanonymization.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from llm_guard.input_scanners import Anonymize
from llm_guard.output_scanners import Deanonymize
from llm_guard.vault import Vault

from .anonymization.scanner import anonymize_text, create_anonymize_scanner
from .deanonymization.scanner import create_deanonymize_scanner, deanonymize_text
from .vault.vault import create_vault

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Result of a full anonymize-deanonymize pipeline run."""

    original_prompt: str
    anonymized_prompt: str
    llm_response: str
    deanonymized_response: str
    pii_detected: bool
    risk_score: float
    vault_mappings: List[Tuple[str, str]]


@dataclass
class PipelineConfig:
    """Configuration for the PII anonymization pipeline."""

    # Anonymization settings
    use_faker: bool = False
    threshold: float = 0.5
    use_onnx: bool = False
    language: str = "en"
    entity_types: Optional[List[str]] = None
    hidden_names: Optional[List[str]] = None
    allowed_names: Optional[List[str]] = None
    preamble: str = ""

    # Deanonymization settings
    matching_strategy: str = "exact"

    # LLM settings
    llm_model: str = "gpt-3.5-turbo"
    llm_temperature: float = 0.0
    llm_max_tokens: int = 512
    llm_system_message: str = "You are a helpful assistant."


class PIIAnonymizationPipeline:
    """
    End-to-end pipeline for PII anonymization and deanonymization.

    This pipeline implements the Anonymize-Deanonymize pattern:
    1. Create a shared Vault
    2. Anonymize the user prompt (replacing PII with placeholders)
    3. Send the anonymized prompt to an LLM
    4. Deanonymize the LLM response (restoring original PII values)

    Example:
        >>> pipeline = PIIAnonymizationPipeline(PipelineConfig(use_faker=True))
        >>> result = pipeline.run(
        ...     "Send an email to John Doe at john@example.com",
        ...     llm_callable=my_llm_function,
        ... )
        >>> print(result.deanonymized_response)
    """

    def __init__(self, config: Optional[PipelineConfig] = None) -> None:
        self._config = config or PipelineConfig()
        self._vault: Optional[Vault] = None
        self._anonymizer: Optional[Anonymize] = None
        self._deanonymizer: Optional[Deanonymize] = None

    def _initialize(self) -> None:
        """Initialize the vault and scanners for a fresh run."""
        self._vault = create_vault()

        self._anonymizer = create_anonymize_scanner(
            self._vault,
            hidden_names=self._config.hidden_names,
            allowed_names=self._config.allowed_names,
            entity_types=self._config.entity_types,
            preamble=self._config.preamble,
            use_faker=self._config.use_faker,
            threshold=self._config.threshold,
            use_onnx=self._config.use_onnx,
            language=self._config.language,
        )

        self._deanonymizer = create_deanonymize_scanner(
            self._vault,
            matching_strategy=self._config.matching_strategy,
        )

    def run(
        self,
        prompt: str,
        *,
        llm_callable=None,
    ) -> PipelineResult:
        """
        Execute the full anonymize-deanonymize pipeline.

        Args:
            prompt: Raw user prompt that may contain PII.
            llm_callable: A callable that takes a string prompt and returns
                a string response. If None, uses the built-in OpenAI client.

        Returns:
            PipelineResult with all intermediate and final outputs.
        """
        logger.info("Starting PII anonymization pipeline")

        # Step 1 & 2 & 3: Initialize vault and scanners
        self._initialize()

        # Step 4: Anonymize the prompt
        anonymized_prompt, is_valid, risk_score = anonymize_text(
            self._anonymizer, prompt
        )
        pii_detected = not is_valid

        logger.info(
            "Anonymization complete (pii_detected=%s, risk_score=%.2f)",
            pii_detected,
            risk_score,
        )

        # Step 5: Send to LLM
        if llm_callable is not None:
            llm_response = llm_callable(anonymized_prompt)
        else:
            from .utils.llm_client import call_llm

            llm_response = call_llm(
                anonymized_prompt,
                model=self._config.llm_model,
                system_message=self._config.llm_system_message,
                temperature=self._config.llm_temperature,
                max_tokens=self._config.llm_max_tokens,
            )

        # Step 6: Deanonymize the output
        deanonymized_response, _, _ = deanonymize_text(
            self._deanonymizer, anonymized_prompt, llm_response
        )

        vault_mappings = self._vault.get()
        logger.info(
            "Pipeline complete (vault_mappings=%d)", len(vault_mappings)
        )

        return PipelineResult(
            original_prompt=prompt,
            anonymized_prompt=anonymized_prompt,
            llm_response=llm_response,
            deanonymized_response=deanonymized_response,
            pii_detected=pii_detected,
            risk_score=risk_score,
            vault_mappings=vault_mappings,
        )
