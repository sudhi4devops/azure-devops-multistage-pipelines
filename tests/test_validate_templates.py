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


def test_container_pipeline_uses_container_build_template():
    import yaml

    doc = yaml.safe_load((REPO / "pipelines" / "container-pipeline.yml").read_text())
    jobs = [j for stage in doc["stages"] for j in stage.get("jobs", [])]
    calls = [j for j in jobs if j.get("template") == "templates/jobs/container-build.yml"]
    assert len(calls) == 1
    params = calls[0]["parameters"]
    assert params["pushImage"].startswith("${{ ne(variables['Build.Reason'], 'PullRequest')")


def test_container_build_template_scans_before_push():
    import yaml

    doc = yaml.safe_load((REPO / "pipelines" / "templates" / "jobs" / "container-build.yml").read_text())
    steps = doc["jobs"][0]["steps"]
    names = [s.get("displayName", "") if isinstance(s, dict) else "" for s in steps]
    scan = next(i for i, n in enumerate(names) if n.startswith("Vulnerability scan (Trivy"))
    push_block = next(
        i for i, s in enumerate(steps) if isinstance(s, dict) and any("pushImage" in k for k in s)
    )
    assert scan < push_block
