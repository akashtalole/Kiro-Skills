---
name: aws-serverless-ai-architecture
description: Design serverless AI architectures on AWS using API Gateway, Lambda, Step Functions, EventBridge, and Bedrock. Use for scalable event-driven AI workflows.
---

# Serverless AI Architecture on AWS

## When to use

Design serverless AI architectures on AWS using API Gateway, Lambda, Step Functions, EventBridge, and Bedrock. Use for scalable event-driven AI workflows.

## Steps

1. Identify the interaction pattern: synchronous API, streaming, or asynchronous batch.
2. For synchronous APIs use API Gateway or Lambda function URLs with response streaming, plus Cognito or IAM authorization.
3. For multi-step workflows use Step Functions with the Bedrock `InvokeModel` service integration, retries, and a `Catch` path.
4. For async work use SQS or EventBridge to decouple producers from Bedrock, with a dead-letter queue and idempotency keys.
5. Store state in DynamoDB and documents in S3. Trigger processing from S3 events.
6. Set Lambda timeouts above model latency, and reserve concurrency to respect Bedrock quotas.
7. Define everything in infrastructure as code (AWS CDK or SAM) and add X-Ray tracing.

## Example

```text
Client -> API Gateway -> Lambda -> Bedrock
                         |-> DynamoDB (state)
                         |-> SQS -> Step Functions -> Bedrock (batch)
```
