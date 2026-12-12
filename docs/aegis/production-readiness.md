# Production-readiness checklist

The reference implementation is not production-ready by default. Record evidence for every applicable item.

## Ownership and governance

- [ ] Executive, service and technical owners are named.
- [ ] Adapter owner and on-call rotation are defined.
- [ ] Change-management and incident-management processes include AEGIS.
- [ ] Production approval is independent of event production and runtime administration.
- [ ] A risk acceptance exists for every known limitation.
- [ ] Data classification and retention requirements are documented.

## Scope and blast radius

- [ ] Every adapter has an explicit supported and unsupported list.
- [ ] Maximum resources, accounts and Regions per request are bounded.
- [ ] Production, management and security accounts have stricter policy.
- [ ] Protected tags and resources are denied.
- [ ] Active incidents and deployments can inhibit automation.
- [ ] Cross-account operation uses delegated roles, session tags and external IDs.

## Identity and access

- [ ] Runtime functions have separate least-privilege roles.
- [ ] Approvers have route-specific `execute-api:Invoke` only.
- [ ] Humans cannot assume executor, signer or callback roles.
- [ ] IAM Access Analyzer policy validation has no unresolved security errors.
- [ ] Permissions boundaries and SCPs constrain runtime roles.
- [ ] Break-glass access is monitored, time-bound and reviewed.
- [ ] CloudTrail alerts detect direct target changes outside approved paths.

## Data and cryptography

- [ ] Callback tokens use a dedicated secret store or tightly restricted table.
- [ ] No callback token appears in logs, notifications, traces or tickets.
- [ ] Customer-managed encryption keys and key policies are reviewed.
- [ ] Signing-key deletion and rotation strategy is documented.
- [ ] Ledger backup and restore are tested.
- [ ] Audit evidence exports to a separately administered account.
- [ ] Retention, legal hold and deletion procedures are approved.

## AI governance

- [ ] Model and Region are approved.
- [ ] Model version/configuration is recorded with every decision.
- [ ] Guardrails and invocation logging settings are reviewed.
- [ ] Adversarial datasets include prompt injection and malformed evidence.
- [ ] Model output cannot reduce deterministic risk.
- [ ] Model outage behavior is explicitly chosen: fallback, approval or deny.
- [ ] A model kill switch is tested.
- [ ] Quality, safety, latency and cost thresholds are monitored.

## Adapter correctness

- [ ] Request schema rejects unknown or unsafe values.
- [ ] Planner canonicalization and digest behavior are documented.
- [ ] Pre-change snapshot is complete enough for compensation.
- [ ] Mutation is idempotent.
- [ ] Verifier reads live state independently.
- [ ] Compensation uses only the snapshot and fixed adapter logic.
- [ ] Concurrency and duplicate-delivery behavior are tested.
- [ ] Partial failures and timeouts are tested.
- [ ] Service propagation behavior is included in verification timing.
- [ ] Manual restoration procedure exists.

## Deployment and supply chain

- [ ] Dependencies are pinned and scanned.
- [ ] SBOM and artifact signatures are retained.
- [ ] Branch protection and required reviews cover workflow and IAM files.
- [ ] CI validates Python, JSON, SAM, IAM and documentation.
- [ ] CloudFormation change sets require review.
- [ ] Console drift is detected and repaired through source.
- [ ] Sandbox and pre-production use the same reviewed artifact.
- [ ] Rollback of the deployment itself is tested.

## Observability

- [ ] Metrics distinguish simulation, approval, denial, execution, proof and rollback.
- [ ] Compensation failure pages an incident commander.
- [ ] Bedrock fallback and veto rates are monitored.
- [ ] API Gateway failures and approval latency are monitored.
- [ ] Reconciliation detects mismatches between workflow, ledger, CloudTrail and target state.
- [ ] Dashboards avoid high-cardinality dimensions.
- [ ] Logs are redacted and access-controlled.
- [ ] Time synchronization and correlation IDs are verified.

## Resilience and recovery

- [ ] DynamoDB PITR restoration to a new table is tested.
- [ ] Regional recovery procedure requires new evidence and request IDs.
- [ ] Pending approvals are not replayed after failover.
- [ ] KMS and service outages have documented behavior.
- [ ] Stuck `RUNNING` recovery is exercised.
- [ ] Step Functions redrive criteria are documented.
- [ ] Compensation failure drill is completed.
- [ ] Recovery objectives are defined and measured.

## Pre-production test matrix

- [ ] Valid simulation.
- [ ] Valid automatic sandbox execution.
- [ ] Approval and rejection.
- [ ] Approval timeout and late callback.
- [ ] Expired plan.
- [ ] AI veto.
- [ ] Bedrock unavailable and malformed response.
- [ ] Duplicate event with same plan.
- [ ] Duplicate ID with different plan.
- [ ] Concurrent requests for one target.
- [ ] Target drift before execution.
- [ ] Rule already absent.
- [ ] Mutation API failure.
- [ ] Persistence failure after mutation.
- [ ] Verification false result and exception.
- [ ] Compensation success, duplicate restore and failure.
- [ ] KMS disabled key and invalid signature.
- [ ] IAM, SCP and permissions-boundary denial.
- [ ] Audit reconciliation.

## Go-live decision

Go live only when:

- every critical checklist item has evidence;
- no unresolved high-severity threat-model findings remain;
- sandbox and pre-production drills pass;
- workload owners accept the postcondition and compensation behavior;
- on-call staff can execute the operations runbook;
- dashboards and alarms are active;
- a rollback and automation-disable decision can be made immediately.

Start with simulation, then one non-production cell, then a small production canary. Increase scope only after measured evidence supports it.
