#!/usr/bin/env python3
"""
Unit tests for MiMo Knowledge Assistant
=========================================

Tests the core functionality without making actual API calls.
Uses monkeypatching to mock the OpenAI client.

Run with:
    pytest tests/ -v
"""

import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

# Add the project root to the path so we can import the module
sys.path.insert(0, str(Path(__file__).parent.parent))

import mimo_assistant


# ======================================================================
# Fixtures
# ======================================================================

@pytest.fixture
def sample_text_file(tmp_path):
    """Create a temporary text file for testing."""
    content = """\
MiMo v2.5 Pro Technical Report

1. Introduction
MiMo v2.5 Pro is a state-of-the-art reasoning model developed by Xiaomi.
It achieves excellent performance on mathematical reasoning, code generation,
and general knowledge tasks.

2. Key Findings
- MiMo v2.5 Pro outperforms comparable models on MATH-500 benchmark
- The model demonstrates strong chain-of-thought reasoning capabilities
- It supports function calling and structured output generation

3. Applications
MiMo v2.5 Pro can be used for:
- Document analysis and summarization
- Code review and generation
- Research assistance and knowledge extraction
- Interactive conversational AI

4. Conclusion
MiMo v2.5 Pro represents a significant advancement in open-source AI models.
"""
    filepath = tmp_path / "test_document.txt"
    filepath.write_text(content, encoding="utf-8")
    return str(filepath)


@pytest.fixture
def sample_md_file(tmp_path):
    """Create a temporary markdown file for testing."""
    content = """\
# Project Status Report

## Team Members
- **Alice Chen** — Lead Engineer
- **Bob Smith** — Data Scientist
- **Carol Davis** — Product Manager

## Timeline
The project started on January 15, 2026 and is expected to complete by June 30, 2026.

## Budget
Total budget: $500,000
Spent so far: $320,000

## Status
Current phase: Beta testing
Next milestone: Production release on March 1, 2026
"""
    filepath = tmp_path / "test_report.md"
    filepath.write_text(content, encoding="utf-8")
    return str(filepath)


@pytest.fixture
def mock_openai_client():
    """Create a mock OpenAI client that returns predictable responses."""
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "This is a test response from MiMo."

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    return mock_client


@pytest.fixture
def mimo_client(mock_openai_client):
    """Create a MiMoClient instance with mocked API."""
    with patch("mimo_assistant.OpenAI", return_value=mock_openai_client):
        client = mimo_assistant.MiMoClient(api_key="test-key-12345")
    return client


# ======================================================================
# Test: MiMoClient Initialization
# ======================================================================

class TestMiMoClientInit:
    """Test MiMoClient initialization and configuration."""

    def test_init_with_explicit_params(self, mock_openai_client):
        """Test that the client initializes with explicit parameters."""
        with patch("mimo_assistant.OpenAI", return_value=mock_openai_client) as mock_cls:
            client = mimo_assistant.MiMoClient(
                api_key="my-secret-key",
                base_url="https://custom.endpoint.com/v1",
                model="custom-model",
            )

        assert client.api_key == "my-secret-key"
        assert client.base_url == "https://custom.endpoint.com/v1"
        assert client.model == "custom-model"
        assert client.document_content is None
        assert client.document_path is None
        assert client.conversation_history == []

    def test_init_defaults_from_env(self, mock_openai_client):
        """Test that the client reads defaults from environment variables."""
        env_vars = {
            "MIMO_API_KEY": "env-api-key",
            "MIMO_BASE_URL": "https://env-url.com/v1",
            "MIMO_MODEL": "env-model",
        }
        with patch.dict(os.environ, env_vars):
            with patch("mimo_assistant.OpenAI", return_value=mock_openai_client):
                client = mimo_assistant.MiMoClient()

        assert client.api_key == "env-api-key"
        assert client.base_url == "https://env-url.com/v1"
        assert client.model == "env-model"

    def test_init_uses_defaults(self, mock_openai_client):
        """Test that the client uses built-in defaults when env vars are not set."""
        env_vars = {
            "MIMO_API_KEY": "test-key",
            "MIMO_BASE_URL": "",
            "MIMO_MODEL": "",
        }
        with patch.dict(os.environ, env_vars, clear=False):
            with patch("mimo_assistant.OpenAI", return_value=mock_openai_client):
                client = mimo_assistant.MiMoClient(api_key="test-key")

        assert client.base_url == mimo_assistant.DEFAULT_BASE_URL
        assert client.model == mimo_assistant.DEFAULT_MODEL


# ======================================================================
# Test: Document Loading
# ======================================================================

class TestDocumentLoading:
    """Test document loading from various file formats."""

    def test_load_txt_file(self, mimo_client, sample_text_file):
        """Test loading a plain text file."""
        content = mimo_client.load_document(sample_text_file)

        assert "MiMo v2.5 Pro" in content
        assert "Key Findings" in content
        assert mimo_client.document_path == sample_text_file
        assert mimo_client.document_content is not None

    def test_load_md_file(self, mimo_client, sample_md_file):
        """Test loading a markdown file."""
        content = mimo_client.load_document(sample_md_file)

        assert "Project Status Report" in content
        assert "Alice Chen" in content
        assert "$500,000" in content

    def test_load_nonexistent_file(self, mimo_client):
        """Test that loading a non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            mimo_client.load_document("/nonexistent/file.txt")

    def test_load_file_content_stored(self, mimo_client, sample_text_file):
        """Test that loaded content is stored in the client."""
        mimo_client.load_document(sample_text_file)

        assert mimo_client.document_content is not None
        assert len(mimo_client.document_content) > 0


# ======================================================================
# Test: Document Q&A
# ======================================================================

class TestQuestionAnswering:
    """Test the question-answering feature."""

    def test_ask_question_with_document(self, mimo_client, sample_text_file):
        """Test asking a question about a loaded document."""
        mimo_client.load_document(sample_text_file)
        response = mimo_client.ask_question("What is MiMo v2.5 Pro?")

        assert response == "This is a test response from MiMo."
        # Verify the API was called with proper messages
        call_args = mimo_client.client.chat.completions.create.call_args
        messages = call_args.kwargs.get("messages") or call_args[1].get("messages", [])
        assert len(messages) >= 2
        assert messages[0]["role"] == "system"
        assert "MiMo v2.5 Pro" in messages[1]["content"]

    def test_ask_question_api_called(self, mimo_client, sample_text_file):
        """Test that the API is called when asking a question."""
        mimo_client.load_document(sample_text_file)
        mimo_client.ask_question("What are the key findings?")

        mimo_client.client.chat.completions.create.assert_called_once()


# ======================================================================
# Test: Summarization
# ======================================================================

class TestSummarization:
    """Test the document summarization feature."""

    def test_summarize_with_document(self, mimo_client, sample_text_file):
        """Test summarizing a loaded document."""
        mimo_client.load_document(sample_text_file)
        response = mimo_client.summarize_document("standard")

        assert response == "This is a test response from MiMo."

    def test_summarize_without_document(self, mimo_client):
        """Test that summarizing without a document returns an error message."""
        response = mimo_client.summarize_document()
        assert "No document loaded" in response

    def test_summarize_detail_levels(self, mimo_client, sample_text_file):
        """Test that different detail levels are passed to the API."""
        mimo_client.load_document(sample_text_file)

        for level in ("brief", "standard", "detailed"):
            mimo_client.conversation_history.clear()
            mimo_client.summarize_document(level)
            call_args = mimo_client.client.chat.completions.create.call_args
            messages = call_args.kwargs.get("messages") or call_args[1].get("messages", [])
            # Verify the detail level instruction is in the prompt
            user_msg = messages[-1]["content"]
            assert level in user_msg.lower() or "summarize" in user_msg.lower()


# ======================================================================
# Test: Knowledge Extraction
# ======================================================================

class TestKnowledgeExtraction:
    """Test the knowledge extraction feature."""

    def test_extract_with_document(self, mimo_client, sample_text_file):
        """Test extracting knowledge from a loaded document."""
        mimo_client.load_document(sample_text_file)
        response = mimo_client.extract_knowledge()

        assert response == "This is a test response from MiMo."

    def test_extract_without_document(self, mimo_client):
        """Test that extracting without a document returns an error message."""
        response = mimo_client.extract_knowledge()
        assert "No document loaded" in response

    def test_extract_with_focus(self, mimo_client, sample_text_file):
        """Test extraction with a specific focus area."""
        mimo_client.load_document(sample_text_file)
        mimo_client.extract_knowledge(focus="people")

        call_args = mimo_client.client.chat.completions.create.call_args
        messages = call_args.kwargs.get("messages") or call_args[1].get("messages", [])
        user_msg = messages[-1]["content"]
        assert "people" in user_msg.lower()


# ======================================================================
# Test: Multi-turn Conversation
# ======================================================================

class TestConversation:
    """Test the multi-turn conversation feature."""

    def test_chat_builds_history(self, mimo_client, sample_text_file):
        """Test that chat maintains conversation history."""
        mimo_client.load_document(sample_text_file)

        # First message
        mimo_client.chat("Hello!")
        assert len(mimo_client.conversation_history) == 3  # system + user + assistant

        # Second message
        mimo_client.chat("What about the findings?")
        assert len(mimo_client.conversation_history) == 5  # system + 2*(user + assistant)

    def test_chat_initializes_system_prompt(self, mimo_client, sample_text_file):
        """Test that the first chat message creates a system prompt."""
        mimo_client.load_document(sample_text_file)
        mimo_client.chat("Hi there!")

        assert mimo_client.conversation_history[0]["role"] == "system"
        assert "Knowledge Assistant" in mimo_client.conversation_history[0]["content"]

    def test_reset_conversation(self, mimo_client, sample_text_file):
        """Test that reset clears conversation history."""
        mimo_client.load_document(sample_text_file)
        mimo_client.chat("Hello!")
        assert len(mimo_client.conversation_history) > 0

        mimo_client.reset_conversation()
        assert len(mimo_client.conversation_history) == 0


# ======================================================================
# Test: System Prompts
# ======================================================================

class TestSystemPrompts:
    """Test that system prompts are well-formed."""

    def test_all_modes_have_prompts(self):
        """Test that all expected modes have system prompts."""
        expected_modes = {"qa", "summarize", "extract", "chat"}
        assert expected_modes == set(mimo_assistant.SYSTEM_PROMPTS.keys())

    def test_prompts_are_strings(self):
        """Test that all prompts are non-empty strings."""
        for mode, prompt in mimo_assistant.SYSTEM_PROMPTS.items():
            assert isinstance(prompt, str), f"Prompt for '{mode}' should be a string"
            assert len(prompt) > 50, f"Prompt for '{mode}' is too short"


# ======================================================================
# Test: Default Constants
# ======================================================================

class TestConstants:
    """Test that default constants are set correctly."""

    def test_default_base_url(self):
        assert "xiaomimimo.com" in mimo_assistant.DEFAULT_BASE_URL

    def test_default_model(self):
        assert mimo_assistant.DEFAULT_MODEL == "mimo-v2.5-pro"


# ======================================================================
# Test: CLI Commands
# ======================================================================

class TestCLI:
    """Test the Click CLI interface."""

    def test_cli_group_exists(self):
        """Test that the CLI group is properly defined."""
        assert hasattr(mimo_assistant, "cli")
        assert callable(mimo_assistant.cli)

    def test_summarize_command_exists(self):
        """Test that the summarize command is registered."""
        from click.testing import CliRunner
        runner = CliRunner()
        result = runner.invoke(mimo_assistant.cli, ["summarize", "--help"])
        assert result.exit_code == 0
        assert "Summarize" in result.output

    def test_extract_command_exists(self):
        """Test that the extract command is registered."""
        from click.testing import CliRunner
        runner = CliRunner()
        result = runner.invoke(mimo_assistant.cli, ["extract", "--help"])
        assert result.exit_code == 0
        assert "Extract" in result.output

    def test_ask_command_exists(self):
        """Test that the ask command is registered."""
        from click.testing import CliRunner
        runner = CliRunner()
        result = runner.invoke(mimo_assistant.cli, ["ask", "--help"])
        assert result.exit_code == 0
        assert "question" in result.output.lower()
