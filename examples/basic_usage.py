#!/usr/bin/env python3
"""
Basic example: PII Anonymization & Deanonymization with LLM Guard.

This example demonstrates the core workflow:
  1. Create a shared Vault
  2. Configure Anonymize and Deanonymize scanners
  3. Anonymize a prompt containing PII
  4. Send the safe prompt to an LLM
  5. Deanonymize the LLM response to restore original values

Requirements:
    pip install llm-guard openai
    export OPENAI_API_KEY="your-api-key"
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.anonymization.scanner import anonymize_text, create_anonymize_scanner
from src.deanonymization.scanner import create_deanonymize_scanner, deanonymize_text
from src.vault.vault import create_vault
from src.utils.logging_config import setup_logging

setup_logging("INFO")


def main():
    # --- Step 1: Initialize the Vault ---
    # The Vault stores mappings between placeholders and original PII values.
    vault = create_vault()

    # --- Step 2: Configure the Anonymize scanner ---
    anonymize_scanner = create_anonymize_scanner(
        vault,
        use_faker=False,   # Use [REDACTED_*] placeholders
        threshold=0.5,     # Detection confidence threshold
    )

    # --- Step 3: Configure the Deanonymize scanner ---
    deanonymize_scanner = create_deanonymize_scanner(
        vault,
        matching_strategy="exact",  # How to find placeholders in LLM output
    )

    # --- Step 4: Anonymize the prompt ---
    prompt = (
        "Make an SQL insert statement to add a new user to our database. "
        "Name is John Doe. Email is test@test.com but also possible to "
        "contact him with hello@test.com email. Phone number is 555-123-4567 "
        "and the IP address is 192.168.1.100. "
        "And credit card number is 4567-8901-2345-6789. "
        "He works in Test LLC."
    )

    print("=== Original Prompt ===")
    print(prompt)
    print()

    sanitized_prompt, is_valid, risk_score = anonymize_text(
        anonymize_scanner, prompt
    )

    print("=== Anonymized Prompt ===")
    print(sanitized_prompt)
    print(f"\nPII Detected: {not is_valid} | Risk Score: {risk_score}")
    print()

    # Show vault mappings
    print("=== Vault Mappings ===")
    for placeholder, original in vault.get():
        print(f"  {placeholder} -> {original}")
    print()

    # --- Step 5: Send to LLM (mocked here) ---
    # In production, replace this with an actual LLM call:
    #   from src.utils.llm_client import call_llm
    #   llm_response = call_llm(sanitized_prompt)
    llm_response = (
        f"Here is the SQL insert statement:\n\n"
        f"INSERT INTO users (name, email, phone, ip_address, credit_card, company)\n"
        f"VALUES ("
    )
    # Simulate the LLM echoing back placeholders from the anonymized prompt
    vault_items = vault.get()
    if vault_items:
        # Build a mock response using the placeholders the LLM would see
        llm_response = (
            "Here is the SQL INSERT statement for the new user:\n\n"
            "INSERT INTO users (name, email, alt_email, phone, ip_address, credit_card, company)\n"
            "VALUES ('{name}', '{email}', '{alt_email}', '{phone}', '{ip}', '{cc}', 'Test LLC');"
        ).format(
            name=next((p for p, _ in vault_items if "PERSON" in p), "?"),
            email=next((p for p, _ in vault_items if "EMAIL" in p), "?"),
            alt_email=next((p for p, _ in vault_items if "EMAIL" in p and "_2" in p), next((p for p, _ in vault_items if "EMAIL" in p), "?")),
            phone=next((p for p, _ in vault_items if "PHONE" in p), "?"),
            ip=next((p for p, _ in vault_items if "IP" in p), "?"),
            cc=next((p for p, _ in vault_items if "CREDIT" in p), "?"),
        )

    print("=== LLM Response (with placeholders) ===")
    print(llm_response)
    print()

    # --- Step 6: Deanonymize the output ---
    deanonymized_response, _, _ = deanonymize_text(
        deanonymize_scanner, sanitized_prompt, llm_response
    )

    print("=== Deanonymized Response (original PII restored) ===")
    print(deanonymized_response)
    print()


if __name__ == "__main__":
    main()
