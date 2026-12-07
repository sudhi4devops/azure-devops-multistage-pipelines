import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from validate_templates import validate  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_repository_pipelines_are_valid():
    assert validate(REPO / "pipelines") == []


def test_detects_missing_template(tmp_path):
    write(tmp_path / "main.yml", "steps:\n  - template: nope.yml\n")
    errors = validate(tmp_path)
    assert any("not found" in e for e in errors)


def test_detects_missing_required_and_unknown_parameter(tmp_path):
    write(
        tmp_path / "t.yml",
        "parameters:\n  - name: env\n    type: string\nsteps:\n  - script: echo hi\n",
    )
    write(tmp_path / "main.yml", "steps:\n  - template: t.yml\n    parameters:\n      typo: x\n")
    errors = validate(tmp_path)
    assert any("missing required parameter 'env'" in e for e in errors)
    assert any("undeclared parameter 'typo'" in e for e in errors)
