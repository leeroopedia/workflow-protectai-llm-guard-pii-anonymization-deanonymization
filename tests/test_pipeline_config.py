"""Tests for the pipeline configuration."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline import PipelineConfig


def test_default_config():
    """Verify default config values."""
    config = PipelineConfig()
    assert config.use_faker is False
    assert config.threshold == 0.5
    assert config.use_onnx is False
    assert config.language == "en"
    assert config.matching_strategy == "exact"
    assert config.llm_model == "gpt-3.5-turbo"
    assert config.llm_temperature == 0.0
    assert config.llm_max_tokens == 512


def test_custom_config():
    """Verify custom config values are set correctly."""
    config = PipelineConfig(
        use_faker=True,
        threshold=0.7,
        matching_strategy="combined_exact_fuzzy",
        llm_model="gpt-4",
    )
    assert config.use_faker is True
    assert config.threshold == 0.7
    assert config.matching_strategy == "combined_exact_fuzzy"
    assert config.llm_model == "gpt-4"
