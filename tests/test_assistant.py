"""Unit tests for MiMo Knowledge Assistant."""
import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mimo_assistant import read_file_content, count_tokens_approx


class TestReadFileContent:
    """Test file reading functionality."""

    def test_read_txt_file(self, tmp_path):
        """Test reading a plain text file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("Hello, World!")
        result = read_file_content(str(test_file))
        assert result == "Hello, World!"

    def test_read_md_file(self, tmp_path):
        """Test reading a markdown file."""
        test_file = tmp_path / "test.md"
        test_file.write_text("# Title\n\nContent here.")
        result = read_file_content(str(test_file))
        assert "# Title" in result

    def test_read_nonexistent_file(self, tmp_path):
        """Test reading a file that doesn't exist."""
        with pytest.raises(SystemExit):
            read_file_content(str(tmp_path / "nonexistent.txt"))

    def test_read_empty_file(self, tmp_path):
        """Test reading an empty file."""
        test_file = tmp_path / "empty.txt"
        test_file.write_text("")
        result = read_file_content(str(test_file))
        assert result == ""


class TestTokenCount:
    """Test token counting approximation."""

    def test_short_text(self):
        """Test token count for short text."""
        assert count_tokens_approx("hello") == 1

    def test_long_text(self):
        """Test token count for longer text."""
        text = "a" * 400
        assert count_tokens_approx(text) == 100

    def test_empty_text(self):
        """Test token count for empty text."""
        assert count_tokens_approx("") == 0


class TestCLI:
    """Test CLI commands."""

    def test_cli_help(self):
        """Test CLI help output."""
        from click.testing import CliRunner
        from mimo_assistant import cli
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "MiMo Knowledge Assistant" in result.output

    def test_ask_help(self):
        """Test ask command help."""
        from click.testing import CliRunner
        from mimo_assistant import cli
        runner = CliRunner()
        result = runner.invoke(cli, ["ask", "--help"])
        assert result.exit_code == 0
        assert "question" in result.output.lower()

    def test_summarize_help(self):
        """Test summarize command help."""
        from click.testing import CliRunner
        from mimo_assistant import cli
        runner = CliRunner()
        result = runner.invoke(cli, ["summarize", "--help"])
        assert result.exit_code == 0
        assert "style" in result.output.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
