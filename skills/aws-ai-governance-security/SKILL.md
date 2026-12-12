---
name: aws-ai-governance-security
description: Apply security and governance controls to enterprise AWS AI workloads, including IAM, Bedrock Guardrails, VPC endpoints, KMS, and audit logging. Use for security reviews and compliance of AI systems.
---

# AI Governance and Security on AWS

## When to use

Apply security and governance controls to enterprise AWS AI workloads, including IAM, Bedrock Guardrails, VPC endpoints, KMS, and audit logging. Use for security reviews and compliance of AI systems.

## Steps

1. Use IAM roles with least privilege. Allow only the required `bedrock:InvokeModel` or `bedrock:Converse` actions on specific model ARNs, and deny others with service control policies.
2. Create Bedrock Guardrails for content filters, denied topics, word filters, sensitive information (PII) masking, and contextual grounding checks.
3. Keep traffic private with interface VPC endpoints (`bedrock-runtime`, `bedrock-agent-runtime`) and endpoint policies.
4. Encrypt data at rest with customer managed KMS keys for S3, vector stores, and SageMaker volumes. Restrict key policies to the workload roles.
5. Enable model invocation logging to S3 or CloudWatch Logs with encryption and a retention policy. Enable CloudTrail for Bedrock API calls.
6. Use AWS Config and Security Hub to detect drift, such as public buckets or unencrypted endpoints.
7. Document each model's purpose, data sources, risks, and owner. Require human review for high-impact decisions.

## Example

```json
{
  "Effect": "Allow",
  "Action": ["bedrock:InvokeModel", "bedrock:Converse"],
  "Resource": "arn:aws:bedrock:us-east-1::foundation-model/MODEL_ID"
}
```
