"""Tests for the Vault initialization module."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.vault.vault import create_vault


def test_create_empty_vault():
    """Create a vault with no pre-existing mappings."""
    vault = create_vault()
    assert vault.get() == []


def test_create_vault_with_mappings():
    """Create a vault with pre-existing mappings."""
    mappings = [
        ("[REDACTED_PERSON_1]", "John Doe"),
        ("[REDACTED_EMAIL_ADDRESS_1]", "john@example.com"),
    ]
    vault = create_vault(existing_mappings=mappings)
    assert len(vault.get()) == 2
    assert vault.placeholder_exists("[REDACTED_PERSON_1]")


def test_vault_append():
    """Verify that appending to the vault works."""
    vault = create_vault()
    vault.append(("[REDACTED_PERSON_1]", "Jane Doe"))
    assert len(vault.get()) == 1
    assert vault.placeholder_exists("[REDACTED_PERSON_1]")


def test_vault_placeholder_not_exists():
    """Verify that non-existent placeholder returns False."""
    vault = create_vault()
    assert not vault.placeholder_exists("[REDACTED_PERSON_99]")
