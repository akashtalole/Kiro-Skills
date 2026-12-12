# Deployment and initial configuration

Deploy first to a disposable or dedicated non-production account. The stack can change EC2 security-group ingress when requests use `mode=execute`.

## Prerequisites

- AWS CLI configured for the intended account and Region;
- AWS SAM CLI;
- Python 3.11;
- permission to deploy CloudFormation stacks and create IAM, Lambda, Step Functions, EventBridge, API Gateway, SNS, DynamoDB and KMS resources;
- Amazon Bedrock model access only if the optional challenger is enabled;
- an email address or another SNS subscription endpoint for approvals.

Confirm the active identity before deployment:

```bash
aws sts get-caller-identity
aws configure get region
```

Stop if the account or Region is not the intended sandbox.

## Validate locally

From `automations/aegis-change-fabric/`:

```bash
python3 -m compileall -q src
python3 -m json.tool statemachine/definition.asl.json >/dev/null
cfn-lint template.yaml
sam validate --lint --template-file template.yaml
sam build --template-file template.yaml
```

`cfn-lint` and `sam validate` check structure. They do not prove that IAM, service availability, model access or the adapter behavior is correct in the target account.

## Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `EnableBedrockAdvisor` | `false` | Calls Bedrock for a read-only adversarial review when `true` |
| `AdvisorModelId` | `amazon.nova-lite-v1:0` | Foundation model ID used by the challenger |
| `ApprovalEmail` | empty | Optional SNS email subscription |

The template constructs a foundation-model ARN from `AdvisorModelId`. Cross-Region inference profiles use different ARN patterns and are not supported by this reference template.

## First deployment

Keep Bedrock disabled for the first smoke test:

```bash
sam deploy --guided \
  --stack-name aegis-change-fabric-sandbox \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
      EnableBedrockAdvisor=false \
      ApprovalEmail=operator@example.com
```

During guided deployment:

1. choose the intended sandbox Region;
2. save configuration only if the generated `samconfig.toml` will not contain environment-specific secrets;
3. review the CloudFormation change set;
4. verify that no resource belongs to another environment;
5. deploy;
6. confirm the SNS email subscription.

## Record stack outputs

```bash
aws cloudformation describe-stacks \
  --stack-name aegis-change-fabric-sandbox \
  --query 'Stacks[0].Outputs' \
  --output table
```

Record:

- `StateMachineArn`;
- `ApprovalApiUrl`;
- `ApprovalTopicArn`;
- `LedgerTableName`.

Do not copy callback task tokens from DynamoDB into tickets, chat or email.

## Configure an approver

Grant an approver only the POST route for the deployed API. Replace every placeholder:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "SubmitAegisDecision",
      "Effect": "Allow",
      "Action": "execute-api:Invoke",
      "Resource": "arn:aws:execute-api:REGION:ACCOUNT_ID:API_ID/v1/POST/requests/*/decision"
    }
  ]
}
```

Apply the policy to a role reached through IAM Identity Center. Add MFA and change-ticket conditions according to organizational policy. Do not grant approvers DynamoDB read access to the ledger.

API Gateway requires SigV4 or SigV4a for IAM-authorized requests. The [operations guide](operations.md) includes a signing example.

## Create a disposable smoke-test target

Use an isolated VPC and a security group that protects no workload. Add exactly one temporary public TCP rule. Record its group ID, protocol and ports.

Do not test against:

- the default security group;
- shared network infrastructure;
- production, management or security-tooling accounts;
- a rule with active user traffic;
- a security group managed by another deployment system unless drift behavior is understood.

## Run simulation first

Create a unique request ID and current UTC evidence timestamp. Submit `mode=simulate`; then inspect the ledger and Step Functions execution. Confirm that no EC2 mutation appears in CloudTrail.

Expected behavior with Bedrock disabled:

- the fallback challenger adds 10 risk points;
- policy evaluates the request;
- the workflow ends at `SimulationComplete`;
- no KMS signature or EC2 write is performed.

## Run a sandbox execution

Change only `mode` to `execute` and use a new request ID. An administrative port or non-production environment may force approval according to the risk formula.

Before approval, compare the notification target and ports with the disposable security group. After approval, verify:

1. the Step Functions execution succeeds;
2. the exact rule is absent;
3. unrelated rules remain;
4. the ledger reports `VERIFIED`;
5. CloudTrail contains KMS, EC2 and approval-path activity;
6. a duplicate event with the same ID and same plan does not create a second mutation.

## Enable Bedrock challenger

After deterministic behavior is proven:

```bash
sam deploy \
  --stack-name aegis-change-fabric-sandbox \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
      EnableBedrockAdvisor=true \
      AdvisorModelId=amazon.nova-lite-v1:0
```

Confirm model availability and access in that Region. A Bedrock error causes the conservative fallback rather than bypassing review.

## Update strategy

For every update:

1. build and validate locally;
2. create and inspect a CloudFormation change set;
3. check for IAM expansion with IAM Access Analyzer policy validation;
4. deploy to sandbox;
5. repeat simulation, execution and compensation drills;
6. promote the same reviewed artifact to higher environments.

Do not edit generated Lambda code or state-machine definitions directly in the AWS console.

## Removal and retained resources

Deleting the stack retains the KMS signing key and DynamoDB ledger. Other resources are removed according to CloudFormation behavior.

Before deletion:

- reject or wait for pending approvals;
- stop new EventBridge requests;
- export required audit evidence;
- record retained resource identifiers;
- decide who owns retained-resource cleanup.

Never delete the retained signing key while signatures or audit evidence still need verification.
