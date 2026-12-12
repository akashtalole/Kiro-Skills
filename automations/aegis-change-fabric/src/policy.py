"""Deterministic authorization policy and bounded risk scoring."""

from __future__ import annotations

import os
from decimal import Decimal

import boto3
from common import assert_plan_integrity, isoformat, parse_time, utc_now

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def handler(event, _context):
    plan = event["plan"]
    advisor = event["advisor"]
    assert_plan_integrity(plan)
    now = utc_now()
    if parse_time(plan["expiresAt"]) <= now:
        decision, risk, reasons = "DENY", 100, ["plan expired"]
    else:
        risk = 10
        reasons = ["reversible single-resource network change"]
        if plan["environment"] == "prod":
            risk += 40
            reasons.append("production target requires approval")
        elif plan["environment"] == "nonprod":
            risk += 10
        if plan["mode"] == "execute":
            risk += 15
        confidence = float(plan["evidence"]["confidence"])
        if confidence < 0.95:
            risk += 20
            reasons.append("evidence confidence below 0.95")
        evidence_age = (
            now - parse_time(plan["evidence"]["observedAt"])
        ).total_seconds()
        if evidence_age > 900:
            risk += 25
            reasons.append("evidence is older than 15 minutes")
        if plan["change"]["fromPort"] in {22, 3389}:
            risk += 10
            reasons.append("administrative access port")
        advisor_raise = min(30, max(0, int(advisor.get("raiseRiskBy", 0))))
        risk += advisor_raise
        if advisor_raise:
            reasons.append(f"challenger raised risk by {advisor_raise}")
        risk = min(100, risk)

        if advisor.get("veto"):
            decision = "DENY"
            reasons.append(
                "challenger veto requires a new request with stronger evidence"
            )
        elif plan["mode"] == "simulate":
            decision = "SIMULATE"
        elif risk >= 85:
            decision = "DENY"
        elif plan["environment"] == "prod" or risk >= 45:
            decision = "APPROVAL"
        else:
            decision = "AUTO"

    policy = {
        "version": "1.0",
        "evaluatedAt": isoformat(now),
        "decision": decision,
        "riskScore": risk,
        "reasons": reasons,
        "invariants": [
            "single account and Region",
            "single security group",
            "public CIDR only",
            "rollback snapshot required",
            "signed plan required before mutation",
            "post-change verification required",
        ],
    }
    TABLE.update_item(
        Key={"requestId": plan["requestId"]},
        UpdateExpression="SET #status = :status, policyDecision = :decision, riskScore = :risk",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "POLICY_EVALUATED",
            ":decision": decision,
            ":risk": Decimal(str(risk)),
            ":hash": plan["planHash"],
        },
        ConditionExpression="planHash = :hash",
    )
    return {**event, "policy": policy}
