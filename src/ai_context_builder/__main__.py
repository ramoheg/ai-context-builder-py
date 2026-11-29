import argparse
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import find_dotenv, load_dotenv

from ai_context_builder.markdown import build_markdown
from ai_context_builder.scanner import scan_folder
from ai_context_builder.summaries import (
    FileSummary,
    build_system_prompt,
    estimate_summary_tokens,
    select_files_to_summarize,
    summarize_files,
)
from ai_context_builder.tokens import count_tokens
from ai_context_builder.tree import Tree, build_tree, render_tree


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate an AI-friendly Markdown context file from a project folder."
    )

    parser.add_argument("folder", type=Path, help="the project folder to scan.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("context.md"),
        help="output file (default: context.md).",
    )
    parser.add_argument(
        "--count-tokens",
        action="store_true",
        help="count the tokens of the generated context (needs ANTHROPIC_API_KEY).",
    )
    parser.add_argument(
        "--summarize",
        action="store_true",
        help="add an AI-generated summary to each source file (needs ANTHROPIC_API_KEY).",
    )
    parser.add_argument(
        "--max-summaries",
        type=int,
        default=50,
        help="maximum number of files to summarize (default: 50).",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="summarize without asking for confirmation.",
    )

    return parser.parse_args()


def create_client() -> Anthropic:
    load_dotenv(find_dotenv(usecwd=True))

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit(
            "This option needs an Anthropic API key. "
            "Set ANTHROPIC_API_KEY or add it to a .env file."
        )

    return Anthropic()


def confirm(question: str) -> bool:
    answer: str = input(f"{question} [y/N] ").strip().lower()
    return answer in ("y", "yes")


def main() -> None:
    args = parse_args()
    root: Path = args.folder.resolve()
    output_path: Path = args.output

    if not root.is_dir():
        raise SystemExit(f"Error: '{root}' is not a folder.")

    needs_client: bool = args.count_tokens or args.summarize
    client: Anthropic | None = create_client() if needs_client else None

    files: list[Path] = scan_folder(root, output_path)
    tree: Tree = build_tree(files, root)
    tree_lines: list[str] = render_tree(tree)

    summaries: dict[Path, FileSummary] | None = None
    if args.summarize and client is not None:
        selected: list[Path] = select_files_to_summarize(
            files, root, args.max_summaries
        )
        system_prompt: str = build_system_prompt("\n".join(tree_lines))

        if not selected:
            print("No source files to summarize.")
        else:
            estimate: int = estimate_summary_tokens(selected, system_prompt)
            question: str = (
                f"About to summarize {len(selected)} files "
                f"(~{estimate:,} input tokens). Continue?"
            )

            if not args.yes and not confirm(question):
                print("Skipping summaries.")
            else:
                summaries = summarize_files(client, selected, root, system_prompt)

    content: str = build_markdown(root, files, tree_lines, summaries) + "\n"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

    print(f"Wrote {len(files)} files to {output_path}")

    if args.count_tokens and client is not None:
        tokens: int = count_tokens(client, content)
        print(f"Context size: {tokens:,} tokens")


if __name__ == "__main__":
    main()
