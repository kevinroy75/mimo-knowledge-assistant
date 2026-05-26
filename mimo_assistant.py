#!/usr/bin/env python3
"""
MiMo Knowledge Assistant — AI-Powered Document Analysis & Knowledge Extraction
==============================================================================

A CLI tool powered by Xiaomi MiMo v2.5 Pro that provides:
  • Document Q&A — Ask questions about PDF, TXT, and Markdown files
  • Research Summarization — Condense long documents into key points
  • Knowledge Extraction — Extract entities, facts, and relationships
  • Multi-turn Conversation — Maintain context across questions

Uses the OpenAI-compatible API endpoint provided by Xiaomi MiMo.

Author: kevinroy75
License: MIT
"""

import os
import sys
import json
import textwrap
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text
from rich import box

# ---------------------------------------------------------------------------
# Attempt to import optional dependencies; degrade gracefully
# ---------------------------------------------------------------------------
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import pypdf2
    HAS_PYPDF2 = True
except ImportError:
    try:
        import PyPDF2 as pypdf2
        HAS_PYPDF2 = True
    except ImportError:
        HAS_PYPDF2 = False

try:
    import tiktoken
    HAS_TIKTOKEN = True
except ImportError:
    HAS_TIKTOKEN = False

# ---------------------------------------------------------------------------
# Rich console for pretty output
# ---------------------------------------------------------------------------
console = Console()

# ---------------------------------------------------------------------------
# Default configuration
# ---------------------------------------------------------------------------
DEFAULT_BASE_URL = "https://token-plan-sgp.xiaomimimo.com/v1"
DEFAULT_MODEL = "mimo-v2.5-pro"

# ---------------------------------------------------------------------------
# System prompts for each mode
# ---------------------------------------------------------------------------
SYSTEM_PROMPTS = {
    "qa": textwrap.dedent("""\
        You are MiMo Knowledge Assistant, an expert document analyst. 
        You carefully read the provided document and answer questions with precision.
        Always cite specific parts of the document when answering.
        If the answer is not in the document, say so clearly.
        Provide thorough, well-structured answers."""),

    "summarize": textwrap.dedent("""\
        You are MiMo Knowledge Assistant, a research summarization expert.
        Given a document, produce a structured summary with:
        1. **Overview** — 2-3 sentence executive summary
        2. **Key Points** — Bullet list of the most important findings/arguments
        3. **Details** — Important supporting details and data
        4. **Conclusions** — Main takeaways and implications
        Be concise but thorough. Preserve critical information and nuance."""),

    "extract": textwrap.dedent("""\
        You are MiMo Knowledge Assistant, a knowledge extraction specialist.
        Given a document, extract and organize:
        1. **Entities** — People, organizations, locations, dates, technologies mentioned
        2. **Key Facts** — Important statements, claims, or data points
        3. **Relationships** — Connections between entities (who did what, what affects what)
        4. **Topics** — Main themes and subject areas covered
        5. **Action Items** — Any tasks, recommendations, or next steps mentioned
        Format clearly with headers and bullet points."""),

    "chat": textwrap.dedent("""\
        You are MiMo Knowledge Assistant, a helpful AI research companion.
        You have access to a document that the user has loaded.
        Answer questions, discuss ideas, and help the user understand the material.
        Be conversational but precise. Reference the document when relevant."""),
}


class MiMoClient:
    """Client wrapper for the MiMo v2.5 Pro API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        # Load from environment if not provided directly
        self.api_key = api_key or os.getenv("MIMO_API_KEY", "")
        self.base_url = base_url or os.getenv("MIMO_BASE_URL", DEFAULT_BASE_URL)
        self.model = model or os.getenv("MIMO_MODEL", DEFAULT_MODEL)

        if not self.api_key:
            console.print(
                "[bold red]Error:[/] No API key provided. "
                "Set MIMO_API_KEY in your environment or .env file."
            )
            sys.exit(1)

        if not HAS_OPENAI:
            console.print(
                "[bold red]Error:[/] openai package not installed. "
                "Run: pip install openai"
            )
            sys.exit(1)

        # Initialize the OpenAI-compatible client
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

        # Conversation history for multi-turn chat
        self.conversation_history: list[dict[str, str]] = []

        # Currently loaded document content
        self.document_content: Optional[str] = None
        self.document_path: Optional[str] = None

    # ------------------------------------------------------------------
    # Document loading
    # ------------------------------------------------------------------
    def load_document(self, filepath: str) -> str:
        """Load a document from the given file path.

        Supports: .txt, .md, .pdf
        Returns the extracted text content.
        """
        path = Path(filepath).expanduser().resolve()

        if not path.exists():
            raise FileNotFoundError(f"Document not found: {filepath}")

        suffix = path.suffix.lower()
        content = ""

        if suffix == ".pdf":
            content = self._read_pdf(path)
        elif suffix in (".txt", ".md", ".markdown", ".rst"):
            content = path.read_text(encoding="utf-8", errors="replace")
        else:
            # Attempt to read as plain text
            content = path.read_text(encoding="utf-8", errors="replace")

        self.document_content = content
        self.document_path = str(path)

        # Truncate if too large (keep under ~120k tokens rough estimate)
        # 1 token ≈ 4 chars for English text
        max_chars = 480_000  # ~120k tokens
        if len(content) > max_chars:
            console.print(
                f"[yellow]Warning:[/] Document is very large ({len(content):,} chars). "
                f"Truncating to {max_chars:,} chars for processing."
            )
            content = content[:max_chars]

        return content

    def _read_pdf(self, path: Path) -> str:
        """Extract text from a PDF file using PyPDF2."""
        if not HAS_PYPDF2:
            raise ImportError(
                "PyPDF2 is required for PDF support. Install with: pip install PyPDF2"
            )

        text_parts = []
        try:
            with open(path, "rb") as f:
                reader = pypdf2.PdfReader(f)
                for i, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Page {i + 1} ---\n{page_text}")
        except Exception as e:
            raise RuntimeError(f"Failed to read PDF: {e}") from e

        return "\n\n".join(text_parts)

    # ------------------------------------------------------------------
    # API communication
    # ------------------------------------------------------------------
    def _call_api(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """Send a chat completion request to MiMo v2.5 Pro.

        Args:
            messages: The message list (system + user + assistant turns).
            temperature: Sampling temperature (lower = more focused).
            max_tokens: Maximum response tokens.

        Returns:
            The assistant's response text.
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            console.print(f"[bold red]API Error:[/] {e}")
            return f"Error communicating with MiMo API: {e}"

    def _build_context_prefix(self) -> str:
        """Build a prefix string containing the loaded document content."""
        if not self.document_content:
            return ""
        return (
            f"\n\n--- DOCUMENT: {self.document_path} ---\n"
            f"{self.document_content}\n"
            f"--- END DOCUMENT ---\n\n"
        )

    # ------------------------------------------------------------------
    # Feature: Q&A
    # ------------------------------------------------------------------
    def ask_question(self, question: str) -> str:
        """Answer a question about the loaded document.

        Args:
            question: The user's question about the document.

        Returns:
            The assistant's answer as a string.
        """
        context = self._build_context_prefix()

        messages = [
            {"role": "system", "content": SYSTEM_PROMPTS["qa"]},
            {
                "role": "user",
                "content": f"Here is the document for reference:\n{context}\n\nQuestion: {question}",
            },
        ]

        return self._call_api(messages, temperature=0.2)

    # ------------------------------------------------------------------
    # Feature: Summarization
    # ------------------------------------------------------------------
    def summarize_document(self, detail_level: str = "standard") -> str:
        """Summarize the loaded document.

        Args:
            detail_level: 'brief', 'standard', or 'detailed'.

        Returns:
            The summary as a string.
        """
        if not self.document_content:
            return "No document loaded. Use 'load <filepath>' first."

        context = self._build_context_prefix()

        length_instruction = {
            "brief": "Keep it very concise — 3-5 key bullet points only.",
            "standard": "Provide a balanced summary with key points and supporting details.",
            "detailed": "Provide a comprehensive summary with extensive detail and nuance.",
        }.get(detail_level, "Provide a balanced summary.")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPTS["summarize"]},
            {
                "role": "user",
                "content": (
                    f"{context}\n\n"
                    f"Please summarize this document. {length_instruction}"
                ),
            },
        ]

        return self._call_api(messages, temperature=0.3, max_tokens=4096)

    # ------------------------------------------------------------------
    # Feature: Knowledge Extraction
    # ------------------------------------------------------------------
    def extract_knowledge(self, focus: Optional[str] = None) -> str:
        """Extract structured knowledge from the loaded document.

        Args:
            focus: Optional focus area (e.g., 'people', 'dates', 'technology').

        Returns:
            Extracted knowledge as formatted text.
        """
        if not self.document_content:
            return "No document loaded. Use 'load <filepath>' first."

        context = self._build_context_prefix()

        focus_instruction = ""
        if focus:
            focus_instruction = f"\nPay special attention to: {focus}"

        messages = [
            {"role": "system", "content": SYSTEM_PROMPTS["extract"]},
            {
                "role": "user",
                "content": (
                    f"{context}\n\n"
                    f"Extract all knowledge from this document.{focus_instruction}"
                ),
            },
        ]

        return self._call_api(messages, temperature=0.2, max_tokens=4096)

    # ------------------------------------------------------------------
    # Feature: Multi-turn conversation
    # ------------------------------------------------------------------
    def chat(self, user_message: str) -> str:
        """Continue a multi-turn conversation about the loaded document.

        Maintains conversation history for context across turns.

        Args:
            user_message: The user's message.

        Returns:
            The assistant's response.
        """
        # Initialize conversation with system prompt if this is the first turn
        if not self.conversation_history:
            context = self._build_context_prefix()
            self.conversation_history.append({
                "role": "system",
                "content": SYSTEM_PROMPTS["chat"] + f"\n\nLoaded document:\n{context}",
            })

        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
        })

        # Get response from API
        response = self._call_api(self.conversation_history, temperature=0.4)

        # Add assistant response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": response,
        })

        return response

    def reset_conversation(self):
        """Clear conversation history."""
        self.conversation_history.clear()
        console.print("[dim]Conversation history cleared.[/]")


# ======================================================================
# CLI Interface (Click + Rich)
# ======================================================================

def _print_banner():
    """Display the application banner."""
    banner = Text()
    banner.append("🧠 MiMo Knowledge Assistant", style="bold cyan")
    banner.append("\nPowered by ", style="dim")
    banner.append("Xiaomi MiMo v2.5 Pro", style="bold magenta")
    banner.append("\n─────────────────────────────────────", style="dim")
    banner.append("\nCommands: ", style="dim")
    banner.append("load • ask • summarize • extract • chat • help • quit", style="white")

    console.print(Panel(banner, box=box.DOUBLE, border_style="cyan"))


def _print_help():
    """Display help information for interactive mode."""
    table = Table(title="Available Commands", box=box.ROUNDED, border_style="cyan")
    table.add_column("Command", style="bold white", min_width=20)
    table.add_column("Description", style="white")
    table.add_column("Example", style="dim")

    table.add_row("load <file>", "Load a document (PDF/TXT/MD)", "load report.pdf")
    table.add_row("ask <question>", "Ask a question about the document", "ask What are the main findings?")
    table.add_row("summarize", "Summarize the loaded document", "summarize brief")
    table.add_row("extract [focus]", "Extract knowledge from the document", "extract people")
    table.add_row("chat <message>", "Chat about the document", "chat Explain section 3")
    table.add_row("reset", "Clear conversation history", "reset")
    table.add_row("info", "Show current session info", "info")
    table.add_row("help", "Show this help message", "help")
    table.add_row("quit / exit", "Exit the application", "quit")

    console.print(table)


@click.group(invoke_without_command=True)
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--base-url", envvar="MIMO_BASE_URL", default=DEFAULT_BASE_URL, help="API base URL")
@click.option("--model", envvar="MIMO_MODEL", default=DEFAULT_MODEL, help="Model name")
@click.pass_context
def cli(ctx, api_key, base_url, model):
    """MiMo Knowledge Assistant — AI-powered document analysis and knowledge extraction."""
    ctx.ensure_object(dict)
    ctx.obj["api_key"] = api_key
    ctx.obj["base_url"] = base_url
    ctx.obj["model"] = model

    if ctx.invoked_subcommand is None:
        # Launch interactive mode
        interactive_mode(api_key, base_url, model)


def interactive_mode(api_key, base_url, model):
    """Run the interactive REPL for the Knowledge Assistant."""
    _print_banner()

    # Initialize the MiMo client
    client = MiMoClient(api_key=api_key, base_url=base_url, model=model)

    console.print(
        "\n[dim]Type [bold]help[/bold] for available commands. "
        "Type [bold]quit[/bold] to exit.[/]\n"
    )

    while True:
        try:
            # Show document status in prompt
            doc_indicator = ""
            if client.document_path:
                doc_name = Path(client.document_path).name
                doc_indicator = f" [{doc_name}]"

            user_input = Prompt.ask(
                f"[bold cyan]mimo{doc_indicator}[/]",
                default="",
            ).strip()

            if not user_input:
                continue

            # Parse command and arguments
            parts = user_input.split(maxsplit=1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""

            # --- quit / exit ---
            if command in ("quit", "exit", "q"):
                console.print("[dim]Goodbye! 👋[/]")
                break

            # --- help ---
            elif command == "help":
                _print_help()

            # --- load ---
            elif command == "load":
                if not args:
                    console.print("[yellow]Usage:[/] load <filepath>")
                    continue
                try:
                    content = client.load_document(args)
                    char_count = len(content)
                    word_count = len(content.split())
                    console.print(
                        Panel(
                            f"✅ Loaded [bold]{Path(args).name}[/]\n"
                            f"   📄 {char_count:,} characters | 📝 ~{word_count:,} words",
                            border_style="green",
                        )
                    )
                except FileNotFoundError as e:
                    console.print(f"[bold red]Error:[/] {e}")
                except Exception as e:
                    console.print(f"[bold red]Error loading document:[/] {e}")

            # --- ask ---
            elif command == "ask":
                if not args:
                    console.print("[yellow]Usage:[/] ask <your question>")
                    continue
                with console.status("[bold cyan]MiMo is thinking...", spinner="dots"):
                    response = client.ask_question(args)
                console.print()
                console.print(Panel(Markdown(response), title="💡 Answer", border_style="green"))

            # --- summarize ---
            elif command == "summarize":
                if not client.document_content:
                    console.print("[yellow]No document loaded. Use 'load <file>' first.[/]")
                    continue
                detail = args if args in ("brief", "standard", "detailed") else "standard"
                with console.status("[bold cyan]Generating summary...", spinner="dots"):
                    response = client.summarize_document(detail)
                console.print()
                console.print(Panel(Markdown(response), title="📋 Summary", border_style="blue"))

            # --- extract ---
            elif command == "extract":
                if not client.document_content:
                    console.print("[yellow]No document loaded. Use 'load <file>' first.[/]")
                    continue
                focus = args if args else None
                with console.status("[bold cyan]Extracting knowledge...", spinner="dots"):
                    response = client.extract_knowledge(focus)
                console.print()
                console.print(Panel(Markdown(response), title="🔍 Knowledge Extraction", border_style="magenta"))

            # --- chat ---
            elif command == "chat":
                if not args:
                    console.print("[yellow]Usage:[/] chat <message>")
                    continue
                with console.status("[bold cyan]MiMo is thinking...", spinner="dots"):
                    response = client.chat(args)
                console.print()
                console.print(Panel(Markdown(response), title="💬 Chat", border_style="cyan"))

            # --- reset ---
            elif command == "reset":
                client.reset_conversation()

            # --- info ---
            elif command == "info":
                info_table = Table(title="Session Info", box=box.SIMPLE)
                info_table.add_column("Setting", style="bold")
                info_table.add_column("Value")
                info_table.add_row("Model", client.model)
                info_table.add_row("Base URL", client.base_url)
                info_table.add_row(
                    "Document",
                    client.document_path or "[dim]None loaded[/]",
                )
                info_table.add_row(
                    "Conversation turns",
                    str(len(client.conversation_history)),
                )
                info_table.add_row(
                    "API Key",
                    f"{client.api_key[:8]}...{client.api_key[-4:]}"
                    if len(client.api_key) > 12
                    else "[dim]Set[/]",
                )
                console.print(info_table)

            else:
                # If no command matches, treat as a chat message if a document is loaded
                if client.document_content:
                    with console.status("[bold cyan]MiMo is thinking...", spinner="dots"):
                        response = client.chat(user_input)
                    console.print()
                    console.print(Panel(Markdown(response), title="💬 Chat", border_style="cyan"))
                else:
                    console.print(
                        f"[yellow]Unknown command:[/] {command}. "
                        "Type [bold]help[/bold] for available commands."
                    )

        except KeyboardInterrupt:
            console.print("\n[dim]Use 'quit' to exit.[/]")
        except EOFError:
            break


# ------------------------------------------------------------------
# Single-shot CLI commands (non-interactive)
# ------------------------------------------------------------------

@cli.command()
@click.argument("filepath")
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--base-url", envvar="MIMO_BASE_URL", default=DEFAULT_BASE_URL)
@click.option("--model", envvar="MIMO_MODEL", default=DEFAULT_MODEL)
@click.option("--detail", type=click.Choice(["brief", "standard", "detailed"]), default="standard")
def summarize(filepath, api_key, base_url, model, detail):
    """Summarize a document and print the result."""
    client = MiMoClient(api_key=api_key, base_url=base_url, model=model)
    client.load_document(filepath)
    with console.status("[bold cyan]Generating summary...", spinner="dots"):
        result = client.summarize_document(detail)
    console.print(Panel(Markdown(result), title="📋 Summary", border_style="blue"))


@cli.command()
@click.argument("filepath")
@click.option("--focus", default=None, help="Focus area for extraction")
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--base-url", envvar="MIMO_BASE_URL", default=DEFAULT_BASE_URL)
@click.option("--model", envvar="MIMO_MODEL", default=DEFAULT_MODEL)
def extract(filepath, focus, api_key, base_url, model):
    """Extract knowledge from a document."""
    client = MiMoClient(api_key=api_key, base_url=base_url, model=model)
    client.load_document(filepath)
    with console.status("[bold cyan]Extracting knowledge...", spinner="dots"):
        result = client.extract_knowledge(focus)
    console.print(Panel(Markdown(result), title="🔍 Knowledge Extraction", border_style="magenta"))


@cli.command()
@click.argument("filepath")
@click.argument("question")
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--base-url", envvar="MIMO_BASE_URL", default=DEFAULT_BASE_URL)
@click.option("--model", envvar="MIMO_MODEL", default=DEFAULT_MODEL)
def ask(filepath, question, api_key, base_url, model):
    """Ask a question about a document."""
    client = MiMoClient(api_key=api_key, base_url=base_url, model=model)
    client.load_document(filepath)
    with console.status("[bold cyan]MiMo is thinking...", spinner="dots"):
        result = client.ask_question(question)
    console.print(Panel(Markdown(result), title="💡 Answer", border_style="green"))


@cli.command()
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--base-url", envvar="MIMO_BASE_URL", default=DEFAULT_BASE_URL)
@click.option("--model", envvar="MIMO_MODEL", default=DEFAULT_MODEL)
def chat_mode(api_key, base_url, model):
    """Start interactive chat mode with a loaded document."""
    interactive_mode(api_key, base_url, model)


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    cli()
