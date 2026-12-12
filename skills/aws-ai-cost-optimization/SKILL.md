---
name: aws-ai-cost-optimization
description: Reduce and control the cost of AI workloads on AWS across Bedrock, SageMaker, and supporting services. Use when estimating, budgeting, or optimizing AI spend.
---

# AWS AI Cost Optimization

## When to use

Reduce and control the cost of AI workloads on AWS across Bedrock, SageMaker, and supporting services. Use when estimating, budgeting, or optimizing AI spend.

## Steps

1. Measure first: tag resources and enable cost allocation tags, then break down spend by model, team, and application.
2. Right-size the model. Use smaller models for classification and extraction, and larger ones only where quality tests require them.
3. Reduce tokens: shorten prompts, cap `maxTokens`, and use prompt caching for repeated context.
4. Use batch inference for offline workloads and Provisioned Throughput only for steady high volume.
5. Cache frequent answers (for example in ElastiCache or DynamoDB) keyed by normalized question.
6. For SageMaker, use autoscaling, serverless or async endpoints for spiky traffic, Savings Plans, and shut down idle notebooks and endpoints.
7. Set AWS Budgets alerts and Cost Anomaly Detection on AI services.

## Example

```bash
aws ce get-cost-and-usage --time-period Start=2025-01-01,End=2025-02-01 \
  --granularity MONTHLY --metrics UnblendedCost \
  --filter '{"Tags":{"Key":"project","Values":["genai"]}}'
```
