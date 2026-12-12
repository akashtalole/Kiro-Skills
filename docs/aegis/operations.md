# Approval and operations runbook

## Operating roles

Separate these duties in production:

| Role | Responsibilities |
|---|---|
| Detector owner | Produces evidence and maintains detector quality |
| Automation owner | Maintains policy, state machine and adapters |
| Approver | Reviews one request and records a decision |
| Workload owner | Confirms target context and maintenance window |
| Security/audit | Reviews CloudTrail, IAM and evidence retention |
| Incident commander | Owns recovery when execution or compensation fails |

One person may hold several roles in a sandbox, but production approval should remain independent of the event producer and automation runtime.

## Daily checks

Monitor:

- failed or timed-out Step Functions executions;
- requests stuck in `EXECUTING` or `APPROVAL_DISPATCHING`;
- `EXECUTION_FAILED`, `VERIFICATION_FAILED` or compensation failures;
- Lambda errors and throttles;
- API Gateway `4XX` and `5XX` responses;
- DynamoDB throttles;
- KMS disabled-key or access-denied events;
- Bedrock fallback frequency;
- pending SNS subscription confirmations.

## Approval review checklist

Before approving, verify:

1. `requestId` matches the ticket or incident.
2. Resource ARN, account and Region are expected.
3. Environment is correct.
4. Protocol, port range and CIDR identify exactly one intended rule.
5. Evidence sources are independent and recent.
6. Confidence is justified by detector behavior.
7. Risk reasons are understood.
8. The workload owner confirms no required traffic depends on the rule.
9. Compensation can restore the captured state.
10. The plan has enough time left to execute before its 30-minute expiry.

Reject rather than approve when information is missing. Submit a new request with new evidence after correction.

## Submit an IAM-signed decision

The decision route is:

```text
POST /v1/requests/{requestId}/decision
```

Body:

```json
{
  "approved": true,
  "reason": "CHG-1234 approved by network owner; flow logs checked"
}
```

The endpoint requires `execute-api:Invoke` and SigV4. This Python example uses the active AWS credential chain without printing credentials:

```python
import json
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

region = "us-east-1"
request_id = "chg-20261212-001"
base_url = "https://API_ID.execute-api.us-east-1.amazonaws.com/v1/"
url = f"{base_url}requests/{request_id}/decision"
body = json.dumps({
    "approved": True,
    "reason": "CHG-1234 approved; target and active flows verified",
}).encode()

session = boto3.Session(region_name=region)
credentials = session.get_credentials().get_frozen_credentials()
aws_request = AWSRequest(
    method="POST",
    url=url,
    data=body,
    headers={"content-type": "application/json"},
)
SigV4Auth(credentials, "execute-api", region).add_auth(aws_request)
prepared = aws_request.prepare()
http_request = urllib.request.Request(
    prepared.url,
    data=body,
    headers=dict(prepared.headers),
    method="POST",
)
with urllib.request.urlopen(http_request, timeout=15) as response:
    print(response.read().decode())
```

An HTTP `202` means the decision was accepted for delivery. It does not mean the infrastructure change succeeded. Check Step Functions and the live postcondition.

## Inspect a request

Find the table from stack outputs, then read one item:

```bash
TABLE_NAME="REPLACE"
REQUEST_ID="REPLACE"

aws dynamodb get-item \
  --table-name "$TABLE_NAME" \
  --key "{\"requestId\":{\"S\":\"$REQUEST_ID\"}}" \
  --consistent-read
```

Restrict this command to operators. Ledger output may include a live callback token while approval is pending.

Find state-machine executions:

```bash
STATE_MACHINE_ARN="REPLACE"
aws stepfunctions list-executions \
  --state-machine-arn "$STATE_MACHINE_ARN" \
  --max-results 20
```

Use `describe-execution` and `get-execution-history` for one execution. Avoid copying complete inputs and outputs into broad-access tickets.

## Expected terminal outcomes

| Workflow outcome | Interpretation | Operator action |
|---|---|---|
| Succeeded at `SimulationComplete` | Policy-only dry run completed | Review decision and reasons |
| Succeeded at `ChangeVerified` | Mutation or no-op passed live verification | Close only after workload health check |
| Failed at `PolicyDenied` | Request violated policy | Correct evidence or design; do not bypass |
| Failed at `ApprovalRejected` | Approver rejected | Record reason and create a new request if needed |
| Failed at `ApprovalTimedOut` | No decision in time | Create a fresh request; never reuse the old token |
| Failed at `ExecutionFailed` | Adapter failed; inline compensation may have run | Inspect live state and ledger immediately |
| Failed at `VerificationFailed` | Compensation completed after proof failure | Confirm restored state and investigate verifier mismatch |
| Failed inside `CompensateChange` | Rollback did not complete | Declare an incident and restore manually from snapshot evidence |

## Incident: execution failed

1. Freeze new AEGIS execution events.
2. Record the execution ARN and request ID.
3. Read the ledger with consistent reads.
4. Inspect the live security group directly.
5. Determine whether the requested rule is present, absent or changed.
6. Check CloudTrail for `RevokeSecurityGroupIngress` and `AuthorizeSecurityGroupIngress` request IDs.
7. If the rule should be restored, use the stored snapshot and a separately approved manual procedure.
8. Do not clear `executionState` merely to force a retry.
9. Preserve evidence and open a defect before resuming automation.

## Incident: request stuck in `RUNNING`

A Lambda timeout after acquiring the idempotency lock can leave `executionState=RUNNING`.

- Do not automatically delete the attribute.
- Compare CloudTrail, the live rule and `executionJson`.
- If no write occurred, create a new request ID after operator review.
- If a write occurred, complete verification or restoration manually.
- Treat manual ledger repair as a controlled database change with before/after evidence.

## Redrive guidance

Step Functions redrive can continue a failed Standard execution without repeating successful states. Do not redrive an AEGIS execution until live target state and ledger idempotency are reconciled. A redrive cannot make an unsafe or stale plan current.

Safe candidates may include transient verifier failures while the plan is still valid and execution output is durable. Unsafe candidates include expired plans, `RUNNING` locks, uncertain mutation state, changed targets and failed compensation.

## Approval timeout

After 30 minutes, the workflow invokes the expiry handler, removes `taskToken`, records `APPROVAL_TIMED_OUT` and fails. A late API call should return conflict or fail callback delivery. Create a new request with fresh evidence.

## Backup and recovery

DynamoDB point-in-time recovery is enabled. A restore creates a new table; it does not rewind the existing table in place. Restoring the ledger does not restore a running Step Functions execution or callback token.

For regional disaster recovery:

- treat this reference deployment as Region-scoped;
- stop event production before failover;
- deploy a separately reviewed stack in the recovery Region;
- do not replay old executable requests;
- generate new evidence and request IDs;
- retain old-region evidence for reconciliation.

## Planned maintenance

Before changing policy or adapter code:

1. stop or filter new execute-mode requests;
2. allow pending workflows to reach terminal states;
3. export a list of pending approvals and executions;
4. deploy to sandbox;
5. run simulation, approval, execution, verification and forced-compensation drills;
6. inspect IAM changes;
7. promote during a maintenance window;
8. monitor the first executions directly.
