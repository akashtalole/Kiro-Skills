# Request schema and policy reference

## Event envelope

AEGIS listens on the default EventBridge bus for this envelope:

```json
{
  "source": "aegis.change",
  "detail-type": "ChangeRequest",
  "detail": {
    "requestId": "chg-20261212-001",
    "mode": "simulate",
    "environment": "nonprod",
    "target": {
      "groupId": "sg-0123456789abcdef0"
    },
    "change": {
      "type": "EC2_REVOKE_PUBLIC_INGRESS",
      "ipProtocol": "tcp",
      "fromPort": 22,
      "toPort": 22,
      "cidr": "0.0.0.0/0"
    },
    "evidence": {
      "observedAt": "2026-12-12T12:00:00Z",
      "confidence": 0.99,
      "sources": [
        "security-hub:control/EC2.19",
        "config:restricted-ssh"
      ]
    }
  }
}
```

The `aws events put-events` CLI uses `Source`, `DetailType` and a JSON-encoded `Detail` value. EventBridge converts that entry into the lowercase event envelope delivered to Step Functions.

## Input fields

| Field | Required | Validation |
|---|---|---|
| `requestId` | Yes | 8-80 characters; starts alphanumeric; then alphanumeric, `_` or `-` |
| `mode` | No | `simulate` or `execute`; default `simulate` |
| `environment` | No | `sandbox`, `nonprod` or `prod`; default `nonprod` |
| `target.groupId` | Yes | EC2 security-group ID format |
| `target.accountId` | No | Must equal the deployment account |
| `target.region` | No | Must equal the deployment Region |
| `target.resourceArn` | No | Must exactly match the ARN derived by the planner |
| `change.type` | Yes | Only `EC2_REVOKE_PUBLIC_INGRESS` |
| `change.ipProtocol` | Yes | Only `tcp` |
| `change.fromPort` | Yes | Integer `0-65535` |
| `change.toPort` | Yes | Integer not lower than `fromPort` |
| `change.cidr` | Yes | Only `0.0.0.0/0` or `::/0` |
| `evidence.observedAt` | Yes | Timezone-aware ISO 8601; no more than one minute in the future |
| `evidence.confidence` | Yes | Number from `0` to `1` |
| `evidence.sources` | Yes | 1-10 non-empty strings, each at most 200 characters |

Unexpected values do not broaden capability. They cause planner failure.

## Normalized plan

The planner adds and normalizes:

- schema version;
- creation and expiration timestamps;
- account, Region and canonical resource ARN;
- normalized CIDR;
- expected state;
- compensation type;
- canonical `planHash`.

The plan expires 30 minutes after creation. Approval does not extend it.

## Canonical digest

The hash input excludes only the `planHash` field. JSON keys are sorted, separators contain no optional spaces, and non-ASCII data is escaped. SHA-256 is calculated over UTF-8 bytes.

Changing any protected field changes the digest, including evidence, mode, environment, ports, target or expiration.

## Exact risk formula

The current policy version is `1.0`.

| Factor | Points |
|---|---:|
| Base reversible, single-resource network change | 10 |
| `environment=prod` | +40 |
| `environment=nonprod` | +10 |
| `mode=execute` | +15 |
| Evidence confidence below `0.95` | +20 |
| Evidence older than 15 minutes | +25 |
| `fromPort` is `22` or `3389` | +10 |
| Bedrock/fallback challenger increment | +0 to +30 |

The final score is capped at 100.

### Decision order

1. An expired plan is `DENY` with score 100.
2. A challenger veto is `DENY`.
3. A simulation is `SIMULATE` unless vetoed.
4. Score `85` or higher is `DENY`.
5. Production or score `45` or higher is `APPROVAL`.
6. Remaining executable requests are `AUTO`.

Because the disabled-Bedrock fallback adds 10 points, a typical non-production execution starts at `10 + 10 + 15 + 10 = 45` and requires approval. A fresh, high-confidence sandbox execution that avoids ports 22 and 3389 scores 35 and can take the `AUTO` path.

## Bedrock challenger output

The advisor is reduced to this shape:

```json
{
  "mode": "bedrock-challenger",
  "veto": false,
  "raiseRiskBy": 12,
  "concerns": ["Target ownership has not been independently confirmed"],
  "recommendedChecks": ["Confirm active flows before revocation"]
}
```

The application clamps `raiseRiskBy` to `0-30`, truncates lists, and discards any attempted plan edits. Parsing or service failures switch to a deterministic fallback with a 10-point increase.

## Ledger statuses

| Status | Meaning |
|---|---|
| `PLANNED` | Unique plan stored |
| `POLICY_EVALUATED` | Risk and decision stored |
| `AWAITING_APPROVAL` | Callback token stored server-side |
| `APPROVAL_DISPATCHING` | One decision owns the callback race |
| `APPROVED` | Callback accepted as approval |
| `REJECTED` | Callback accepted as rejection |
| `APPROVAL_TIMED_OUT` | Token removed after timeout |
| `EXECUTING` | Executor acquired the idempotency lock |
| `EXECUTED` | Adapter result and snapshot stored |
| `EXECUTION_FAILED` | Adapter or inline compensation path failed |
| `VERIFIED` | Live postcondition passed |
| `VERIFICATION_FAILED` | Live postcondition failed |
| `ROLLED_BACK` | Compensator completed |

The Step Functions execution is the authoritative workflow history; the ledger is the operational record. A status alone is not sufficient evidence of success without `verificationResult=PASS`.

## Submission example

Generate the event immediately before submission so evidence is fresh:

```bash
REQUEST_ID="demo-$(date -u +%Y%m%d%H%M%S)"
OBSERVED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

cat > /tmp/aegis-entry.json <<JSON
[
  {
    "Source": "aegis.change",
    "DetailType": "ChangeRequest",
    "Detail": "{\"requestId\":\"${REQUEST_ID}\",\"mode\":\"simulate\",\"environment\":\"sandbox\",\"target\":{\"groupId\":\"sg-REPLACE\"},\"change\":{\"type\":\"EC2_REVOKE_PUBLIC_INGRESS\",\"ipProtocol\":\"tcp\",\"fromPort\":8443,\"toPort\":8443,\"cidr\":\"0.0.0.0/0\"},\"evidence\":{\"observedAt\":\"${OBSERVED_AT}\",\"confidence\":0.99,\"sources\":[\"operator:smoke-test\"]}}"
  }
]
JSON

aws events put-events --entries file:///tmp/aegis-entry.json
```

Replace `sg-REPLACE` and keep `mode=simulate` until the target and evidence have been independently reviewed.
