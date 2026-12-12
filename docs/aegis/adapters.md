# Adapter development guide

An adapter is the only component allowed to translate an authorized plan into a service mutation. Add one capability at a time.

## Mandatory contract

Every adapter must define:

1. **Request schema**: exact fields, types, ranges and enumerations.
2. **Resource boundary**: account, Region, resource type, tags and maximum target count.
3. **Risk factors**: deterministic additions and denial conditions.
4. **Snapshot**: live pre-change state sufficient for compensation.
5. **Mutation**: one narrow, idempotent operation.
6. **Postcondition**: a live-state fact independent of the write response.
7. **Compensation**: bounded restoration from the snapshot.
8. **Concurrency rule**: behavior for duplicates, overlapping targets and stale locks.
9. **IAM role**: minimum read, write and rollback actions.
10. **Observability**: request IDs, metrics and redacted logs.
11. **Timeout behavior**: what happens before, during and after service timeout.
12. **Unsupported cases**: explicit rejection list.

## Forbidden generic adapter

Do not accept this shape:

```json
{
  "service": "ec2",
  "action": "SomeApi",
  "parameters": {}
}
```

It creates a remote AWS API proxy. Request validation and IAM become the only boundaries, compensation becomes optional, and reviewers cannot reason about blast radius.

## Development sequence

### 1. Write the postcondition first

A useful postcondition is specific, observable and stable:

```text
For security group sg-123, no TCP permission exists for ports 22-22 and CIDR 0.0.0.0/0.
```

Avoid weak statements such as “the API call succeeded” or “the resource is secure.”

### 2. Specify compensation

Define what exact state must be captured. If compensation is impossible, lossy or slower than the business recovery objective, require approval or deny automation.

### 3. Bound target selection

Prefer a concrete resource ID plus independently verified tags. Never discover “all matching resources” inside a mutating adapter unless the workflow explicitly bounds and displays the full target set before authorization.

### 4. Separate functions and roles

Use distinct planner, executor, verifier and compensator functions where practical. A verifier should not have write permissions. The planner should not be able to call target-service mutations.

### 5. Implement idempotency

Use a request ID and target-specific operation key. Define outcomes for:

- exact duplicate delivery;
- same ID with different content;
- retry after successful mutation;
- retry after mutation but before result persistence;
- overlapping requests for the same resource;
- operator redrive.

### 6. Prove in a sandbox

Run:

- simulation;
- expected mutation;
- no-op when state already satisfies the postcondition;
- malformed request rejection;
- stale evidence;
- duplicate event;
- concurrent requests;
- service throttling;
- verification failure;
- compensation success;
- compensation failure;
- plan expiry during approval.

## Existing EC2 adapter

The shipped adapter supports one exact rule:

- security group in the deployment account and Region;
- TCP only;
- exact `fromPort` and `toPort`;
- `0.0.0.0/0` or `::/0` only;
- one group ID;
- pre-change description captured;
- revoke by exact rule properties;
- verify absence;
- restore the exact rule and description.

It intentionally rejects UDP, ICMP, prefix lists, referenced security groups, egress, non-public CIDRs, many targets and cross-account operation.

## Proposed FinOps adapter

**Status: design only.**

### Evidence

- Cost Anomaly Detection result;
- owner and environment tags;
- CloudWatch utilization window;
- Savings Plans or Reserved Instance coverage;
- business calendar and maintenance window;
- forecast impact.

### Safe first action

Schedule a reversible non-production capacity reduction, such as lowering an Auto Scaling minimum during a declared idle window. Do not begin with deletion.

### Postcondition

- desired capacity matches the bounded target;
- workload health remains green for the observation period;
- forecasted spend decreases by the minimum expected amount.

### Compensation

Restore original scaling values from the snapshot.

### Required denials

Deny production, missing owner, active incident, insufficient utilization history, conflicting deployment, protected tags or uncertain commitment impact.

## Proposed Bedrock quality rollback adapter

**Status: design only.**

### Evidence

- versioned evaluation dataset;
- generator and judge model IDs;
- quality and safety regression metrics;
- latency and token-cost changes;
- current and last-known-good application configuration versions.

### Safe action

Switch an application-owned inference configuration pointer to a previously deployed, immutable version. Do not mutate or delete the previous version.

### Postcondition

- quality and safety metrics return above thresholds;
- latency and cost stay within bounds;
- live canary error rate remains healthy.

### Compensation

Restore the pointer to the pre-change version.

### Required denials

Deny when evaluation provenance is missing, judge configuration changed simultaneously, rollback artifact is absent, guardrail version differs unexpectedly or canary traffic cannot be isolated.

## Proposed resilience adapter

**Status: design only.**

### Evidence

- current Resilience Hub assessment;
- approved FIS template ARN and version;
- tagged non-production failure cell;
- CloudWatch stop-condition alarms;
- RTO/RPO targets;
- active incident and deployment status.

### Safe action

Start one pre-approved FIS experiment in one tagged cell.

### Postcondition

The service recovers within RTO/RPO and all stop-condition alarms remain within approved behavior.

### Compensation

Stop the experiment and execute the service-specific recovery runbook. Fault experiments must not depend on the workflow compensator alone.

## Proposed organization remediation adapter

**Status: design only.**

### Evidence

- Security Hub or organization Config aggregate finding;
- organization, OU and account inventory version;
- delegated administrator identity;
- approved SSM Automation document version;
- target-account role availability.

### Safe action

Assume a dedicated role and start one version-pinned SSM Automation document in one account, or a small reviewed batch.

### Postcondition

Both the underlying service state and the Config/Security Hub control report compliant after reevaluation.

### Compensation

Service-specific reverse runbook or stack rollback. Record per-account results; never hide partial completion behind one aggregate success.

## Code-review checklist

- Is the capability narrower than the IAM role?
- Can any request field select code, an ARN, an API or a command?
- Is every parameter validated before use?
- Is the live resource re-read immediately before mutation?
- Can target drift invalidate approval?
- Does the signature cover every security-relevant field?
- Does success depend on a separate read?
- Is compensation built from a snapshot rather than assumptions?
- Can duplicate and concurrent requests produce extra mutations?
- Are account, Region and resource count bounded?
- Are logs free of secrets and callback tokens?
- Is the adapter's unsupported list documented?
