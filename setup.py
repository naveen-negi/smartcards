from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text() if readme_file.exists() else ""

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
if requirements_file.exists():
    requirements = [
        line.strip()
        for line in requirements_file.read_text().splitlines()
        if line.strip() and not line.startswith('#')
    ]
else:
    requirements = [
        "anthropic>=0.18.0",
        "requests>=2.31.0",
        "watchdog>=3.0.0",
        "python-dotenv>=1.0.0",
        "Pillow>=10.0.0",
        "pillow-heif>=0.13.0",
        "pdf2image>=1.16.0",
        "PyPDF2>=3.0.0",
        "tabulate>=0.9.0",
    ]

setup(
    name="smartcards",
    version="1.0.0",
    description="AI-powered flashcard generator for Anki - creates high-quality cards from any learning material",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Naveen Negi",
    url="https://github.com/yourusername/smartcards",  # Update with actual repo
    packages=["smartcards"],
    package_dir={"smartcards": "."},
    py_modules=[
        "cli",
        "user_config",
        "card_database",
        "processor",
        "claude_vision",
        "anki_connect",
        "anki_delete",
        "pdf_processor",
        "main",
    ],
    include_package_data=True,
    package_data={
        "smartcards": ["prompts/*.txt"],
    },
    install_requires=requirements,
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "smartcards=cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Education",
        "Topic :: Education",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    keywords="anki flashcards ai claude vision spaced-repetition learning automation smart-cards",
)
