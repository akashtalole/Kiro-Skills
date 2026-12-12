# Kiro-Skills

Kiro skills for enterprise AWS cloud AI use cases, with a MkDocs Material site published to GitHub Pages.

## Skills

See [skills/README.md](skills/README.md). The flagship `aws-aegis-autonomous-operations` skill includes a deployable, proof-carrying AWS change fabric under [`automations/aegis-change-fabric/`](automations/aegis-change-fabric/). Other skills cover Bedrock applications and RAG, SageMaker MLOps, AI governance, cost optimization, and serverless AI architecture.

The deployable implementation is documented in the [complete AEGIS guide](docs/aegis/index.md), including architecture, deployment, schemas, exact risk policy, approvals, operations, threat model, adapter design, observability, troubleshooting and production readiness.

## Local preview

```bash
pip install -r requirements.txt
mkdocs serve
```

## GitHub Pages

In the repository settings, under Pages, set Source to "GitHub Actions". Pushes to `main` run `.github/workflows/docs.yml` and deploy the site to https://akashtalole.github.io/Kiro-Skills/.
