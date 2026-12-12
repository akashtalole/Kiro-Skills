# AEGIS Change Fabric

**Attested Evidence-Governed Infrastructure Safety** is a deployable reference implementation for bounded AWS automation. It treats AI as a plan challenger, not as an authority. Every mutating plan must survive deterministic policy, optional human approval, KMS attestation, an allowlisted adapter, live postcondition verification, and compensation.

This is an original synthesis for this repository. It is not a claim that no similar system exists.

## Complete guide

The MkDocs guide provides the full [architecture](../../docs/aegis/architecture.md), [deployment procedure](../../docs/aegis/deployment.md), [request and policy reference](../../docs/aegis/request-policy.md), [operations runbook](../../docs/aegis/operations.md), [security threat model](../../docs/aegis/security.md), [adapter guide](../../docs/aegis/adapters.md), [observability plan](../../docs/aegis/observability.md), [cost and capacity guide](../../docs/aegis/cost-quotas.md), [troubleshooting](../../docs/aegis/troubleshooting.md), and [production-readiness checklist](../../docs/aegis/production-readiness.md).

A machine-readable request schema is available at `schemas/change-request.schema.json`.

## Why it is different

Most cloud agents combine diagnosis, authorization, and execution in one trust boundary. AEGIS separates them:

1. **Evidence plane** accepts a narrow, versioned change request with freshness and confidence.
2. **AI challenge plane** asks Bedrock to find counterexamples and risks. AI can only increase risk or veto; it cannot lower risk, rewrite the target, or authorize execution.
3. **Deterministic policy plane** calculates a bounded risk score and chooses `SIMULATE`, `AUTO`, `APPROVAL`, or `DENY`.
4. **Attestation plane** signs the immutable plan digest with an asymmetric KMS key.
5. **Execution plane** verifies that signature and runs one allowlisted adapter with a pre-change snapshot.
6. **Proof plane** reads live AWS state and checks the declared postcondition. Failed verification invokes compensation.
7. **Approval broker** keeps the Step Functions task token out of notifications. An IAM-authenticated API resolves the token server-side.

The first production-shaped adapter removes one exact public IPv4 or IPv6 TCP rule from one security group. It deliberately does not accept arbitrary AWS API names or shell commands.

## Architecture

```text
Trusted detector or operator
          |
          v
 EventBridge ChangeRequest
          |
          v
 Step Functions Standard workflow
   | plan + hash
   | optional Bedrock challenge (raise-risk/veto only)
   | deterministic policy
   | IAM approval for high risk/production
   | KMS signature
   | signature-verifying EC2 adapter
   | live verification
   +----> compensation on failed postcondition
          |
          v
 DynamoDB evidence and execution ledger
```

## Safety invariants

- The default mode is `simulate`.
- The adapter is limited to the deployment account and Region, one security group, TCP, and `0.0.0.0/0` or `::/0`.
- Production always requires approval.
- Evidence older than 15 minutes increases risk.
- Bedrock output cannot lower the deterministic score.
- The executor refuses an altered or unsigned plan.
- The workflow snapshots the exact rule before mutation.
- A failed postcondition restores the snapshotted rule.
- Duplicate request IDs cannot carry a different plan.
- The KMS key and DynamoDB ledger are retained when the stack is deleted.

## Deploy

Prerequisites: AWS SAM CLI, AWS CLI, Python 3.11, and credentials for a non-production AWS account.

```bash
sam build --template-file template.yaml
sam deploy --guided \
  --stack-name aegis-change-fabric \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides EnableBedrockAdvisor=false
```

To enable the optional challenger, set `EnableBedrockAdvisor=true` and choose a Bedrock model available in the deployment Region. The generated role can invoke only the configured foundation-model ARN.

If you set `ApprovalEmail`, confirm the SNS subscription. The email contains a request ID and endpoint, never a Step Functions task token. Plans and approvals expire after 30 minutes; timed-out callback tokens are removed from the ledger.

## Submit a simulation

Update the security group ID and current evidence timestamp in `events/simulate-public-ingress-removal.json`, then run:

```bash
aws events put-events --entries file://events/simulate-public-ingress-removal.json
```

A simulation performs validation, challenge, and policy evaluation, but it does not call a mutating EC2 API. Change `mode` to `execute` only after reviewing the resulting ledger item and testing in a disposable account.

## Approve with IAM authentication

The REST API uses `AWS_IAM`. Sign the request with an identity authorized to call `execute-api:Invoke`. This Python example uses the AWS SDK credential chain and does not print credentials:

```python
import json
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

region = "us-east-1"
url = "https://API_ID.execute-api.us-east-1.amazonaws.com/v1/requests/REQUEST_ID/decision"
body = json.dumps({"approved": True, "reason": "Change ticket CHG-1234 approved"}).encode()
session = boto3.Session(region_name=region)
request = AWSRequest(method="POST", url=url, data=body, headers={"content-type": "application/json"})
SigV4Auth(session.get_credentials().get_frozen_credentials(), "execute-api", region).add_auth(request)
prepared = request.prepare()
result = urllib.request.urlopen(urllib.request.Request(
    prepared.url, data=body, headers=dict(prepared.headers), method="POST"
))
print(result.read().decode())
```

Grant approvers only this route, stage, and method in IAM. Do not grant them access to the ledger's `taskToken` attribute.

## Adapter contract

Add adapters one at a time. Each adapter must provide:

- a strict input schema and resource allowlist;
- deterministic risk factors;
- a read-before-write snapshot;
- an idempotency strategy;
- one narrow IAM role;
- a measurable postcondition from live state;
- a compensation action proven in a sandbox;
- a declared maximum blast radius.

Candidate lanes include:

| Lane | Evidence | Bounded action | Proof |
|---|---|---|---|
| FinOps | Cost Anomaly Detection plus owner tags | Schedule non-production capacity reduction | Utilization healthy and forecast below budget |
| AI quality | Bedrock evaluation regression | Shift an inference profile to a last-known-good model | Quality, safety, latency, and cost gates pass |
| Resilience | Resilience Hub assessment | Run a pre-approved FIS experiment in a cell | Recovery completes inside RTO/RPO |
| Organization security | Security Hub/Config aggregate finding | Start an approved SSM Automation document | Config rule returns compliant in every target account |
| Data governance | Macie plus Lake Formation evidence | Quarantine one data location | Access path denied and owner notified |

Do not implement a generic `service/action/parameters` adapter. That turns the workflow into a remote AWS API proxy and defeats the safety model.

## Current limitations

- The included adapter is single-account and single-Region.
- It supports exact public TCP ingress rules only.
- The ledger is durable and conditionally written, but it is not a WORM archive. Export lifecycle events to a separately governed audit account for regulated workloads.
- The model ARN construction targets foundation models. Cross-Region inference profiles need a separate IAM resource pattern.
- The reference does not replace change-management, incident-response, or service-specific testing.

## Research basis

The design combines current AWS primitives rather than relying on an unrestricted agent:

- [Bedrock Guardrails Automated Reasoning checks](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html) validate content against policies, while applications decide how findings affect behavior.
- [Bedrock Agents user confirmation](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-userconfirmation.html) establishes confirmation as a control for actions.
- [AgentCore temporal policies](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html) can express approval, frequency, and cumulative limits across actions.
- [AWS Config proactive evaluation](https://docs.aws.amazon.com/config/latest/developerguide/evaluate-config_turn-on-proactive-rules.html) evaluates proposed resource properties before deployment.
- [CloudFormation Hooks](https://docs.aws.amazon.com/cloudformation-cli/latest/hooks-userguide/hooks-concepts.html) inspect resources and change sets before provisioning.
- [Step Functions callback approvals](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html) pause workflows until an external decision returns.
- [Step Functions redrive](https://docs.aws.amazon.com/step-functions/latest/dg/redrive-executions.html) resumes failed Standard executions without rerunning successful states.
- [Resilience Hub and FIS](https://docs.aws.amazon.com/resilience-hub/latest/userguide/testing.html) connect resilience assessment with controlled fault experiments.
- [AWS cost controls](https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/cost_govern_usage_controls.html) combine anomaly detection with enforceable controls.
- [Security Hub organization management](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-accounts-orgs.html) supports centralized operation across organization accounts.

Content derived from these sources was rephrased for compliance with licensing restrictions.
