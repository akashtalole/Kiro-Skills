# AEGIS implementation guide

AEGIS, **Attested Evidence-Governed Infrastructure Safety**, is a reference architecture for bounded AWS change automation. It allows AI to challenge a plan without allowing AI to authorize or execute that plan.

The deployable implementation is under `automations/aegis-change-fabric/`.

## What is implemented

| Capability | Status | Implementation |
|---|---|---|
| Event ingestion | Implemented | EventBridge rule for `source=aegis.change` and `detail-type=ChangeRequest` |
| Immutable plan | Implemented | Normalized JSON and canonical SHA-256 digest |
| AI challenge | Implemented, optional | Amazon Bedrock Converse API; may raise risk or veto only |
| Deterministic policy | Implemented | Versioned scoring in `policy.py` |
| Human approval | Implemented | Step Functions callback, IAM-authorized API Gateway route, 30-minute expiry |
| Plan attestation | Implemented | Asymmetric AWS KMS signature using `RSASSA_PSS_SHA_256` |
| Execution | Implemented for one adapter | Revoke one exact public TCP ingress rule from one security group |
| Independent proof | Implemented | Re-read the security group and prove the rule is absent |
| Compensation | Implemented | Re-authorize the snapshotted rule when verification fails |
| Idempotency ledger | Implemented | DynamoDB conditional writes keyed by `requestId` |
| FinOps, AI quality, resilience and organization adapters | Design only | Adapter specifications, not deployable executors |
| Cross-account and cross-Region operation | Not implemented | Explicitly rejected by the planner |

## Guide map

- [Architecture and state flow](architecture.md)
- [Deployment and initial configuration](deployment.md)
- [Request schema and policy reference](request-policy.md)
- [Approval and operations runbook](operations.md)
- [Security and threat model](security.md)
- [Adapter development guide](adapters.md)
- [Observability and audit](observability.md)
- [Cost, quotas and capacity planning](cost-quotas.md)
- [Troubleshooting](troubleshooting.md)
- [Production-readiness checklist](production-readiness.md)
- [Research references](research.md)

## Design principles

### AI is advisory

Bedrock receives the immutable plan and returns concerns, checks, a risk increment and an optional veto. The deterministic policy clamps the increment to `0-30`. No model output can reduce risk, change a target, add permissions or choose an AWS API.

### Authorization is deterministic

The policy function returns one of four decisions:

- `SIMULATE`: evaluate without mutation;
- `AUTO`: execute a low-risk request;
- `APPROVAL`: wait for an IAM-authenticated decision;
- `DENY`: stop the workflow.

### Execution is capability-bounded

The executor contains a fixed operation. It does not accept an AWS service name, API action, shell command, Lambda ARN or SSM document from the request.

### Success requires proof

The EC2 write response is not treated as success. A separate verifier reads the security group and checks the declared postcondition. Failed proof invokes compensation.

### Failure is explicit

Expired plans, altered hashes, invalid signatures, reused request IDs with different content, unsupported changes, stale approvals and failed postconditions stop the workflow. A stopped workflow is not silently converted to success.

## Intended use

Use AEGIS as a pattern and sandbox reference when designing:

- Security Hub or AWS Config remediation;
- bounded non-production FinOps actions;
- last-known-good rollback for AI configurations;
- resilience experiments confined to a failure cell;
- delegated multi-account runbooks.

Do not deploy the reference directly into production without completing the [production-readiness checklist](production-readiness.md), adapting IAM and networking to the organization, and proving rollback in an isolated account.
