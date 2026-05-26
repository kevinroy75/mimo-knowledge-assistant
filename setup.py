"""
MiMo Knowledge Assistant — Setup Configuration
================================================

AI-powered document analysis and knowledge extraction tool
using Xiaomi MiMo v2.5 Pro.

Author: kevinroy75
License: MIT
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README for the long description
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="mimo-knowledge-assistant",
    version="1.0.0",
    author="kevinroy75",
    description="AI-powered document analysis and knowledge extraction using Xiaomi MiMo v2.5 Pro",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/kevinroy75/mimo-knowledge-assistant",
    py_modules=["mimo_assistant"],
    python_requires=">=3.11",
    install_requires=[
        "openai>=1.30.0",
        "rich>=13.7.0",
        "pypdf2>=3.0.0",
        "python-docx>=1.1.0",
        "click>=8.1.0",
        "tiktoken>=0.7.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-cov>=5.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "mimo-assistant=mimo_assistant:cli",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Text Processing :: General",
    ],
    keywords=["ai", "nlp", "document-analysis", "knowledge-extraction", "mimo", "xiaomi"],
)
