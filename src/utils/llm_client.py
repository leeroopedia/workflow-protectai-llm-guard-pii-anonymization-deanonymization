"""
LLM client wrapper for sending anonymized prompts.

This module provides a thin wrapper around the OpenAI API for sending
anonymized prompts to an LLM. It can be replaced with any LLM provider
(Azure OpenAI, AWS Bedrock, Google Gemini, etc.).
"""

import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


def call_llm(
    prompt: str,
    *,
    model: str = "gpt-3.5-turbo",
    system_message: str = "You are a helpful assistant.",
    temperature: float = 0.0,
    max_tokens: int = 512,
    api_key: Optional[str] = None,
) -> str:
    """
    Send an anonymized prompt to an LLM and return the response.

    Args:
        prompt: The anonymized prompt (containing placeholders, not real PII).
        model: The LLM model to use.
        system_message: System message for the chat completion.
        temperature: Sampling temperature (0.0 = deterministic).
        max_tokens: Maximum tokens in the response.
        api_key: OpenAI API key. If None, reads from OPENAI_API_KEY env var.

    Returns:
        The LLM response text.

    Raises:
        ValueError: If no API key is provided or found in environment.
        RuntimeError: If the LLM API call fails.

    Example:
        >>> response = call_llm(
        ...     "Write an email to [REDACTED_PERSON_1] at [REDACTED_EMAIL_ADDRESS_1]",
        ...     model="gpt-3.5-turbo",
        ... )
    """
    resolved_api_key = api_key or os.environ.get("OPENAI_API_KEY")
    if not resolved_api_key:
        raise ValueError(
            "No API key provided. Set OPENAI_API_KEY environment variable "
            "or pass api_key parameter."
        )

    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError(
            "The 'openai' package is required for LLM calls. "
            "Install it with: pip install openai"
        )

    client = OpenAI(api_key=resolved_api_key)
    logger.info("Sending anonymized prompt to %s (%d chars)", model, len(prompt))

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception as e:
        raise RuntimeError(f"LLM API call failed: {e}") from e

    response_text = response.choices[0].message.content
    logger.info("Received LLM response (%d chars)", len(response_text))
    return response_text
