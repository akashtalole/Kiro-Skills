# Architecture and state flow

## System context

```text
Detector or operator
  | signed AWS API call / EventBridge PutEvents
  v
Default EventBridge bus
  | exact event pattern
  v
Step Functions Standard workflow
  +--> Planner ----------> DynamoDB ledger
  +--> Bedrock challenger (optional, read-only advice)
  +--> Deterministic policy -> DynamoDB ledger
  +--> Approval broker --> SNS notification
  |                         |
  |                         +--> IAM principal --> API Gateway --> callback Lambda
  +--> KMS attestor
  +--> EC2 executor ------> DynamoDB ledger
  +--> EC2 verifier ------> DynamoDB ledger
  +--> EC2 compensator ---> DynamoDB ledger
```

## Trust boundaries

| Boundary | Trusted for | Not trusted for |
|---|---|---|
| Event producer | Supplying evidence and a requested target | Authorization or arbitrary API selection |
| Bedrock challenger | Finding concerns and recommending checks | Lowering risk, changing plans, granting permission, execution |
| Policy function | Applying the reviewed scoring algorithm | Calling mutating service APIs |
| Human approver | Accepting or rejecting one identified request | Editing the signed plan or reading callback tokens |
| KMS attestor | Signing the immutable plan digest | Deciding whether the plan is safe |
| Executor | One allowlisted mutation after verification | Generic AWS actions or cross-account changes |
| Verifier | Reading live state and evaluating the postcondition | Mutating the target |
| Compensator | Restoring only the captured pre-change rule | Selecting a different rollback target |

## Deployed resources

### EventBridge rule

The rule matches only:

```json
{
  "source": ["aegis.change"],
  "detail-type": ["ChangeRequest"]
}
```

EventBridge assumes a dedicated role that can call `states:StartExecution` only on the AEGIS state machine.

### Step Functions Standard workflow

Standard workflows preserve execution history and support callback tasks. The definition is in `statemachine/definition.asl.json`.

```text
CreateImmutablePlan
  -> ChallengePlan
  -> EvaluateDeterministicPolicy
  -> RouteDecision
       SIMULATE -> success
       DENY     -> fail
       AUTO     -> AttestPlan
       APPROVAL -> RequestTokenlessApproval
                     rejected -> fail
                     timeout  -> invalidate token -> fail
                     approved -> AttestPlan
  -> ExecuteAllowlistedAdapter
  -> VerifyPostcondition
       pass -> success
       fail/error -> CompensateChange -> fail with rollback recorded
```

A workflow that compensates still ends in `FAILED`. This prevents a monitoring system from interpreting rollback as successful remediation.

### Lambda functions

| Handler | Responsibility | Mutating permissions |
|---|---|---|
| `planner.handler` | Validate and normalize the request; create digest and ledger item | DynamoDB only |
| `advisor.handler` | Run optional Bedrock adversarial review | Bedrock invocation only |
| `policy.handler` | Calculate deterministic risk and decision | DynamoDB only |
| `approval.request_handler` | Store callback token and publish tokenless notice | DynamoDB and SNS |
| `approval.decision_handler` | Receive IAM-authorized decision and resolve callback | DynamoDB and Step Functions callback |
| `approval.expire_handler` | Remove a callback token after timeout | DynamoDB only |
| `attestor.handler` | Sign plan digest | `kms:Sign` on one key |
| `executor.handler` | Verify signature, snapshot and revoke exact ingress | EC2 describe/revoke/authorize and `kms:Verify` |
| `verifier.handler` | Prove the exact rule is absent | EC2 describe only |
| `rollback.handler` | Restore the exact snapshotted rule | EC2 authorize/describe |

The executor has `AuthorizeSecurityGroupIngress` because it performs immediate compensation when a failure occurs after revocation but before a durable execution result is recorded.

### KMS signing key

The stack creates an RSA 2048-bit asymmetric key with `SIGN_VERIFY` usage. The attestor signs the SHA-256 digest with `RSASSA_PSS_SHA_256`; the executor submits the same digest and signature to KMS `Verify` before mutation.

The signature proves that the plan passed through the attestation component. It does not prove the plan is operationally correct; deterministic policy, approval, verification and rollback provide separate controls.

### DynamoDB ledger

The partition key is `requestId`. Point-in-time recovery is enabled, and the table and signing key are retained if the stack is deleted.

Important attributes include:

| Attribute | Purpose |
|---|---|
| `requestId` | Idempotency key |
| `planHash` | Immutable plan identity |
| `planJson` | Canonical plan used by retries |
| `status` | Current workflow milestone |
| `policyDecision` / `riskScore` | Authorization evidence |
| `taskToken` | Temporary callback secret; removed after decision or timeout |
| `approvedBy` / `approvalReason` | Human decision evidence |
| `executionState` / `executionJson` | Adapter idempotency and pre-change snapshot |
| `verificationResult` | Independent postcondition result |
| `rollbackResult` | Compensation outcome |

The table is a durable operational ledger, not a WORM archive. Regulated environments should export lifecycle evidence to a separately administered audit account.

## Data integrity sequence

1. The planner removes ambiguity by normalizing values.
2. It serializes the plan with sorted keys and compact separators.
3. It calculates SHA-256 and stores `planHash`.
4. Every later component recomputes or checks that hash.
5. The attestor signs the 32-byte digest in KMS.
6. The executor verifies the signature in KMS immediately before live-state access.
7. DynamoDB conditional writes prevent one `requestId` from representing two plan hashes.

## Failure and compensation model

| Failure point | Result |
|---|---|
| Invalid input | Planner raises; no mutation |
| Duplicate ID, different plan | Rejected |
| Bedrock unavailable | Conservative fallback adds 10 risk points |
| AI veto | Deterministic policy denies |
| Approval timeout | Token removed; workflow fails |
| Invalid or altered signature | Executor rejects before mutation |
| Rule already absent | Executor returns `NOOP`; verifier still checks |
| Revocation fails | Execution marked failed; workflow fails |
| Failure after revocation | Executor attempts immediate inline restore |
| Postcondition fails | State machine invokes compensator and then fails |
| Compensation fails | Workflow task fails and requires operator escalation |

## Concurrency

The planner uses a conditional `PutItem`. The executor conditionally sets `executionState=RUNNING` only when that attribute does not exist. A completed execution can return its stored result on retry. A failed or abandoned `RUNNING` state requires operator review rather than automatic replay because the live target may have changed.
