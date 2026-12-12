# AEGIS Autonomous Operations on AWS

AEGIS is a safety pattern for AWS automation where AI may recommend a change but cannot authorize it. Deterministic policy, IAM, KMS attestation, live-state verification, and compensation remain separate controls.

## Control flow

1. Define a measurable postcondition from live AWS state.
2. Accept versioned evidence with source, time, confidence, owner, and environment.
3. Normalize an immutable plan and calculate its canonical SHA-256 digest.
4. Let an optional Bedrock challenger find risks. The model can increase risk or veto, never decrease risk or change the target.
5. Apply deterministic policy and return `SIMULATE`, `AUTO`, `APPROVAL`, or `DENY`.
6. Sign authorized plan digests with an asymmetric KMS key.
7. Verify the signature, snapshot live state, and invoke one allowlisted adapter.
8. Independently verify the postcondition.
9. Compensate from the snapshot if verification fails.
10. Preserve the plan hash, policy, approver, execution, proof, and compensation result.

## Enterprise lanes

| Lane | Evidence | Bounded action | Independent proof |
|---|---|---|---|
| Security | Security Hub and Config | Approved SSM runbook or narrow SDK adapter | Config and service state are compliant |
| FinOps | Cost anomaly, tags, utilization, commitments | Schedule or cap non-production capacity | Health remains valid and forecast falls |
| AI quality | Bedrock evaluation regression | Switch to last-known-good model/prompt/RAG version | Quality, safety, latency, and cost gates pass |
| Resilience | Resilience Hub assessment | Pre-approved FIS experiment in one cell | Recovery meets RTO/RPO |
| Organization governance | Aggregated findings and policy drift | Organization Config pack or delegated runbook | Every target account reports compliant |

## Non-negotiable constraints

- Do not expose arbitrary `service/action/parameters` execution.
- Do not let an AI score reduce deterministic risk.
- Do not treat a successful API response as proof.
- Do not execute without a tested compensation path.
- Do not send Step Functions callback tokens in email or chat notifications.
- Do not run routine automations from the Organizations management account.

## Deployable implementation

See the [complete AEGIS implementation guide](../aegis/index.md) and [`automations/aegis-change-fabric/`](https://github.com/akashtalole/Kiro-Skills/tree/main/automations/aegis-change-fabric). The first adapter safely handles one exact public TCP ingress rule on one security group. Simulation is the default.

The implementation includes:

- EventBridge request ingestion;
- a Step Functions Standard workflow;
- a constrained optional Bedrock adversarial review;
- deterministic risk policy;
- an IAM-protected task-token approval broker;
- KMS-signed plan digests;
- a signature-verifying EC2 executor;
- DynamoDB idempotency and evidence ledger;
- live-state verification and compensating rollback.

## Research references

- [Automated Reasoning checks in Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html)
- [AgentCore temporal policies](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html)
- [AWS Config proactive evaluation](https://docs.aws.amazon.com/config/latest/developerguide/evaluate-config_turn-on-proactive-rules.html)
- [CloudFormation Hooks concepts](https://docs.aws.amazon.com/cloudformation-cli/latest/hooks-userguide/hooks-concepts.html)
- [Step Functions human approval](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html)
- [Resilience Hub and FIS testing](https://docs.aws.amazon.com/resilience-hub/latest/userguide/testing.html)
- [Security Hub with Organizations](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-accounts-orgs.html)
- [Agent cost governance](https://docs.aws.amazon.com/wellarchitected/latest/agentic-ai-lens/agentcost07.html)

Content derived from these sources was rephrased for compliance with licensing restrictions.
