---
name: bedrock-genai-app
description: Build a generative AI application on Amazon Bedrock with model selection, the Converse API, streaming, and error handling. Use when creating chat, summarization, or content generation features on AWS.
---

# Bedrock GenAI Application

## When to use

Build a generative AI application on Amazon Bedrock with model selection, the Converse API, streaming, and error handling. Use when creating chat, summarization, or content generation features on AWS.

## Steps

1. Confirm the use case, latency target, data sensitivity, and the AWS Region. Check model access is enabled in the Bedrock console for that Region.
2. Pick a model by task, cost, and context window. Prefer an inference profile ID for cross-Region capacity.
3. Call the Converse API (`bedrock-runtime` `converse` or `converse_stream`) so the code is model-agnostic. Keep system prompts and inference parameters in configuration.
4. Stream responses for interactive UIs. Handle `ThrottlingException` with exponential backoff and jitter.
5. Attach a Bedrock Guardrail through `guardrailConfig` for any user-facing input or output.
6. Log request IDs, token counts, and latency to CloudWatch. Do not log raw prompts that contain personal data.
7. Add evaluation: a fixed prompt set with expected behaviors, run on each model or prompt change.

## Example

```python
import boto3

client = boto3.client("bedrock-runtime")
resp = client.converse(
    modelId=MODEL_ID,
    messages=[{"role": "user", "content": [{"text": prompt}]}],
    inferenceConfig={"maxTokens": 512, "temperature": 0.2},
)
text = resp["output"]["message"]["content"][0]["text"]
```
