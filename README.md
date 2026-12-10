# readme-genie

Generate clean, structured `README.md` files from interactive prompts or CLI flags in seconds.

## Features

- Interactive prompt flow with sensible defaults (press Enter to accept).
- Non-interactive `--yes` mode with CLI flag overrides for scripts and scaffolds.
- Three built-in templates: `minimal`, `standard`, and `detailed`.
- Supports `MIT`, `Apache-2.0`, `GPL-3.0`, or `none` (omits license section).
- Refuses to overwrite existing files unless `--force` is passed.
- Zero runtime dependencies (Python 3.11+ standard library only).

![readme-genie demo](docs/demo.svg)

## Install

```bash
cd projects/readme-genie
python -m venv .venv
# On Windows: .venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

In a Python project, run `readme-genie --from-pyproject` to use `[project]`
metadata from `pyproject.toml` as prompt defaults. Add `--yes` to skip the
prompts. Explicit `--name`, `--description`, and `--license` flags take
precedence. If the metadata does not specify a supported license, the default
omits the license section.

Use `readme-genie --yes --template-file custom.md` to render your own Markdown. Available fields are `$name`, `$description`, `$stack`, `$features` (a Markdown list), `$install`, `$usage`, and `$license`. Write `$$` for a literal dollar sign.

Run interactively:

```bash
readme-genie
```

Generate immediately with defaults (`--yes`) or override fields:

```bash
readme-genie --yes \
  --name "sample-cli" \
  --description "A friendly sample project generated with readme-genie." \
  --stack "Python 3.11, Rich" \
  --features "Fast startup, Clean CLI flags, Zero config needed" \
  --install "pip install sample-cli" \
  --usage "sample-cli --help" \
  --template standard \
  --output examples/sample-readme.md \
  --force
```

Sample output (`examples/sample-readme.md`):

```markdown
# sample-cli

A friendly sample project generated with readme-genie.

**Tech Stack:** Python 3.11, Rich
...
```

## Running tests

```bash
pytest -q
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and commit guidelines.

### Good first issues

1. Add a `--from-pyproject` flag that reads project name, description, and license from `pyproject.toml` as prompt defaults.
2. Add a `--preview` flag that prints the generated Markdown to stdout without writing a file.

## Roadmap

- [ ] Auto-detect `package.json` / `pyproject.toml` metadata
- [ ] Badges generator option (CI, license, version)
- [ ] Optional config file (`.readmegenie.json`) for team defaults
