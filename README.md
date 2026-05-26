# MiMo Knowledge Assistant

> AI-powered document analysis and knowledge extraction tool built on Xiaomi MiMo v2.5 Pro

## Overview

MiMo Knowledge Assistant is an intelligent CLI tool that leverages Xiaomi's MiMo v2.5 Pro large language model for advanced document analysis, Q&A, summarization, and knowledge extraction. It processes PDF, DOCX, TXT, and Markdown files, providing structured insights through natural language interaction.

## Architecture

```
┌─────────────────────────────────────────────────┐
│              MiMo Knowledge Assistant            │
├─────────────────────────────────────────────────┤
│  CLI Layer (Click + Rich)                       │
│  ┌──────┐ ┌──────────┐ ┌────────┐ ┌──────────┐ │
│  │ ask  │ │summarize │ │extract │ │  chat    │ │
│  └──┬───┘ └────┬─────┘ └───┬────┘ └────┬─────┘ │
│     │          │            │           │       │
│  ┌──▼──────────▼────────────▼───────────▼───┐   │
│  │         Document Processing Layer         │   │
│  │  PDF Parser │ DOCX Reader │ TXT/MD Reader│   │
│  └──────────────────┬───────────────────────┘   │
│                     │                           │
│  ┌──────────────────▼───────────────────────┐   │
│  │         MiMo API Client (OpenAI SDK)     │   │
│  │  Endpoint: token-plan-sgp.xiaomimimo.com │   │
│  │  Model: mimo-v2.5-pro                    │   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

## Features

- **Document Q&A** — Ask natural language questions about any document
- **Smart Summarization** — 4 styles: brief, comprehensive, bullet-points, executive
- **Knowledge Extraction** — Extract entities, facts, and relationships
- **Interactive Chat** — Multi-turn conversation about loaded documents
- **Cross-Reference Research** — Analyze multiple documents simultaneously
- **Multi-Format Support** — PDF, DOCX, TXT, Markdown
- **Rich Terminal UI** — Beautiful CLI output with syntax highlighting

## Tech Stack

- **Language:** Python 3.11+
- **AI Model:** Xiaomi MiMo v2.5 Pro (via OpenAI-compatible API)
- **CLI Framework:** Click
- **Terminal UI:** Rich
- **PDF Processing:** PyPDF2
- **DOCX Processing:** python-docx
- **API Client:** OpenAI Python SDK

## Installation

```bash
git clone https://github.com/kevinroy75/mimo-knowledge-assistant.git
cd mimo-knowledge-assistant
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your MiMo API key
```

## Usage

### Ask a Question
```bash
python mimo_assistant.py ask "What are the main conclusions?" --file report.pdf
python mimo_assistant.py ask "Summarize section 3" --file paper.md --context "Focus on methodology"
```

### Summarize a Document
```bash
python mimo_assistant.py summarize --file document.pdf --style comprehensive
python mimo_assistant.py summarize --file report.docx --style executive
python mimo_assistant.py summarize --file notes.md --style bullet-points
```

### Extract Knowledge
```bash
python mimo_assistant.py extract --file paper.txt --entities --facts
python mimo_assistant.py extract --file report.pdf --entities --facts --relationships
```

### Interactive Chat
```bash
python mimo_assistant.py chat --file documentation.md
```

### Cross-Reference Research
```bash
python mimo_assistant.py research --file paper1.pdf --file paper2.md --query "Compare methodologies"
```

### Check Configuration
```bash
python mimo_assistant.py info
```

## Project Structure

```
mimo-knowledge-assistant/
├── mimo_assistant.py      # Main CLI application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
├── .gitignore            # Git ignore rules
├── setup.py              # Package configuration
├── README.md             # This file
├── tests/
│   └── test_assistant.py # Unit tests
└── examples/
    └── sample_document.txt # Sample document for testing
```

## API Integration

MiMo Knowledge Assistant uses Xiaomi MiMo v2.5 Pro through an OpenAI-compatible API:

- **Base URL:** `https://token-plan-sgp.xiaomimimo.com/v1`
- **Model:** `mimo-v2.5-pro`
- **Auth:** Bearer token (`tp-xxxx` format)
- **Max Context:** 128K tokens
- **Temperature:** 0.3 (optimized for factual analysis)

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MIMO_API_KEY` | MiMo API key (required) | — |
| `MIMO_BASE_URL` | API endpoint | `https://token-plan-sgp.xiaomimimo.com/v1` |
| `MIMO_MODEL` | Model name | `mimo-v2.5-pro` |

## License

MIT License
