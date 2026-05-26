#!/usr/bin/env python3
"""
MiMo Knowledge Assistant — AI-powered document analysis & knowledge extraction.

Uses Xiaomi MiMo v2.5 Pro for intelligent Q&A, summarization, and entity extraction
from documents (PDF, TXT, MD, DOCX).

Usage:
    python mimo_assistant.py ask "What is the main topic?" --file document.pdf
    python mimo_assistant.py summarize --file report.md
    python mimo_assistant.py extract --file paper.txt --entities
    python mimo_assistant.py chat --file notes.md
    python mimo_assistant.py research --file doc1.pdf --file doc2.md --query "Compare findings"
"""

import os
import sys
import json
import click
from pathlib import Path
from datetime import datetime

try:
    from openai import OpenAI
except ImportError:
    print("Install dependencies: pip install openai rich pypdf2 python-docx click tiktoken")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.table import Table
except ImportError:
    Console = None

# ─── Configuration ───────────────────────────────────────────────────────────

MIMO_BASE_URL = os.getenv("MIMO_BASE_URL", "https://token-plan-sgp.xiaomimimo.com/v1")
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")
MIMO_MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5-pro")

console = Console() if Console else None


def get_client():
    """Initialize MiMo API client (OpenAI-compatible)."""
    api_key = MIMO_API_KEY
    if not api_key:
        env_path = Path(__file__).parent / ".env"
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith("MIMO_API_KEY="):
                    api_key = line.split("=", 1)[1].strip().strip("\"'")
                    break
    if not api_key:
        print("Error: Set MIMO_API_KEY environment variable or create .env file")
        sys.exit(1)
    return OpenAI(api_key=api_key, base_url=MIMO_BASE_URL)


def read_file_content(filepath: str) -> str:
    """Read content from various file formats."""
    path = Path(filepath)
    if not path.exists():
        print(f"Error: File not found: {filepath}")
        sys.exit(1)

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(str(path))
            text = ""
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
            return text
        except ImportError:
            print("Error: PyPDF2 required for PDF. Install: pip install PyPDF2")
            sys.exit(1)

    elif suffix == ".docx":
        try:
            from docx import Document
            doc = Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            print("Error: python-docx required for DOCX. Install: pip install python-docx")
            sys.exit(1)

    else:
        return path.read_text(encoding="utf-8")


def call_mimo(client, messages, system_prompt="", max_tokens=2048):
    """Call MiMo API with messages."""
    msgs = []
    if system_prompt:
        msgs.append({"role": "system", "content": system_prompt})
    if isinstance(messages, str):
        msgs.append({"role": "user", "content": messages})
    else:
        msgs.extend(messages)

    response = client.chat.completions.create(
        model=MIMO_MODEL,
        messages=msgs,
        max_tokens=max_tokens,
        temperature=0.3,
    )
    return response.choices[0].message.content


def display_result(title, content):
    """Display result with Rich formatting."""
    if console:
        console.print(Panel(Markdown(content), title=title, border_style="blue"))
    else:
        print(f"\n=== {title} ===\n{content}")


def count_tokens_approx(text):
    """Approximate token count (4 chars ~= 1 token)."""
    return len(text) // 4


# ─── Commands ────────────────────────────────────────────────────────────────

@click.group()
def cli():
    """MiMo Knowledge Assistant — AI document analysis powered by MiMo v2.5 Pro."""
    pass


@cli.command()
@click.argument("question")
@click.option("--file", "-f", required=True, help="Document file path")
@click.option("--context", "-c", default="", help="Additional context")
def ask(question, file, context):
    """Ask a question about a document."""
    client = get_client()
    content = read_file_content(file)

    system_prompt = """You are MiMo Knowledge Assistant, an expert document analyst.
Answer questions based on the provided document content. Be precise, cite relevant sections,
and acknowledge if the document doesn't contain enough information to answer fully.
Format your response with clear structure using markdown."""

    user_msg = f"""Document content:
---
{content[:8000]}
---

Question: {question}"""

    if context:
        user_msg += f"\n\nAdditional context: {context}"

    result = call_mimo(client, user_msg, system_prompt)
    display_result(f"Q: {question}", result)


@cli.command()
@click.option("--file", "-f", required=True, help="Document file path")
@click.option("--style", "-s", default="comprehensive",
              type=click.Choice(["brief", "comprehensive", "bullet-points", "executive"]),
              help="Summary style")
def summarize(file, style):
    """Summarize a document."""
    client = get_client()
    content = read_file_content(file)

    style_prompts = {
        "brief": "Provide a brief 2-3 sentence summary capturing the essence.",
        "comprehensive": "Provide a detailed summary with key points, findings, and conclusions.",
        "bullet-points": "Summarize as organized bullet points with main topics and sub-points.",
        "executive": "Write an executive summary: problem statement, solution, impact, recommendation.",
    }

    system_prompt = f"""You are MiMo Knowledge Assistant, an expert document summarizer.
{style_prompts[style]}
Maintain accuracy — do not add information not present in the original document.
Use markdown formatting for readability."""

    token_count = count_tokens_approx(content)
    result = call_mimo(client, f"Summarize this document:\n\n{content[:8000]}", system_prompt)
    display_result(f"Summary ({style}) — ~{token_count} tokens analyzed", result)


@cli.command()
@click.option("--file", "-f", required=True, help="Document file path")
@click.option("--entities", is_flag=True, help="Extract named entities")
@click.option("--facts", is_flag=True, help="Extract key facts")
@click.option("--relationships", is_flag=True, help="Extract relationships")
def extract(file, entities, facts, relationships):
    """Extract knowledge from a document."""
    client = get_client()
    content = read_file_content(file)

    if not any([entities, facts, relationships]):
        entities = True

    tasks = []
    if entities:
        tasks.append("Named Entities (people, organizations, locations, dates, products, technologies)")
    if facts:
        tasks.append("Key Facts and Claims (with source context from the document)")
    if relationships:
        tasks.append("Relationships and connections between entities")

    system_prompt = f"""You are MiMo Knowledge Assistant, an expert knowledge extractor.
Extract the following from the document:
{chr(10).join(f'- {t}' for t in tasks)}

Format as categorized lists with markdown. Include confidence indicators where applicable.
Group related items together."""

    result = call_mimo(client, f"Extract knowledge from:\n\n{content[:8000]}", system_prompt)
    display_result("Knowledge Extraction", result)


@cli.command()
@click.option("--file", "-f", required=True, help="Document file path")
def chat(file):
    """Interactive chat about a document."""
    client = get_client()
    content = read_file_content(file)

    system_prompt = f"""You are MiMo Knowledge Assistant in interactive mode.
The user has loaded a document for discussion. Answer questions about it conversationally.
Reference specific parts when relevant. If the answer isn't in the document, say so.
Keep responses concise but thorough.

Document: {Path(file).name}
Content (first 6000 chars):
{content[:6000]}"""

    messages = []
    print(f"MiMo Knowledge Assistant — Chat about: {Path(file).name}")
    print("Type 'quit' to exit, 'clear' to reset context\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_input.lower() == "quit":
            break
        if user_input.lower() == "clear":
            messages = []
            print("Context cleared.\n")
            continue
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            result = call_mimo(client, messages, system_prompt)
            messages.append({"role": "assistant", "content": result})

            if console:
                console.print("\n[bold blue]Assistant:[/bold blue]")
                console.print(Markdown(result))
                print()
            else:
                print(f"\nAssistant: {result}\n")
        except Exception as e:
            print(f"Error: {e}")


@cli.command()
@click.option("--file", "-f", multiple=True, required=True, help="Document file paths")
@click.option("--query", "-q", required=True, help="Research question")
def research(file, query):
    """Cross-reference multiple documents for research."""
    client = get_client()

    docs = []
    for f in file:
        content = read_file_content(f)
        docs.append(f"=== {Path(f).name} ===\n{content[:4000]}")

    combined = "\n\n".join(docs)

    system_prompt = """You are MiMo Knowledge Assistant, a research analyst.
Cross-reference the provided documents to answer the research question thoroughly.
Structure your analysis:
1. **Key Findings** — what the documents reveal
2. **Consensus** — areas of agreement across sources
3. **Contradictions** — conflicting information
4. **Gaps** — missing information
5. **Assessment** — your evidence-based conclusion"""

    result = call_mimo(
        client,
        f"Research question: {query}\n\nDocuments:\n{combined}",
        system_prompt,
        max_tokens=3000,
    )
    display_result(f"Research: {query}", result)


@cli.command()
def info():
    """Show MiMo API configuration and usage stats."""
    client = get_client()

    table = Table(title="MiMo Knowledge Assistant Configuration") if console else None
    if table:
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("API Base URL", MIMO_BASE_URL)
        table.add_row("Model", MIMO_MODEL)
        table.add_row("API Key", f"{MIMO_API_KEY[:8]}...{MIMO_API_KEY[-4:]}" if len(MIMO_API_KEY) > 12 else "***")
        table.add_row("Timestamp", datetime.now().isoformat())
        console.print(table)
    else:
        print(f"API Base URL: {MIMO_BASE_URL}")
        print(f"Model: {MIMO_MODEL}")
        print(f"API Key: {MIMO_API_KEY[:8]}...{MIMO_API_KEY[-4:]}")

    # Test connection
    try:
        result = call_mimo(client, "Say 'MiMo Knowledge Assistant connected successfully!' in one sentence.", max_tokens=50)
        if console:
            console.print(f"\n[bold green]Connection test:[/bold green] {result}")
        else:
            print(f"Connection test: {result}")
    except Exception as e:
        if console:
            console.print(f"\n[bold red]Connection failed:[/bold red] {e}")
        else:
            print(f"Connection failed: {e}")


if __name__ == "__main__":
    cli()
