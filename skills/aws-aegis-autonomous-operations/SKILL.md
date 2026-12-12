---
name: aws-aegis-autonomous-operations
description: Design and implement bounded, evidence-governed AWS automations with deterministic policy, AI challenge reviews, KMS-attested plans, IAM approvals, postcondition proofs, and compensating rollback. Use for advanced enterprise cloud operations where an AI recommendation may lead to an AWS change.
---

# AEGIS Autonomous Operations on AWS

## Core rule

Never let one model or agent diagnose, authorize, and execute an AWS change. Treat model output as untrusted advice. Deterministic policy and IAM remain the authorization boundary.

## Workflow

1. **Define one postcondition.** State the live AWS fact that proves success, such as “the exact public ingress rule is absent.”
2. **Create a narrow adapter.** Allow one action type, one resource shape, one account/Region boundary, and explicit parameters. Reject arbitrary AWS API names and shell commands.
3. **Collect evidence.** Record detector IDs, observation time, confidence, resource owner, environment, and change ticket. Reject missing or future-dated evidence; raise risk for stale evidence.
4. **Build an immutable plan.** Normalize the request, calculate a canonical SHA-256 digest, and prevent reuse of the request ID for a different digest.
5. **Challenge the plan.** If Bedrock is used, constrain it to counterexamples, concerns, and checks. It may increase risk or veto. It must never lower risk, change a target, or grant permission.
6. **Apply deterministic policy.** Return exactly one decision: `SIMULATE`, `AUTO`, `APPROVAL`, or `DENY`. Production and cross-account changes require approval unless a formally reviewed exception says otherwise.
7. **Attest before mutation.** Sign the plan digest with an asymmetric KMS key. The executor must recompute the digest and verify the signature.
8. **Snapshot and execute.** Read live state immediately before the write. Use a least-privilege role dedicated to the adapter and an idempotency record.
9. **Prove the postcondition.** Query live service state independently of the write response. A successful API response is not proof of the intended state.
10. **Compensate.** If proof fails, restore from the snapshot. Verify the restored state and escalate if compensation fails.
11. **Preserve evidence.** Record plan hash, policy version, risk score, approver identity, API request IDs, verification, and compensation result in a separately governed audit path.

## Risk policy baseline

Increase risk for production, stale or low-confidence evidence, broad CIDRs, identity/network controls, many resources, cross-account operations, missing owner tags, weak rollback, active incidents, or an AI challenger concern. AI cannot subtract points.

Require human approval when any of these apply:

- production is targeted;
- identity, encryption, routing, data deletion, or account policy changes;
- expected blast radius exceeds one failure cell;
- rollback is slow, lossy, or untested;
- the deterministic score crosses the reviewed threshold.

Deny expired plans, altered digests, unsupported adapters, unknown resources, absent compensation, failed signatures, and AI vetoes that have not been resolved with new evidence.

## Enterprise automation lanes

### Security remediation

Ingest Security Hub and AWS Config findings through EventBridge. Start only approved SSM Automation documents or narrow SDK adapters. Prove compliance by re-reading Config or the underlying service. Never close the finding before proof succeeds.

### FinOps control

Correlate Cost Anomaly Detection with owner tags, utilization, commitments, and business calendars. Prefer scheduling or capacity caps over deletion. Account for Cost Anomaly Detection latency before calling a response “real time.”

### AI quality rollback

Gate Bedrock model, prompt, RAG, or guardrail changes on versioned evaluation datasets. Evaluate quality, safety, latency, and cost separately. Use an inference-profile or application configuration switch for rollback; never overwrite the last-known-good version.

### Resilience automation

Use Resilience Hub assessments to select a pre-approved FIS template. Confine experiments to a tagged non-production cell, define stop conditions with CloudWatch alarms, and prove recovery against RTO/RPO before promoting the pattern.

### Multi-account governance

Run orchestration from a delegated administrator or automation account. Assume purpose-built roles with external IDs and session tags. Use Organizations policies, Security Hub central configuration, and organization Config packs for preventive and detective controls. Keep the management account out of routine execution.

## Required output when designing an automation

Produce:

- event and plan schemas;
- trust boundaries and threat model;
- deterministic decision table;
- IAM permissions by component;
- idempotency and concurrency behavior;
- pre-change snapshot and compensation;
- live-state postcondition;
- approval path and timeout behavior;
- observability and audit fields;
- simulation and sandbox rollout procedure;
- explicit unsupported operations.

## Reference implementation

Use `automations/aegis-change-fabric/` as the deployable baseline. It includes EventBridge, Step Functions, Lambda, DynamoDB, KMS, SNS, an IAM-protected approval API, an optional Bedrock challenger, and a reversible EC2 security-group adapter.

Consult `docs/aegis/` for the complete architecture, deployment procedure, request schema, exact risk formula, approval and incident runbooks, threat model, adapter contract, observability plan, troubleshooting guide, research references, and production-readiness checklist. The machine-readable request schema is `automations/aegis-change-fabric/schemas/change-request.schema.json`.
