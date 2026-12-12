---
name: sagemaker-mlops
description: Set up MLOps on Amazon SageMaker with Pipelines, Model Registry, and managed endpoints. Use when training, deploying, and monitoring custom or fine-tuned models.
---

# SageMaker MLOps

## When to use

Set up MLOps on Amazon SageMaker with Pipelines, Model Registry, and managed endpoints. Use when training, deploying, and monitoring custom or fine-tuned models.

## Steps

1. Define the model objective, metrics, and approval criteria before writing pipeline code.
2. Use SageMaker Pipelines for processing, training, evaluation, and conditional registration steps. Store the pipeline definition in version control.
3. Register each candidate in the Model Registry with metrics and a `PendingManualApproval` status.
4. Deploy approved models through CI/CD (CodePipeline or GitHub Actions) to a real-time, serverless, or async endpoint based on traffic shape.
5. Enable Model Monitor for data quality and drift, and Clarify for bias and explainability where required.
6. Run training in a VPC with private subnets and encrypted volumes. Use managed spot training for cost savings on interruptible jobs.
7. Tag every resource with owner, project, and cost center.

## Example

```python
from sagemaker.workflow.pipeline import Pipeline

pipeline = Pipeline(name="churn-pipeline", steps=[process, train, evaluate, register])
pipeline.upsert(role_arn=ROLE_ARN)
```
