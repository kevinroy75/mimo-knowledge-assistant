# 🧠 MiMo Knowledge Assistant

> **AI-Powered Document Analysis & Knowledge Extraction Tool**
> Built with [Xiaomi MiMo v2.5 Pro](https://100t.xiaomimimo.com/) — the open-source reasoning model powering next-generation AI applications.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![MiMo v2.5 Pro](https://img.shields.io/badge/Model-MiMo%20v2.5%20Pro-purple.svg)](https://100t.xiaomimimo.com/)

---

## 🎯 Overview

**MiMo Knowledge Assistant** is a professional-grade CLI tool that transforms how you interact with documents. Powered by Xiaomi's MiMo v2.5 Pro reasoning model, it provides intelligent document Q&A, research summarization, and structured knowledge extraction — all from your terminal.

Whether you're a researcher analyzing papers, a developer reviewing technical docs, or a professional extracting insights from reports, MiMo Knowledge Assistant turns static documents into interactive knowledge bases.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    User Interface                        │
│              (Click CLI + Rich Terminal)                 │
├─────────────────────────────────────────────────────────┤
│                   MiMo Knowledge Assistant               │
│                                                         │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ Document  │  │   Feature    │  │   Conversation    │  │
│  │  Loader   │  │   Engine     │  │     Manager       │  │
│  │          │  │              │  │                   │  │
│  │ PDF/TXT  │  │ • Q&A        │  │ • Multi-turn ctx  │  │
│  │ /MD      │  │ • Summarize  │  │ • History mgmt    │  │
│  │ Reading  │  │ • Extract    │  │ • Session state   │  │
│  └────┬─────┘  └──────┬───────┘  └────────┬──────────┘  │
│       │               │                   │             │
│       └───────────────┼───────────────────┘             │
│                       │                                 │
│               ┌───────▼────────┐                        │
│               │  MiMo API      │                        │
│               │  Client        │                        │
│               │  (OpenAI SDK)  │                        │
│               └───────┬────────┘                        │
├───────────────────────┼─────────────────────────────────┤
│               ┌───────▼────────┐                        │
│               │  MiMo v2.5 Pro │                        │
│               │  API Endpoint  │                        │
│               │  (Singapore)   │                        │
│               └────────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

---

## ✨ Features

### 📖 Document Q&A
Ask natural language questions about any PDF, TXT, or Markdown file. MiMo reads the entire document and provides accurate, cited answers.

### 📋 Research Summarization
Generate structured summaries at three detail levels:
- **Brief** — 3-5 key bullet points
- **Standard** — Balanced summary with key points and details
- **Detailed** — Comprehensive analysis with full nuance

### 🔍 Knowledge Extraction
Automatically extract structured knowledge:
- **Entities** — People, organizations, locations, dates, technologies
- **Key Facts** — Important statements, claims, and data points
- **Relationships** — Connections between entities
- **Topics** — Main themes and subject areas
- **Action Items** — Tasks, recommendations, and next steps

### 💬 Multi-turn Conversation
Maintain context across multiple questions. Have a natural dialogue about your documents with full conversation history.

### 🖥️ Rich CLI Interface
Beautiful terminal UI powered by Rich with formatted panels, tables, and progress indicators.

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.11+ |
| **AI Model** | Xiaomi MiMo v2.5 Pro |
| **API Client** | OpenAI Python SDK (compatible endpoint) |
| **PDF Parsing** | PyPDF2 |
| **CLI Framework** | Click |
| **Terminal UI** | Rich |
| **Token Counting** | tiktoken |

---

## 📦 Installation

### Prerequisites
- Python 3.11 or higher
- A MiMo v2.5 Pro API key ([Get one here](https://100t.xiaomimimo.com/))

### Install from source

```bash
# Clone the repository
git clone https://github.com/kevinroy75/mimo-knowledge-assistant.git
cd mimo-knowledge-assistant

# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Install the package (optional)
pip install -e .
```

### Configure your API key

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your API key
# MIMO_API_KEY=your_api_key_here
```

Or set it directly:
```bash
export MIMO_API_KEY="your_api_key_here"
```

---

## 🚀 Usage

### Interactive Mode (Recommended)

Launch the interactive REPL:
```bash
python mimo_assistant.py
```

```
╭──────────────────────────────────────────────╮
│  🧠 MiMo Knowledge Assistant                 │
│  Powered by Xiaomi MiMo v2.5 Pro             │
│  ─────────────────────────────────────────── │
│  Commands: load • ask • summarize • extract  │
│            • chat • help • quit              │
╰──────────────────────────────────────────────╯

mimo> load examples/sample_document.txt
╭────────────────────────────╮
│  ✅ Loaded sample_document.txt
│     📄 4,521 characters | 📝 ~742 words
╰────────────────────────────╯

mimo [sample_document.txt]> ask What are the main findings?
╭─ 💡 Answer ──────────────────────────────────╮
│  Based on the document, the main findings are:
│  1. MiMo v2.5 Pro achieves SOTA performance...
╰──────────────────────────────────────────────╯

mimo [sample_document.txt]> summarize brief
╭─ 📋 Summary ─────────────────────────────────╮
│  • Key point 1...
│  • Key point 2...
╰──────────────────────────────────────────────╯

mimo [sample_document.txt]> extract people
╭─ 🔍 Knowledge Extraction ────────────────────╮
│  **Entities:**
│  • People: ...
╰──────────────────────────────────────────────╯

mimo [sample_document.txt]> chat Tell me more about section 3
╭─ 💬 Chat ─────────────────────────────────────╮
│  Section 3 discusses...
╰──────────────────────────────────────────────╯
```

### Single-Shot Commands

**Summarize a document:**
```bash
python mimo_assistant.py summarize report.pdf
python mimo_assistant.py summarize report.pdf --detail detailed
```

**Ask a question:**
```bash
python mimo_assistant.py ask report.pdf "What are the key conclusions?"
```

**Extract knowledge:**
```bash
python mimo_assistant.py extract research_paper.pdf
python mimo_assistant.py extract research_paper.pdf --focus "technologies"
```

### Using with different API keys

```bash
python mimo_assistant.py --api-key "your-key-here"
python mimo_assistant.py summarize doc.pdf --api-key "your-key-here"
```

---

## 🔌 API Integration Details

MiMo Knowledge Assistant uses Xiaomi's MiMo v2.5 Pro via an **OpenAI-compatible API endpoint**:

- **Base URL:** `https://token-plan-sgp.xiaomimimo.com/v1`
- **Model:** `mimo-v2.5-pro`
- **SDK:** OpenAI Python SDK (`openai` package)
- **Authentication:** Bearer token via API key

The OpenAI-compatible interface means the tool uses standard `chat.completions.create()` calls with the MiMo endpoint, making it easy to swap models or extend functionality.

```python
from openai import OpenAI

client = OpenAI(
    api_key="your-mimo-api-key",
    base_url="https://token-plan-sgp.xiaomimimo.com/v1",
)

response = client.chat.completions.create(
    model="mimo-v2.5-pro",
    messages=[{"role": "user", "content": "Hello!"}],
)
```

---

## 📁 Project Structure

```
mimo-knowledge-assistant/
├── mimo_assistant.py          # Main CLI application (entry point)
├── requirements.txt           # Python dependencies
├── setup.py                   # Package installation config
├── .env.example               # Environment variable template
├── .gitignore                 # Git ignore rules
├── LICENSE                    # MIT License
├── README.md                  # This file
├── tests/
│   └── test_assistant.py      # Unit tests
└── examples/
    └── sample_document.txt    # Sample document for demos
```

---

## 🧪 Running Tests

```bash
# Install test dependencies
pip install pytest

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=mimo_assistant
```

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Xiaomi MiMo Team** — For the incredible MiMo v2.5 Pro model and the 100T Token Creator Incentive Program
- **OpenAI** — For the widely-adopted API interface standard
- **Rich** — For beautiful terminal formatting
- **Click** — For elegant CLI framework

---

## 🔗 Links

- [MiMo 100T Token Creator Program](https://100t.xiaomimimo.com/)
- [MiMo v2.5 Pro Documentation](https://100t.xiaomimimo.com/)
- [Report Issues](https://github.com/kevinroy75/mimo-knowledge-assistant/issues)

---

<p align="center">
  Made with 🧠 by <a href="https://github.com/kevinroy75">kevinroy75</a> •
  Powered by <a href="https://100t.xiaomimimo.com/">Xiaomi MiMo v2.5 Pro</a>
</p>
