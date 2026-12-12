# Kiro-Skills

Kiro skills for enterprise AWS cloud AI use cases, with a MkDocs Material site published to GitHub Pages.

## Skills

See [skills/README.md](skills/README.md). Included: `bedrock-genai-app`, `bedrock-agents-rag`, `sagemaker-mlops`, `aws-ai-governance-security`, `aws-ai-cost-optimization`, `aws-serverless-ai-architecture`.

## Local preview

```bash
pip install -r requirements.txt
mkdocs serve
```

## GitHub Pages

In the repository settings, under Pages, set Source to "GitHub Actions". Pushes to `main` run `.github/workflows/docs.yml` and deploy the site to https://akashtalole.github.io/Kiro-Skills/.
