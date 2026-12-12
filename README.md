# Azure DevOps Multi-Stage Pipelines — Reusable YAML Templates

![ci](https://github.com/sudhi4devops/azure-devops-multistage-pipelines/actions/workflows/ci.yml/badge.svg)
![Azure DevOps](https://img.shields.io/badge/Azure%20DevOps-YAML%20pipelines-0078D7?logo=azuredevops)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python)

A production-style **Azure DevOps (ADO)** CI/CD setup for a Python web API deployed to **Azure App Service**.
Everything is built from **reusable templates** (stages → jobs → steps), so a new service gets the full
pipeline in about 30 lines of YAML.

## Pipeline flow

```mermaid
flowchart LR
  A[Commit / PR] --> B[Build<br/>ruff · pytest · coverage · package]
  B --> C[Security<br/>pip-audit · bandit · gitleaks]
  C --> D[Deploy dev<br/>smoke test]
  D --> E[Deploy staging<br/>main branch only]
  E --> F{Manual approval<br/>ADO environment check}
  F --> G[Deploy prod<br/>to staging slot]
  G --> H[Smoke test slot] --> I[Swap slot → production<br/>zero downtime] --> J[Smoke test prod]
```

## What it shows

| Practice | Implementation |
|---|---|
| **Template-driven pipelines** (DRY) | `pipelines/templates/{stages,jobs,steps}` |
| Per-environment config via **variable templates** | `pipelines/variables/{dev,staging,prod}.yml` |
| **Quality gates**: lint, unit tests, coverage, published test results | `templates/jobs/build.yml` |
| **Shift-left security**: dependency CVEs, SAST, secret scanning | `templates/steps/security-scan.yml` |
| **Deployment jobs + ADO Environments** with approvals & history | `templates/jobs/deploy-webapp.yml` |
| **Blue/green release** with App Service deployment slots | `useSlotSwap: true` for prod |
| Automated **smoke tests** with retries after every deploy | `templates/steps/smoke-test.yml` |
| PRs run build + security only; deploys only from `main` | stage `condition`s |
| **Infrastructure pipeline**: Terraform plan → approval → apply the saved plan | `pipelines/infra-pipeline.yml` |
| **Container build-and-scan** job template: Docker build → **Trivy** gate (HIGH/CRITICAL) → push to **ACR**; PRs scan but never push | `templates/jobs/container-build.yml`, `pipelines/container-pipeline.yml` |
| Pipelines validated **before merge** (custom linter + yamllint) | `tools/validate_templates.py`, `.github/workflows/ci.yml` |

## Layout

```
pipelines/
├── azure-pipelines.yml          # application CI/CD entry point
├── infra-pipeline.yml           # Terraform plan/apply pipeline
├── container-pipeline.yml       # container image build → Trivy scan → push to ACR
├── variables/                   # common + per-environment variables
└── templates/
    ├── stages/deploy-stage.yml
    ├── jobs/{build,deploy-webapp,container-build}.yml
    └── steps/{python-setup,security-scan,smoke-test}.yml
app/                             # sample Flask "orders-api" + tests + Dockerfile
tools/validate_templates.py      # static checker for template references/parameters
```

## Setting it up in Azure DevOps

1. Import this repo into an ADO project (or connect the GitHub repo).
2. Create **service connections** `sc-azure-dev`, `sc-azure-staging`, `sc-azure-prod` (workload identity federation recommended).
3. Create **environments** `orders-api-dev`, `orders-api-staging`, `orders-api-prod`; add an **Approvals** check to prod.
4. Create a pipeline from `pipelines/azure-pipelines.yml`.
5. For containers: create a **Docker Registry** service connection `sc-acr-orders` to your ACR and a pipeline from
   `pipelines/container-pipeline.yml`.

### Reusing the container template

```yaml
jobs:
  - template: templates/jobs/container-build.yml
    parameters:
      containerRegistry: sc-acr-myteam       # Docker Registry service connection
      acrLoginServer: acrmyteam.azurecr.io
      repository: my-service
      dockerfile: src/Dockerfile
      buildContext: src
      failOnSeverity: CRITICAL               # optional, default HIGH,CRITICAL
```

The Trivy report is published to the run's **Tests** tab. The image is only pushed when the scan passes, and
never on pull requests in `container-pipeline.yml`.

## Template validator

ADO only reports a bad template path or parameter when a run is queued. `tools/validate_templates.py` checks
every `template:` reference exists, that no undeclared parameter is passed and that every required parameter
is supplied, and it runs in GitHub Actions on every push.

```bash
pip install pyyaml
python tools/validate_templates.py pipelines
```

## License

MIT
