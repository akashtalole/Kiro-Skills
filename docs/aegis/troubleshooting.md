# Troubleshooting

Start with the Step Functions execution ARN and `requestId`. Preserve evidence before changing the ledger or target.

## Common failures

| Symptom | Likely cause | Resolution |
|---|---|---|
| EventBridge reports failed entry | Invalid entry shape or permission | Inspect `FailedEntryCount` and entry error; verify `events:PutEvents` |
| No state-machine execution | Event pattern mismatch | Confirm source is `aegis.change` and detail type is `ChangeRequest` |
| Planner rejects `requestId` | Wrong length or characters | Use 8-80 safe characters; generate a new ID |
| Planner rejects account or Region | Event target differs from deployment | Submit to the correct regional deployment; cross-account is unsupported |
| Planner rejects CIDR | Adapter supports only public CIDRs | Use `0.0.0.0/0` or `::/0`; do not broaden the adapter ad hoc |
| Duplicate ID error | ID already represents another plan | Generate a new request ID; never overwrite the old plan |
| Policy denies a simulation | Challenger veto or expiry | Inspect reasons; obtain fresh evidence and submit a new request |
| Unexpected approval requirement | Score reached 45 | Calculate exact factors from the policy reference |
| Approval API returns 403 | Missing IAM permission or bad SigV4 | Check caller identity, Region, API ID, stage, method and resource ARN |
| Approval API returns 409 | Not awaiting approval or already decided | Read ledger status; do not retry a completed or timed-out decision |
| Approval times out | No valid decision within 30 minutes | Create a new request with fresh evidence |
| Attestor gets access denied | KMS key policy or role changed | Compare stack IAM and key policy; do not bypass signing |
| Executor says signature invalid | Plan or signature changed | Treat as tampering or corruption; stop and investigate |
| Security group not found | Wrong ID, Region or deletion | Verify target; submit a new request if corrected |
| Revoke call says permission missing | Rule drifted after evidence | Treat as no-op only if live verifier proves absence; investigate drift |
| Workflow fails after revocation | Persistence or downstream failure | Check inline compensation and live state immediately |
| Verification fails transiently | Propagation delay or target drift | Inspect live state; only redrive after reconciliation |
| Rollback gets duplicate permission | Rule already restored | Compensator treats the duplicate as restored |
| `executionState=RUNNING` remains | Lambda stopped after lock acquisition | Follow stuck-execution procedure; do not clear automatically |
| Bedrock always falls back | Model disabled, unavailable, denied or malformed response | Check parameter, Region, model access, IAM and Lambda logs |
| MkDocs link warning | New page missing from nav or wrong path | Fix `mkdocs.yml` and run `mkdocs build --strict` |

## Event submission checks

`aws events put-events` can return exit code zero while individual entries fail. Always inspect the response:

```bash
aws events put-events --entries file://event.json \
  --query '{failed:FailedEntryCount,entries:Entries}'
```

A successful submission confirms only that EventBridge accepted the entry.

## Risk-score mismatch

Recalculate in order:

```text
10 base
+ environment points
+ 15 for execute
+ 20 when confidence < 0.95
+ 25 when evidence age > 15 minutes
+ 10 when fromPort is 22 or 3389
+ challenger increment, capped to 0-30
= total capped at 100
```

Remember:

- disabled Bedrock adds 10 through fallback;
- a veto denies regardless of score;
- simulation does not override a veto;
- production always requires approval unless denied first.

## API Gateway 403 diagnosis

Check:

1. The caller is the intended role: `aws sts get-caller-identity`.
2. The request is signed for service `execute-api`.
3. The signing Region matches the API Region.
4. The policy ARN includes the correct API ID, stage `v1`, method `POST` and path.
5. SCPs, permissions boundaries and session policies permit the call.
6. The request time is accurate enough for SigV4.

Do not make the API public to work around a signing problem.

## Bedrock fallback diagnosis

The fallback concern includes only the exception class to avoid leaking content. Inspect restricted Lambda logs and verify:

- `EnableBedrockAdvisor=true`;
- model ID exists in the Region;
- account has model access;
- role can invoke the constructed foundation-model ARN;
- model supports the Converse API;
- response contains parseable JSON with the expected fields.

A fallback raises risk by 10 and allows deterministic operation to continue. Decide whether production policy should instead deny when the challenger is unavailable.

## Compensation failure

Treat as an incident:

1. stop new execute-mode events;
2. capture execution history and ledger item;
3. inspect the security group and workload health;
4. find EC2 request IDs in CloudTrail;
5. restore the exact snapshotted rule through an approved manual path if required;
6. verify the restored state independently;
7. preserve evidence;
8. fix and sandbox-test the adapter before resuming.

## Template validation

Run:

```bash
cfn-lint automations/aegis-change-fabric/template.yaml
sam validate --lint \
  --template-file automations/aegis-change-fabric/template.yaml
```

Local validation cannot detect unavailable services, account quotas, missing model access or every IAM/SCP interaction. A CloudFormation change set and sandbox deployment are still required.

## Safe support bundle

When escalating, provide:

- request ID;
- plan hash, not callback token;
- execution ARN;
- terminal state and error class;
- redacted ledger fields;
- relevant AWS request IDs;
- timestamps and Region;
- expected and observed postconditions;
- whether compensation ran.

Do not provide credentials, signed headers, environment dumps, task tokens or unredacted sensitive evidence.
