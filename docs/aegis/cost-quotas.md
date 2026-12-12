# Cost, quotas and capacity planning

AEGIS is serverless, but it is not free. Estimate costs in the deployment Region with the current AWS Pricing Calculator and service pricing pages before production use.

## Cost drivers

| Service | Main cost unit | AEGIS driver |
|---|---|---|
| Step Functions Standard | State transitions | States, retries, catches, approvals and compensation |
| Lambda | Requests and duration | Planner, advisor, policy, approval, signing, execution, verification and rollback |
| DynamoDB | Reads, writes, storage, backups | Ledger transitions, consistent reads and retained history |
| KMS | Key storage and API requests | One asymmetric key plus Sign and Verify calls |
| API Gateway REST API | Requests and data transfer | Approval and rejection calls |
| SNS | Publishes and deliveries | Approval notifications |
| CloudWatch | Logs, metrics, alarms and retention | State-machine and Lambda telemetry |
| EventBridge | Published and matched events | Change requests and future lifecycle exports |
| Amazon Bedrock | Model input and output | Optional challenger prompt and response tokens |
| CloudTrail/S3 | Event delivery and storage | Audit retention and organization trail |

Current prices vary by Region and change over time. Use the official [Step Functions pricing](https://aws.amazon.com/step-functions/pricing/), [API Gateway pricing](https://aws.amazon.com/api-gateway/pricing/), [Lambda pricing](https://aws.amazon.com/lambda/pricing/), [DynamoDB pricing](https://aws.amazon.com/dynamodb/pricing/on-demand/), [KMS pricing](https://aws.amazon.com/kms/pricing/), [CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/), and [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) pages.

## Per-request estimation

Estimate each workflow class separately.

### Simulation

```text
EventBridge event
+ planner Lambda
+ optional Bedrock invocation
+ policy Lambda
+ DynamoDB writes/reads
+ Step Functions transitions
+ logs and metrics
```

Simulation does not invoke KMS signing, the approval API, EC2 mutation, verification or compensation.

### Automatic execution

```text
simulation path
+ attestor Lambda and KMS Sign
+ executor Lambda and KMS Verify
+ EC2 read/write APIs
+ verifier Lambda
+ additional transitions and ledger writes
```

### Approved execution

```text
automatic execution path
+ approval-request Lambda
+ SNS delivery
+ callback wait duration
+ API Gateway request
+ approval-decision Lambda
+ expiry Lambda when timed out
```

### Failed verification

```text
execution path
+ verifier error/failure handling
+ compensator Lambda
+ EC2 restore call
+ failure telemetry and incident evidence
```

Bedrock is likely the most variable per-request component because token volume and model choice affect cost. Keep the challenger prompt bounded and avoid sending unnecessary evidence text.

## Cost controls

- Keep Bedrock disabled until deterministic workflows are validated.
- Limit evidence-source strings and model output tokens.
- Use low-cardinality metrics.
- Apply log retention intentionally.
- Archive older audit records to the approved storage tier.
- Set budgets and anomaly detection for the automation account.
- Tag the stack and supported resources with owner, environment, system and cost-center tags.
- Alarm on unexpected request volume, retries and Bedrock fallback loops.
- Require approval before increasing adapter fan-out or enabling more Regions.

Do not reduce audit retention solely to meet a cost target without security and compliance approval.

## Quotas to review

Before scaling, review current Service Quotas for:

- Step Functions executions, open executions, state-transition throttling and execution history;
- Lambda concurrency, burst concurrency and deployment package limits;
- API Gateway request rate and integration timeout;
- DynamoDB account/table throughput and backup limits;
- KMS request rates;
- EventBridge PutEvents and target invocation rates;
- SNS publish and delivery rates;
- Bedrock model quotas and regional availability;
- CloudWatch Logs ingestion and API rates;
- EC2 security-group API throttling.

Do not assume a quota from another account or Region applies. Query Service Quotas and service-specific quotas during deployment readiness review.

## Capacity model

For each adapter, define:

- peak incoming requests per second;
- percentage of simulations, denials, approvals and executions;
- average and maximum approval wait;
- Lambda duration and concurrency by component;
- Bedrock tokens per challenge;
- expected retries and failure rate;
- DynamoDB reads/writes per state transition;
- log bytes per request;
- audit retention duration;
- target-service API rate.

Use those values for load testing in a sandbox. Protect target services with reserved concurrency, EventBridge filtering, policy limits and explicit adapter fan-out rather than relying only on account quotas.

## Runaway-cost scenarios

| Scenario | Prevention |
|---|---|
| Detector emits duplicate unique IDs continuously | Event-rate alarm, detector circuit breaker and producer IAM limits |
| Bedrock response repeatedly fails parsing | Fallback metric alarm and model kill switch |
| Approval notifications flood operators | Per-adapter rate policy and notification alarm |
| Verifier retries against a degraded service | Bounded retries and dead-letter/incident path |
| High-cardinality custom metrics | Reviewed metric dimensions |
| Logs include full model payloads | Structured redacted logging and sampling |
| Multi-account expansion multiplies calls | Batch limits, OU canaries and account-level budgets |

## Retained-resource cost

The signing key and ledger use retain policies. Deleting the CloudFormation stack does not stop their storage cost. Maintain an inventory of retained resources and an approved archival/deletion process.

Content based on linked AWS pricing material was rephrased for compliance with licensing restrictions.
