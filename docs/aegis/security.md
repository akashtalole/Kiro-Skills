# Security and threat model

## Security objective

AEGIS must ensure that an untrusted event, model response, duplicate delivery, stale approval or partial failure cannot expand the executor beyond one reviewed capability.

## Protected assets

- AWS resources targeted by adapters;
- callback task tokens;
- KMS signing key and signatures;
- immutable plan contents and hashes;
- approver identities and reasons;
- ledger and execution history;
- workload availability;
- CloudTrail and audit exports.

## Threat actors and failure sources

- a compromised or misconfigured detector;
- an operator submitting the wrong target;
- prompt injection embedded in evidence text;
- an over-permissioned approver or runtime role;
- duplicate or reordered EventBridge delivery;
- tampering between policy and execution;
- a Bedrock response that is malformed or overconfident;
- a race between two approval decisions;
- Lambda timeout after a mutation;
- target drift between evidence, snapshot and verification;
- compromised CI/CD or source dependencies;
- an insider with direct EC2, DynamoDB or Step Functions access.

## Threat-control matrix

| Threat | Control | Residual risk |
|---|---|---|
| Arbitrary AWS action in request | Fixed adapter ignores service/action names; strict schema | Runtime code itself could be compromised |
| Prompt injection in evidence | Model is advisory; deterministic parser extracts only bounded fields | Model may cause denial by veto or risk increase |
| AI authorizes a change | AI output cannot produce `AUTO` or lower score | Policy-code defect could misclassify risk |
| Target substitution | Canonical target ARN, plan hash and KMS signature | Privileged principal could replace deployed code |
| Replay with changed content | Conditional `requestId` write and hash comparison | Same request may be retried; adapter idempotency remains required |
| Callback token leakage in notification | Token stored in DynamoDB; SNS gets request ID and API URL only | Broad DynamoDB readers could still access the token |
| Duplicate approvals | Conditional status transition owns callback dispatch | Failure between callback and final ledger update may need review |
| Stale approval | 30-minute plan and task timeout; token removed | Clock or service-delay edge cases fail closed |
| Partial mutation | Snapshot plus executor inline compensation | Compensation API can also fail |
| False success | Independent read-after-write postcondition | Service propagation delay may cause temporary false failure |
| Cross-account blast radius | Planner requires current account and Region | Account compromise still affects that account |
| Policy bypass through simulation | Simulation path never reaches attestation or executor | Separate direct EC2 permissions remain outside AEGIS |
| Log exfiltration | Step Functions has `IncludeExecutionData=false` | Lambda logs must still avoid request bodies and tokens |

## IAM separation

The template separates Lambda roles by function. Review generated policies after SAM transformation.

### Permissions that legitimately use `Resource: *`

Some EC2 describe and security-group APIs do not support complete resource-level restriction in every context. Step Functions callback APIs also use task-token authorization and are represented with broad resource scope. Compensate with:

- dedicated roles per function;
- no human role assumption of runtime roles;
- permissions boundaries;
- SCPs that restrict accounts and Regions;
- IAM Access Analyzer validation;
- CloudTrail alarms for unexpected principals;
- VPC and deployment-account isolation.

### Approver policy

Approvers need only `execute-api:Invoke` on:

```text
arn:aws:execute-api:REGION:ACCOUNT:API_ID/v1/POST/requests/*/decision
```

They do not need:

- DynamoDB access;
- `states:SendTaskSuccess`;
- KMS signing;
- Lambda invocation;
- EC2 permissions.

The decision Lambda performs the callback under its own role after API Gateway authenticates the caller.

## Callback token handling

A Step Functions task token is a bearer capability. Anyone who obtains a live token and can reach the callback API may be able to resolve the task under an authorized principal.

Controls:

- never place tokens in SNS, email, chat, tickets or client responses;
- exclude state-machine execution data from CloudWatch Logs;
- remove tokens after decision or timeout;
- deny human access to the token attribute;
- monitor DynamoDB reads by unusual principals;
- use short plan and callback lifetimes;
- avoid logging complete Lambda events in approval handlers.

For stronger isolation, store tokens in a dedicated encrypted table accessible only to the broker functions, while keeping non-secret evidence in a separate ledger.

## AI safety boundary

The plan sent to Bedrock can contain attacker-controlled evidence-source strings. Treat these strings as data, not instructions.

The current implementation:

- gives the model a fixed system role;
- says it cannot authorize or execute;
- requests a narrow JSON shape;
- clamps risk increments;
- truncates list outputs;
- ignores proposed commands and plan edits;
- turns parsing or service failure into a conservative risk increase.

Production hardening should add Bedrock Guardrails, explicit model version governance, invocation logging policies that do not capture secrets, adversarial evaluation datasets and a kill switch that disables model invocation without disabling deterministic policy.

## Network security

The reference uses public AWS service endpoints. A production deployment may place Lambda functions in VPC subnets and use interface or gateway endpoints for supported services. Evaluate:

- Lambda, Step Functions, EventBridge and API Gateway connectivity;
- KMS, DynamoDB, SNS, STS, EC2 and Bedrock endpoints;
- endpoint policies;
- DNS and egress controls;
- API Gateway private endpoint requirements;
- cross-account approval access.

Do not add VPC networking without testing cold starts, endpoint DNS, callback reachability and service support.

## Encryption and retention

- DynamoDB server-side encryption is enabled.
- SNS uses the AWS managed SNS KMS key.
- The asymmetric KMS signing key is retained on stack deletion.
- DynamoDB point-in-time recovery is enabled.
- Step Functions CloudWatch logs retain 90 days and omit execution data.

Production environments should define customer-managed encryption keys, key policies, audit-account exports, retention periods, legal holds and deletion procedures. Digital signatures are not encryption and do not hide plan contents.

## Supply-chain controls

- Pin and scan build dependencies.
- Require pull-request review for SAM, IAM, state-machine and adapter changes.
- Protect the deployment branch.
- Generate and retain a software bill of materials.
- Sign deployment artifacts.
- Deploy through a role that cannot modify organization-wide security controls.
- Compare CloudFormation change sets and detect drift.
- Block console edits to generated resources where organizational controls allow it.

## Residual risks

The reference does not eliminate:

- direct changes made outside AEGIS;
- incorrect but well-formed evidence;
- correlated detector failures;
- workload impact from removing a genuinely required public rule;
- KMS or regional service outages;
- malicious modification of deployed Lambda code by a privileged administrator;
- a verifier that encodes the wrong postcondition;
- rollback failure.

Treat AEGIS as one control layer, not as the sole change-management or incident-response system.
