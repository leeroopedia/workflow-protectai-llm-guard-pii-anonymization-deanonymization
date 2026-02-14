# PII Anonymization & Deanonymization with LLM Guard

> Protect personally identifiable information in LLM interactions by automatically anonymizing PII before the model sees it and restoring it in the response.

## Overview

### What is this?

This workflow implements the **Anonymize-Deanonymize pattern** for LLM applications. It detects sensitive information (names, emails, phone numbers, credit cards, etc.) in user prompts, replaces them with safe placeholders, sends the sanitized prompt to an LLM, and then restores the original values in the model's response. The LLM never sees the real PII.

### Why use this?

When you send user data to an LLM API, you risk exposing personally identifiable information to the model provider. This is a compliance concern under GDPR, HIPAA, and CCPA, and a data security risk in general. Without this workflow, you would need to manually redact sensitive data before every LLM call and manually restore it afterward -- an error-prone and tedious process.

### When to use this?

Use this workflow when your LLM application processes text that may contain personal or sensitive data and you want to prevent that data from being sent to a third-party LLM provider.

**Example use cases:**
- Customer support chatbots that handle messages containing names, emails, and account numbers
- Document summarization pipelines processing contracts or medical records
- SQL generation from natural language that references real user data
- Any application subject to GDPR, HIPAA, or CCPA data protection requirements

---

## Quick Start

### Prerequisites

- Python 3.10+
- An OpenAI API key (optional -- only needed for the LLM call step)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-protectai-llm-guard-pii-anonymization-deanonymization.git
cd workflow-protectai-llm-guard-pii-anonymization-deanonymization
pip install -r requirements.txt
```

### Basic Usage

```bash
# Anonymize a prompt and see the results (no LLM call)
python scripts/anonymize_only.py \
  --prompt "Send email to John Doe at john@example.com, phone 555-123-4567"

# Run the full pipeline with a mock LLM (no API key needed)
python scripts/run_pipeline.py \
  --prompt "Contact Jane Smith at jane@company.com about order #12345" \
  --no-llm

# Run with a real LLM (requires OPENAI_API_KEY)
export OPENAI_API_KEY="your-key-here"
python scripts/run_pipeline.py \
  --prompt "Write an email to John Doe at john@example.com"
```

---

## Project Structure

```
workflow-protectai-llm-guard-pii-anonymization-deanonymization/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Pipeline configuration (thresholds, strategies, LLM settings)
├── src/
│   ├── __init__.py
│   ├── pipeline.py               # High-level pipeline orchestrator
│   ├── vault/
│   │   ├── __init__.py
│   │   └── vault.py              # Vault initialization (Step 1)
│   ├── anonymization/
│   │   ├── __init__.py
│   │   └── scanner.py            # Anonymize scanner setup & execution (Steps 2 & 4)
│   ├── deanonymization/
│   │   ├── __init__.py
│   │   └── scanner.py            # Deanonymize scanner setup & execution (Steps 3 & 6)
│   └── utils/
│       ├── __init__.py
│       ├── llm_client.py         # OpenAI LLM client wrapper (Step 5)
│       └── logging_config.py     # Logging setup
├── scripts/
│   ├── run_pipeline.py           # Full pipeline entry point
│   └── anonymize_only.py         # Anonymization-only entry point
├── examples/
│   ├── basic_usage.py            # Step-by-step example
│   └── pipeline_usage.py         # High-level pipeline API example
└── tests/
    ├── __init__.py
    ├── test_vault.py
    └── test_pipeline_config.py
```

**Why this structure?** This is a data processing pipeline that transforms text at two boundaries (input to LLM and output from LLM). The structure separates the two core concerns -- anonymization and deanonymization -- into their own modules, with a shared vault connecting them. The `pipeline.py` orchestrator ties everything together, while `scripts/` provides CLI entry points.

---

## Configuration

All settings are in `config/default.yaml`. Copy and modify for your use case.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `anonymization.use_faker` | Use realistic fake data instead of `[REDACTED_*]` placeholders | `false` |
| `anonymization.threshold` | Minimum NER confidence score for detection (0.0-1.0) | `0.5` |
| `anonymization.use_onnx` | Use ONNX runtime for faster inference | `false` |
| `anonymization.language` | Detection language (`en` or `zh`) | `en` |
| `anonymization.entity_types` | PII types to detect (empty = all defaults) | `[]` |
| `anonymization.hidden_names` | Custom names to always anonymize | `[]` |
| `anonymization.allowed_names` | Names to skip (e.g., public figures) | `[]` |
| `deanonymization.matching_strategy` | How to find placeholders: `exact`, `case_insensitive`, `fuzzy`, `combined_exact_fuzzy` | `exact` |
| `llm.model` | LLM model name | `gpt-3.5-turbo` |
| `llm.temperature` | Sampling temperature | `0.0` |
| `llm.max_tokens` | Max response tokens | `512` |

### Supported PII Entity Types

The Anonymize scanner detects these entity types by default:

| Entity Type | Example |
|-------------|---------|
| `PERSON` | John Doe |
| `EMAIL_ADDRESS` | user@example.com |
| `PHONE_NUMBER` | 555-123-4567 |
| `CREDIT_CARD` | 4567-8901-2345-6789 |
| `US_SSN` | 123-45-6789 |
| `IP_ADDRESS` | 192.168.1.100 |
| `IBAN_CODE` | DE89 3704 0044 0532 0130 00 |
| `CRYPTO` | 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa |
| `UUID` | 550e8400-e29b-41d4-a716-446655440000 |

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows six steps:

**Step 1 -- Initialize the Vault:** Create an in-memory store that maps placeholders to original PII values. One Vault instance is shared between the Anonymize and Deanonymize scanners.

**Step 2 -- Configure the Anonymize Scanner:** Set up entity detection with NER models, regex patterns, and the Presidio framework. Choose between `[REDACTED_*]` placeholders or realistic faker data.

**Step 3 -- Configure the Deanonymize Scanner:** Set up the output scanner with the same Vault. Choose a matching strategy based on how much the LLM may modify placeholder text.

**Step 4 -- Anonymize the Prompt:** Run the scanner on the user's prompt. PII is detected, replaced, and stored in the Vault. The anonymized prompt is safe to send to any LLM.

**Step 5 -- Send to the LLM:** Pass the anonymized prompt to your LLM provider. The model processes the prompt without ever seeing real PII.

**Step 6 -- Deanonymize the Output:** The Deanonymize scanner finds placeholders in the LLM response and restores the original values from the Vault.

### Matching Strategies

Choose a deanonymization matching strategy based on your LLM's behavior:

| Strategy | When to use |
|----------|-------------|
| `exact` | LLM preserves placeholders exactly (default, fastest) |
| `case_insensitive` | LLM may change capitalization of placeholders |
| `fuzzy` | LLM may slightly modify placeholder text |
| `combined_exact_fuzzy` | Most robust -- tries exact first, then fuzzy |

### Using as a Python Library

```python
from src.pipeline import PIIAnonymizationPipeline, PipelineConfig

config = PipelineConfig(use_faker=True, matching_strategy="combined_exact_fuzzy")
pipeline = PIIAnonymizationPipeline(config)

result = pipeline.run(
    "Contact John Doe at john@example.com",
    llm_callable=my_custom_llm_function,  # or omit to use OpenAI
)

print(result.deanonymized_response)
print(result.vault_mappings)
```

### CLI Options

```bash
# Full pipeline
python scripts/run_pipeline.py --help

# Key flags:
#   --prompt TEXT           Inline prompt text
#   --prompt-file PATH     Read prompt from file
#   --config PATH          Config YAML (default: config/default.yaml)
#   --no-llm               Skip the LLM call (test anonymization only)
#   --output-json           Output results as JSON
#   --log-level LEVEL      DEBUG, INFO, WARNING, ERROR

# Anonymize-only
python scripts/anonymize_only.py --help

# Key flags:
#   --prompt TEXT           Inline prompt text
#   --use-faker             Use realistic fake data
#   --threshold FLOAT       Detection threshold (default: 0.5)
#   --use-onnx              Use ONNX runtime
#   --language {en,zh}      Detection language
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project uses type hints throughout. Format with:

```bash
black src/ scripts/ tests/
```

---

## References

- [LLM Guard](https://github.com/protectai/llm-guard) -- The underlying framework for input/output scanning
- [LLM Guard Documentation](https://llm-guard.com) -- Full API reference and scanner documentation
- [Presidio](https://github.com/microsoft/presidio) -- Microsoft's PII detection engine used by the Anonymize scanner

---

## License

This project follows the licensing terms of [LLM Guard](https://github.com/protectai/llm-guard).
