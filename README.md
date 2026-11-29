# AI Context Builder

A command line tool that turns a project folder into a single, AI-friendly Markdown file. It contains a tree of the project structure and the contents of all relevant files, ready to paste into an LLM. Optionally, it adds a short AI-generated summary to each source file and counts the tokens of the result.

Originally built in C#, rewritten in Python.

## Features

- Scans a project folder recursively
- Filters out irrelevant files automatically:
  - folders like `.git`, `node_modules`, `bin`, `obj`, `.venv`, `__pycache__`
  - system files like `.DS_Store` and `Thumbs.db`
  - binary and unreadable files
  - files larger than 100 KB
- Generates a folder tree of the project
- Adds every file's content as a code block with syntax highlighting
- Never includes its own output file in the scan
- **AI features** (optional, need an Anthropic API key):
  - Counts the exact number of tokens of the generated context
  - Summarizes source files in one or two sentences, including which other project files they use
  - Shows an estimate and asks for confirmation before summarizing, so there are no surprise costs

## Requirements

- Python 3.14 or newer
- For the AI features: an [Anthropic API key](https://console.anthropic.com)

## Installation

With [uv](https://docs.astral.sh/uv/), from the repository root:

```powershell
uv sync
```

Or with pip:

```powershell
python -m pip install -e .
```

## Usage

```powershell
uv run ai-context-builder <folder>
```

If you installed it with pip, run `ai-context-builder <folder>` directly.

### Options

| Option | Description |
|---|---|
| `folder` | The project folder to scan (required) |
| `-o`, `--output` | Output file (default: `context.md`) |
| `--count-tokens` | Count the tokens of the generated context |
| `--summarize` | Add an AI-generated summary to each source file |
| `--max-summaries` | Maximum number of files to summarize (default: 50) |
| `-y`, `--yes` | Summarize without asking for confirmation |

### Examples

```powershell
uv run ai-context-builder .
uv run ai-context-builder C:\path\to\project -o docs/context.md
uv run ai-context-builder . --count-tokens
uv run ai-context-builder . --summarize --max-summaries 10
uv run ai-context-builder --help
```

### API key

`--count-tokens` and `--summarize` need an Anthropic API key. Set it as an environment variable, or put it in a `.env` file in the folder you run the command from:

```
ANTHROPIC_API_KEY=your-key-here
```

Never commit your `.env` file.

### How summaries are chosen

Summarizing costs API credits, so not every file gets a summary:

- Only source code files are summarized, not Markdown, configuration or data files
- Very small files are skipped
- Test files are summarized last
- Larger files come first
- At most `--max-summaries` files are summarized

Before starting, the tool shows how many files it will summarize and a rough token estimate, and asks for confirmation. Answering "no" still writes the context file, just without summaries.

Summaries are generated with Claude Haiku. Each request contains the project tree, so the model can tell project files apart from external packages.

## Example output

````markdown
# Project context: sample_project

## Structure

```
sample_project/
├── README.md
└── src/
    ├── main.py
    └── utils/
        └── helpers.py
```

## Files

### src/main.py

> Entry point of the sample application that prints a greeting to the console.
>
> **Uses:** `src/utils/helpers.py`

```python
from src.utils.helpers import greet


def main() -> None:
    print(greet("World"))
```
````

## Project structure

```
src/ai_context_builder/
├── __main__.py   # command line interface
├── scanner.py    # walks the folder and collects files
├── ignore.py     # filter rules
├── tree.py       # builds and renders the folder tree
├── markdown.py   # generates the Markdown output
├── tokens.py     # exact and estimated token counts
└── summaries.py  # selects and summarizes source files with Claude
```

## Roadmap

- Respect the project's `.gitignore`
- Check the dependencies in summaries against the real file list
- Summarize files in parallel
- Reuse summaries of files that haven't changed since the last run

## License

MIT, see [LICENSE](LICENSE).