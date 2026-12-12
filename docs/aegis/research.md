# Research references

AEGIS combines AWS primitives into a bounded change-safety pattern. The references below support specific mechanisms; they do not constitute AWS endorsement of this implementation.

## AI controls

- [Automated Reasoning checks in Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html): formal-policy checks can return findings for application-controlled handling.
- [Integrate Automated Reasoning checks](https://docs.aws.amazon.com/bedrock/latest/userguide/integrate-automated-reasoning-checks.html): applications decide whether to serve, rewrite, clarify or fall back after findings.
- [Bedrock Agents user confirmation](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-userconfirmation.html): selected actions can require confirmation.
- [AgentCore temporal policies](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-temporal.html): policies can constrain approvals, action frequency and cumulative thresholds.
- [AgentCore policy observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-policy-metrics.html): policy operations can emit metrics and traces.
- [Bedrock model evaluation with an LLM judge](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-judge.html): a separate model can score and explain responses.

## Workflow and approval

- [Step Functions integration patterns](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html): callback tasks pause until a token is returned.
- [Step Functions human approval tutorial](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html): reference pattern for an external approval callback.
- [Step Functions redrive](https://docs.aws.amazon.com/step-functions/latest/dg/redrive-executions.html): failed Standard executions can resume without repeating successful states.
- [Step Functions error handling](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html): retries and catches define failure behavior.
- [Step Functions CloudWatch logging](https://docs.aws.amazon.com/step-functions/latest/dg/cw-logs.html): execution logging can be configured and analyzed.
- [LoggingConfiguration API](https://docs.aws.amazon.com/step-functions/latest/apireference/API_LoggingConfiguration.html): execution data can be excluded from logs.

## Identity and cryptography

- [API Gateway IAM authorization](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-control-access-using-iam-policies-to-invoke-api.html): IAM-authorized clients sign requests with SigV4 or SigV4a.
- [AWS KMS Sign API](https://docs.aws.amazon.com/kms/latest/APIReference/API_Sign.html): asymmetric KMS keys sign messages or digests.
- [AWS KMS Verify API](https://docs.aws.amazon.com/kms/latest/APIReference/API_Verify.html): verification uses the corresponding key, message and algorithm.
- [IAM Access Analyzer policy validation](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html): validates IAM syntax and reports security warnings and suggestions.

## Preventive and detective controls

- [AWS Config proactive evaluation](https://docs.aws.amazon.com/config/latest/developerguide/evaluate-config_turn-on-proactive-rules.html): evaluates proposed resource properties before deployment.
- [AWS Config conformance packs](https://docs.aws.amazon.com/config/latest/developerguide/conformance-packs.html): groups rules and remediation actions.
- [CloudFormation Hooks concepts](https://docs.aws.amazon.com/cloudformation-cli/latest/hooks-userguide/hooks-concepts.html): hooks inspect templates, resources or change sets before provisioning.
- [Drift-aware CloudFormation change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/drift-aware-change-sets.html): change planning can account for out-of-band drift.
- [Security Hub with Organizations](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-accounts-orgs.html): delegated administration centralizes member-account management.
- [Organizations declarative policies](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_declarative_policies.html): centrally enforces supported service configurations.

## Reliability and operations

- [Systems Manager Automation](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-automation.html): runbooks automate operational actions and integrate with EventBridge.
- [Resilience Hub and FIS testing](https://docs.aws.amazon.com/resilience-hub/latest/userguide/testing.html): resilience assessments can lead to controlled fault experiments.
- [Step Functions Distributed Map](https://docs.aws.amazon.com/step-functions/latest/dg/state-map-distributed.html): large datasets can be processed as bounded child executions; this reference does not enable that capability.
- [EventBridge and Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/eventbridge-integration.html): event buses route service events to workflow targets.
- [DynamoDB point-in-time recovery](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Point-in-time-recovery.html): continuous backups support restore to a new table within the recovery window.
- [CloudTrail multi-Region trails](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/receive-cloudtrail-log-files-from-multiple-regions.html): activity from enabled Regions can be delivered to centralized storage.

## Cost governance

- [AWS cost controls](https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/cost_govern_usage_controls.html): cost controls complement anomaly detection.
- [Agent cost governance](https://docs.aws.amazon.com/wellarchitected/latest/agentic-ai-lens/agentcost07.html): agentic workloads benefit from layered budget and optimization controls.
- [Cost Anomaly Detection behavior](https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html): anomaly detection depends on Cost Explorer data and is not an instantaneous signal.

## Adapter-specific behavior

- [Revoke security-group ingress CLI reference](https://docs.aws.amazon.com/cli/v1/reference/ec2/revoke-security-group-ingress.html): TCP revocation identifies the protocol and port range; rule descriptions are not required for revocation.

Content derived from these sources was rephrased for compliance with licensing restrictions.
