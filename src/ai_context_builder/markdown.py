from pathlib import Path

from ai_context_builder.summaries import FileSummary

LANGUAGES: dict[str, str] = {
    ".py": "python",
    ".cs": "csharp",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "jsx",
    ".tsx": "tsx",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".md": "markdown",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".sql": "sql",
    ".ps1": "powershell",
    ".sh": "bash",
}


def render_summary(summary: FileSummary) -> str:
    lines: list[str] = [f"> {summary.summary}"]

    if summary.dependencies:
        uses: str = ", ".join(f"`{dependency}`" for dependency in summary.dependencies)
        lines.extend([">", f"> **Uses:** {uses}"])

    return "\n".join(lines)


def render_file(file: Path, root: Path, summary: FileSummary | None = None) -> str:
    relative_path: str = file.relative_to(root).as_posix()
    language: str = LANGUAGES.get(file.suffix.lower(), "")
    content: str = file.read_text(encoding="utf-8").rstrip("\n")

    parts: list[str] = [f"### {relative_path}"]

    if summary is not None:
        parts.append(render_summary(summary))

    parts.append(f"```{language}\n{content}\n```")

    return "\n\n".join(parts)


def build_markdown(
    root: Path,
    files: list[Path],
    tree_lines: list[str],
    summaries: dict[Path, FileSummary] | None = None,
) -> str:
    tree: str = "\n".join([f"{root.name}/", *tree_lines])

    sections: list[str] = [
        f"# Project context: {root.name}",
        "## Structure",
        f"```\n{tree}\n```",
        "## Files",
    ]

    summaries = summaries or {}

    sections.extend(render_file(file, root, summaries.get(file)) for file in files)

    return "\n\n".join(sections)
