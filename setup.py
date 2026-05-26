from setuptools import setup, find_packages

setup(
    name="mimo-knowledge-assistant",
    version="1.0.0",
    description="AI-powered document analysis and knowledge extraction using Xiaomi MiMo v2.5 Pro",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="IDRROYALE",
    url="https://github.com/kevinroy75/mimo-knowledge-assistant",
    py_modules=["mimo_assistant"],
    install_requires=[
        "openai>=1.12.0",
        "rich>=13.7.0",
        "PyPDF2>=3.0.0",
        "python-docx>=1.1.0",
        "click>=8.1.0",
        "tiktoken>=0.6.0",
    ],
    entry_points={
        "console_scripts": [
            "mimo-assistant=mimo_assistant:cli",
        ],
    },
    python_requires=">=3.11",
    license="MIT",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
