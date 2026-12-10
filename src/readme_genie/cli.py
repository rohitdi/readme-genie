"""CLI entry point for readme-genie."""

import argparse
import sys
from pathlib import Path
from typing import Callable

from .templates import ProjectConfig, TEMPLATES, VALID_LICENSES, render_readme


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="readme-genie",
        description="Generate a clean README.md interactively or from CLI flags.",
    )
    parser.add_argument("--yes", "-y", action="store_true", help="Skip prompts and use defaults (or flag overrides).")
    styles = parser.add_mutually_exclusive_group()
    styles.add_argument("--template-file", type=Path, help="Read a custom Markdown template.")
    styles.add_argument(
        "--template",
        "-t",
        default="standard",
        help=f"Template style ({', '.join(TEMPLATES)}). Default: standard.",
    )
    parser.add_argument("--output", "-o", default="README.md", help="Output file path. Default: README.md.")
    parser.add_argument("--preview", action="store_true", help="Print Markdown to stdout without writing a file.")
    parser.add_argument("--force", "-f", action="store_true", help="Overwrite output file if it already exists.")
    parser.add_argument("--name", help="Project name.")
    parser.add_argument("--description", help="One-line project description.")
    parser.add_argument("--stack", help="Tech stack summary.")
    parser.add_argument("--features", help="Comma-separated list of features.")
    parser.add_argument("--install", help="Install command(s).")
    parser.add_argument("--usage", help="Usage command/example.")
    parser.add_argument("--license", dest="license_name", help=f"License ({', '.join(VALID_LICENSES)}).")
    return parser


def _input_on_stderr(prompt: str) -> str:
    print(prompt, end="", file=sys.stderr, flush=True)
    return input()


def _prompt(label: str, default: str, input_fn: Callable[[str], str]) -> str:
    raw = input_fn(f"{label} [{default}]: ").strip()
    return raw if raw else default


def _collect_interactive(defaults: ProjectConfig, input_fn: Callable[[str], str]) -> ProjectConfig:
    name = _prompt("Project name", defaults.name, input_fn)
    description = _prompt("One-line description", defaults.description, input_fn)
    stack = _prompt("Tech stack", defaults.stack, input_fn)
    features_raw = _prompt("Features (comma-separated)", ", ".join(defaults.features), input_fn)
    install = _prompt("Install command", defaults.install, input_fn)
    usage = _prompt("Usage example", defaults.usage, input_fn)
    license_prompt = f"License ({'/'.join(VALID_LICENSES)})"
    license_name = _prompt(license_prompt, defaults.license, input_fn)

    return ProjectConfig(
        name=name,
        description=description,
        stack=stack,
        features=[f.strip() for f in features_raw.split(",") if f.strip()],
        install=install,
        usage=usage,
        license=license_name,
    )


def main(
    argv: list[str] | None = None,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    default_dir_name = Path.cwd().name or "my-project"
    defaults = ProjectConfig(
        name=args.name if args.name is not None else default_dir_name,
        description=args.description if args.description is not None else "A small, useful open-source project.",
        stack=args.stack if args.stack is not None else "Python 3.11",
        features=(
            [f.strip() for f in args.features.split(",") if f.strip()]
            if args.features is not None
            else ["Fast and zero-dependency", "Simple CLI interface"]
        ),
        install=args.install if args.install is not None else "pip install .",
        usage=args.usage if args.usage is not None else f"{args.name or default_dir_name} --help",
        license=args.license_name if args.license_name is not None else "MIT",
    )

    if args.template not in TEMPLATES:
        print(f"Error: Unknown template '{args.template}'. Choose from: {', '.join(TEMPLATES)}.", file=sys.stderr)
        return 2

    if args.yes:
        config = defaults
    else:
        try:
            prompt_input = _input_on_stderr if args.preview and input_fn is input else input_fn
            config = _collect_interactive(defaults, prompt_input)
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.", file=sys.stderr)
            return 1

    try:
        custom = args.template_file.read_text(encoding="utf-8") if args.template_file else None
        content = render_readme(config, template=args.template, custom_template=custom)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.preview:
        sys.stdout.write(content)
        return 0

    out_path = Path(args.output)
    if out_path.exists() and not args.force:
        print(
            f"Error: '{out_path}' already exists. Pass --force to overwrite.",
            file=sys.stderr,
        )
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print_fn(f"Generated {out_path} using '{args.template_file or args.template}' template.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
