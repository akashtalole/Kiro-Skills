# Observability and audit

## Evidence layers

Use several evidence sources because no single service answers every operational question.

| Source | Evidence |
|---|---|
| Step Functions history | State transitions, retries, terminal state and errors |
| DynamoDB ledger | Plan hash, policy decision, approval, snapshot, verification and rollback status |
| CloudTrail | Principal, API, request parameters, response elements and request IDs |
| CloudWatch Logs | Lambda and state-machine operational diagnostics |
| CloudWatch metrics | Errors, throttles, duration, failed executions and API response rates |
| Target service | Actual postcondition and workload health |
| Ticket/change system | Business authorization and owner context |

## Logging behavior

The state machine uses CloudWatch Logs with level `ALL`, 90-day retention and `IncludeExecutionData=false`. Standard workflow execution history still contains state input and output for authorized operators, so Step Functions access must remain restricted.

Lambda functions should log:

- request ID;
- plan hash prefix;
- component and phase;
- decision or result category;
- AWS request ID;
- duration;
- error class.

They should not log:

- callback task tokens;
- full signed approval headers;
- complete credentials or environment variables;
- full request bodies by default;
- sensitive evidence payloads;
- arbitrary Bedrock prompts and responses in production.

## Recommended metrics

Emit embedded metrics or custom metrics with low-cardinality dimensions such as environment, adapter type and decision.

### Workflow

- requests received;
- simulation, auto, approval and denial counts;
- approval wait duration;
- approval rejection and timeout counts;
- successful verified changes;
- no-op executions;
- execution failures;
- verification failures;
- rollback attempts, successes and failures;
- end-to-end duration.

### AI challenger

- Bedrock invocation count and latency;
- fallback count;
- veto count;
- risk-increment distribution;
- malformed-response count;
- model ID and reviewed configuration version.

Do not use request ID or resource ARN as a CloudWatch metric dimension because high cardinality increases cost and reduces usability.

## Recommended alarms

| Alarm | Initial condition | Response |
|---|---|---|
| State-machine failures | Any production failure | Page automation owner |
| Compensation failure | Any occurrence | Page incident commander immediately |
| Verification failure | Any occurrence | Investigate target and verifier |
| Approval timeout spike | More than baseline in 15 minutes | Check notifications and approver availability |
| Lambda errors | Component-specific threshold | Inspect logs and service health |
| DynamoDB throttles | Greater than zero sustained | Review capacity and hot keys |
| KMS access denied | Any occurrence | Review key policy and possible tampering |
| Bedrock fallback ratio | Above reviewed percentage | Check model access and service errors |
| Unexpected executor principal | CloudTrail match | Security incident review |

Tune thresholds from sandbox and non-production observations before production rollout.

## CloudTrail

Use an organization or multi-Region trail in a separately governed log archive account. Capture management events for:

- `kms:Sign` and `kms:Verify`;
- EC2 describe, revoke and authorize operations where recorded;
- Step Functions execution and callback APIs;
- Lambda and API Gateway configuration changes;
- DynamoDB control-plane changes;
- IAM role and policy changes;
- CloudFormation stack changes.

CloudTrail event history is not a long-term evidence store. Deliver trails to protected S3 storage according to organizational retention and integrity requirements.

## Audit record

For each executed request, retain:

- request ID and full plan hash;
- normalized plan and schema version;
- evidence source identifiers and observation time;
- policy version, score, factors and decision;
- Bedrock model/configuration version and bounded output;
- approver principal, reason and decision time;
- signing key ARN, algorithm and signature;
- executor Lambda request ID and EC2 request ID;
- pre-change snapshot;
- verification query and result;
- rollback result, if any;
- Step Functions execution ARN;
- linked ticket or incident ID;
- workload health confirmation.

## Audit export

The reference does not implement an immutable export. A production extension should publish redacted lifecycle events to an audit account using EventBridge or another reviewed path, then store them in versioned S3 with retention controls.

Separate operational and audit schemas. Never export a live callback token. Use the plan hash to correlate records without making mutable resource names the primary identity.

## Service objectives

Possible initial objectives:

- 100% of executed plans have valid KMS signatures;
- 100% of successful workflows have independent verification evidence;
- 100% of production executions have an approver principal and reason;
- 100% of verification failures attempt compensation;
- zero callback tokens in notifications and logs;
- 99% of simulations complete within a reviewed duration;
- compensation failures always trigger an incident.

These objectives are examples. Set targets from business impact and tested service behavior.

## Evidence reconciliation

Run a scheduled reconciliation that compares:

1. Step Functions terminal executions;
2. DynamoDB status and verification fields;
3. CloudTrail mutating calls;
4. target resource state;
5. change-ticket status.

Flag mismatches such as a successful workflow without `verificationResult=PASS`, an EC2 mutation without an AEGIS execution, or an approved request with no terminal state.
