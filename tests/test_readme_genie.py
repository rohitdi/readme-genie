"""Tests for readme-genie."""

from pathlib import Path
import pytest

from readme_genie.cli import main
from readme_genie.templates import ProjectConfig, TEMPLATES, VALID_LICENSES, render_readme


def test_render_all_templates():
    cfg = ProjectConfig(
        name="cool-tool",
        description="Does one thing well.",
        stack="Python",
        features=["Fast", "Tested"],
        install="pip install cool-tool",
        usage="cool-tool run",
        license="MIT",
    )
    for tmpl in TEMPLATES:
        output = render_readme(cfg, template=tmpl)
        assert "# cool-tool" in output
        assert "Does one thing well." in output
        assert "pip install cool-tool" in output
        assert "cool-tool run" in output
        assert "## License" in output

    detailed = render_readme(cfg, template="detailed")
    assert "## Roadmap" in detailed
    assert "## Contributing" in detailed


def test_license_variants_and_none():
    for lic in VALID_LICENSES:
        cfg = ProjectConfig(name="demo", license=lic)
        output = render_readme(cfg)
        if lic == "none":
            assert "## License" not in output
        else:
            assert f"Distributed under the {lic} License" in output


def test_validation_errors():
    with pytest.raises(ValueError, match="empty"):
        render_readme(ProjectConfig(name="   "))
    with pytest.raises(ValueError, match="Unknown template"):
        render_readme(ProjectConfig(name="demo"), template="fancy")
    with pytest.raises(ValueError, match="Unsupported license"):
        render_readme(ProjectConfig(name="demo", license="BSD-99"))


def test_cli_yes_defaults_and_overrides(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out_file = tmp_path / "OUT.md"
    code = main(
        [
            "--yes",
            "--template",
            "standard",
            "--output",
            str(out_file),
            "--name",
            "alpha-app",
            "--description",
            "Alpha CLI utility",
            "--stack",
            "Python 3.11",
            "--features",
            "Zero deps, Fast CLI",
            "--license",
            "Apache-2.0",
        ]
    )
    assert code == 0
    text = out_file.read_text(encoding="utf-8")
    assert "# alpha-app" in text
    assert "- Zero deps" in text
    assert "- Fast CLI" in text
    assert "Apache-2.0" in text


def test_cli_refuses_overwrite_without_force(tmp_path: Path, capsys):
    target = tmp_path / "README.md"
    target.write_text("existing content", encoding="utf-8")

    code = main(["--yes", "--name", "new-name", "--output", str(target)])
    assert code == 1
    assert "already exists" in capsys.readouterr().err
    assert target.read_text(encoding="utf-8") == "existing content"


def test_cli_allows_overwrite_with_force(tmp_path: Path):
    target = tmp_path / "README.md"
    target.write_text("existing content", encoding="utf-8")

    code = main(["--yes", "--force", "--name", "forced-app", "--output", str(target)])
    assert code == 0
    assert "# forced-app" in target.read_text(encoding="utf-8")


def test_cli_interactive_prompts(tmp_path: Path):
    target = tmp_path / "INTERACTIVE.md"
    answers = iter([
        "prompted-pkg",
        "Generated via prompts",
        "Python 3.11",
        "One, Two",
        "pip install prompted-pkg",
        "prompted-pkg --version",
        "GPL-3.0",
    ])
    printed = []
    code = main(
        ["--output", str(target), "--template", "minimal"],
        input_fn=lambda _: next(answers),
        print_fn=printed.append,
    )
    assert code == 0
    text = target.read_text(encoding="utf-8")
    assert "# prompted-pkg" in text
    assert "GPL-3.0" in text
    assert any("INTERACTIVE.md" in line for line in printed)


def test_cli_invalid_template_and_license(tmp_path: Path, capsys):
    target = tmp_path / "BAD.md"
    assert main(["--yes", "--template", "unknown", "--output", str(target)]) == 2
    assert "Unknown template" in capsys.readouterr().err

    assert main(["--yes", "--license", "WTFPL", "--output", str(target)]) == 2
    assert "Unsupported license" in capsys.readouterr().err


def test_custom_template_file(tmp_path):
    template = tmp_path / "custom.md"
    template.write_text("# ${name}\n\n$features\n\nCost: $$5\n", encoding="utf-8")
    out = tmp_path / "generated.md"
    assert main(["--yes", "--template-file", str(template), "--output", str(out),
                 "--name", "Example", "--features", "One, Two"]) == 0
    assert out.read_text(encoding="utf-8") == "# Example\n\n- One\n- Two\n\nCost: $5\n"


def test_custom_template_errors_preserve_output(tmp_path, capsys):
    template = tmp_path / "custom.md"
    out = tmp_path / "generated.md"
    out.write_text("original", encoding="utf-8")
    args = ["--yes", "--template-file", str(template), "--output", str(out), "--force"]
    assert main(args) == 2
    assert "custom.md" in capsys.readouterr().err
    template.write_text("$unknown", encoding="utf-8")
    assert main(args) == 2
    assert "unknown" in capsys.readouterr().err
    assert out.read_text(encoding="utf-8") == "original"


@pytest.mark.parametrize("license_metadata", ['"Apache-2.0"', '{text = "Apache-2.0"}'])
def test_from_pyproject_supplies_prompt_defaults(tmp_path, monkeypatch, license_metadata):
    monkeypatch.chdir(tmp_path)
    Path("pyproject.toml").write_text(
        '[project]\nname = "sample-package"\ndescription = "From metadata"\n'
        f'license = {license_metadata}\n', encoding="utf-8",
    )
    prompts = []
    assert main(["--from-pyproject"], input_fn=lambda prompt: prompts.append(prompt) or "") == 0
    readme = Path("README.md").read_text(encoding="utf-8")
    assert prompts[0] == "Project name [sample-package]: "
    assert "# sample-package" in readme
    assert "From metadata" in readme
    assert "sample-package --help" in readme
    assert "Apache-2.0 License" in readme


def test_from_pyproject_keeps_overrides_and_omits_unsupported_license(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("pyproject.toml").write_text(
        '[project]\nname = "metadata"\ndescription = "Metadata description"\nlicense = "BSD-3-Clause"\n',
        encoding="utf-8",
    )
    assert main(["--yes", "--from-pyproject", "--name", "override",
                 "--description", "Override description"]) == 0
    readme = Path("README.md").read_text(encoding="utf-8")
    assert "# override" in readme
    assert "Override description" in readme
    assert "override --help" in readme
    assert "## License" not in readme
    assert main(["--yes", "--from-pyproject", "--force", "--license", "MIT"]) == 0
    assert "MIT License" in Path("README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("contents", [None, "[project"])
def test_from_pyproject_reports_input_errors_without_writing(tmp_path, monkeypatch, capsys, contents):
    monkeypatch.chdir(tmp_path)
    if contents is not None:
        Path("pyproject.toml").write_text(contents, encoding="utf-8")
    assert main(["--yes", "--from-pyproject"]) == 2
    assert "pyproject.toml" in capsys.readouterr().err
    assert not Path("README.md").exists()
