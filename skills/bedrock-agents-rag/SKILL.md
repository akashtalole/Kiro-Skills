---
name: bedrock-agents-rag
description: Design retrieval augmented generation and agents using Amazon Bedrock Knowledge Bases and Bedrock Agents. Use when grounding answers in enterprise documents or orchestrating tool calls.
---

# Bedrock Agents and RAG with Knowledge Bases

## When to use

Design retrieval augmented generation and agents using Amazon Bedrock Knowledge Bases and Bedrock Agents. Use when grounding answers in enterprise documents or orchestrating tool calls.

## Steps

1. Inventory data sources (S3, Confluence, SharePoint, web). Classify each for sensitivity and access rules.
2. Create an S3 bucket with versioning and SSE-KMS for source documents.
3. Create a Knowledge Base. Choose an embedding model and a vector store (OpenSearch Serverless, Aurora PostgreSQL with pgvector, or S3 Vectors).
4. Tune chunking (fixed, hierarchical, or semantic) and test retrieval quality with `retrieve` before generation.
5. Query with `retrieve_and_generate` for simple RAG, or `retrieve` plus your own prompt for control. Return citations to users.
6. For multi-step tasks, create a Bedrock Agent with action groups backed by Lambda and an OpenAPI schema. Scope the agent role to least privilege.
7. Schedule ingestion syncs and monitor ingestion job failures.
8. Apply metadata filters to enforce per-user or per-team document access.

## Example

```python
agent = boto3.client("bedrock-agent-runtime")
resp = agent.retrieve_and_generate(
    input={"text": question},
    retrieveAndGenerateConfiguration={
        "type": "KNOWLEDGE_BASE",
        "knowledgeBaseConfiguration": {"knowledgeBaseId": KB_ID, "modelArn": MODEL_ARN},
    },
)
```
