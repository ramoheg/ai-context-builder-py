from pathlib import Path

import anthropic
from anthropic import Anthropic
from anthropic.types import ModelParam, ToolParam
from pydantic import BaseModel, Field

from ai_context_builder.tokens import estimate_tokens


class FileSummary(BaseModel):
    summary: str = Field(
        description=(
            "One or two sentences describing what the file does and why it exists."
        )
    )
    dependencies: list[str] = Field(
        description=(
            "Relative paths of other files from this project that the file uses. "
            "Paths start below the top folder of the project tree and include every "
            "folder from there, with forward slashes, for example "
            "'src/ai_context_builder/tree.py'. Leave out external packages."
        )
    )


SUMMARY_MODEL: ModelParam = "claude-haiku-5-5"

SUMMARY_TOOL: ToolParam = {
    "name": "save_file_summary",
    "description": "Saves the summary of a source file.",
    "input_schema": FileSummary.model_json_schema(),
}

MIN_LINES: int = 5

SOURCE_CODE_EXTENSIONS: set[str] = {
    ".py",
    ".cs",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".h",
    ".php",
    ".rb",
    ".swift",
    ".kt",
    ".ps1",
    ".sh",
}

TEST_FOLDERS: set[str] = {"test", "tests", "__tests__"}


def build_system_prompt(tree_text: str) -> str:
    return (
        "You summarize source files of a software project for a developer who is "
        "new to it. Be concrete: name what the file does, not how it is written. "
        "Do not repeat the file name.\n\n"
        f"<project_tree>\n{tree_text}\n</project_tree>"
    )


def summarize_file(
    client: Anthropic,
    file: Path,
    root: Path,
    system_prompt: str,
    model: ModelParam,
) -> FileSummary:
    relative_path: str = file.relative_to(root).as_posix()
    content: str = file.read_text(encoding="utf-8").rstrip("\n")

    response = client.messages.create(
        model=model,
        max_tokens=1000,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": (
                    f'<file path="{relative_path}">\n{content}\n</file>\n\n'
                    "Summarize this file."
                ),
            }
        ],
        tools=[SUMMARY_TOOL],
        tool_choice={"type": "tool", "name": "save_file_summary"},
    )

    tool_use = next(
        (block for block in response.content if block.type == "tool_use"), None
    )

    if tool_use is None:
        raise ValueError("Claude did not return a summary.")

    return FileSummary.model_validate(tool_use.input)


def is_test_file(relative_path: Path) -> bool:
    stem: str = relative_path.stem

    if stem.lower().startswith("test_") or stem.lower().endswith("_test"):
        return True  # Python and Go: test_scanner.py, scanner_test.go

    if stem.endswith(("Test", "Tests")):
        return True  # C# and Java: ScannerTests.cs, ScannerTest.java

    if stem.lower().endswith((".test", ".spec")):
        return True  # JavaScript/TypeScript: scanner.test.js, scanner.spec.ts

    return any(
        part.lower() in TEST_FOLDERS or part.lower().endswith(".tests")
        for part in relative_path.parent.parts
    )


def select_files_to_summarize(
    files: list[Path], root: Path, max_files: int
) -> list[Path]:
    source_files = [
        file for file in files if file.suffix.lower() in SOURCE_CODE_EXTENSIONS
    ]

    substantial_files = [
        file
        for file in source_files
        if len(file.read_text(encoding="utf-8").splitlines()) >= MIN_LINES
    ]

    prioritized = sorted(
        substantial_files,
        key=lambda f: (is_test_file(f.relative_to(root)), -f.stat().st_size),
    )

    return prioritized[:max_files]


def summarize_files(
    client: Anthropic,
    files: list[Path],
    root: Path,
    system_prompt: str,
    model: ModelParam = SUMMARY_MODEL,
) -> dict[Path, FileSummary]:
    summaries: dict[Path, FileSummary] = {}
    for index, file in enumerate(files, start=1):
        print(
            f"Summarizing {file.relative_to(root).as_posix()} ({index}/{len(files)})..."
        )
        try:
            summaries[file] = summarize_file(client, file, root, system_prompt, model)
        except (anthropic.APIError, ValueError, UnicodeDecodeError) as e:
            print(f" Skipped: {e}")

    return summaries


def estimate_summary_tokens(files: list[Path], system_prompt: str) -> int:
    return sum(
        estimate_tokens(system_prompt + file.read_text(encoding="utf-8"))
        for file in files
    )
