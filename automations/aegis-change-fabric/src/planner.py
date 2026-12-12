"""Normalize a trusted change request into an immutable, executable plan."""

from __future__ import annotations

import ipaddress
import json
import os
import re
from datetime import timedelta

import boto3
from botocore.exceptions import ClientError
from common import calculate_plan_hash, canonical_json, isoformat, parse_time, utc_now

TABLE_NAME = os.environ["TABLE_NAME"]
TABLE = boto3.resource("dynamodb").Table(TABLE_NAME)
STS = boto3.client("sts")
REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{7,79}$")
GROUP_ID = re.compile(r"^sg-[0-9a-fA-F]{8,17}$")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def handler(event, _context):
    detail = event.get("detail", event)
    request_id = str(detail.get("requestId", ""))
    _require(
        bool(REQUEST_ID.fullmatch(request_id)), "requestId must be 8-80 safe characters"
    )

    mode = detail.get("mode", "simulate")
    environment = detail.get("environment", "nonprod")
    _require(mode in {"simulate", "execute"}, "mode must be simulate or execute")
    _require(environment in {"sandbox", "nonprod", "prod"}, "invalid environment")

    target = detail.get("target") or {}
    change = detail.get("change") or {}
    evidence = detail.get("evidence") or {}
    group_id = str(target.get("groupId", ""))
    _require(bool(GROUP_ID.fullmatch(group_id)), "target.groupId is invalid")
    _require(
        change.get("type") == "EC2_REVOKE_PUBLIC_INGRESS", "unsupported change type"
    )
    _require(
        change.get("ipProtocol") == "tcp",
        "only tcp rules are supported by this adapter",
    )

    from_port = int(change.get("fromPort", -1))
    to_port = int(change.get("toPort", -1))
    _require(0 <= from_port <= to_port <= 65535, "invalid port range")
    cidr = str(change.get("cidr", ""))
    network = ipaddress.ip_network(cidr, strict=False)
    _require(
        str(network) in {"0.0.0.0/0", "::/0"},
        "adapter only revokes public internet CIDRs",
    )

    observed_at = parse_time(str(evidence.get("observedAt", "")))
    confidence = float(evidence.get("confidence", 0))
    sources = evidence.get("sources") or []
    _require(0 <= confidence <= 1, "evidence.confidence must be between 0 and 1")
    _require(
        isinstance(sources, list) and 0 < len(sources) <= 10,
        "provide 1-10 evidence sources",
    )
    _require(
        all(isinstance(source, str) and 0 < len(source) <= 200 for source in sources),
        "invalid evidence source",
    )

    identity = STS.get_caller_identity()
    current_account = identity["Account"]
    requested_account = str(
        target.get("accountId", event.get("account", current_account))
    )
    _require(
        requested_account == current_account,
        "this deployment only changes resources in its own account",
    )
    region = str(target.get("region", event.get("region", os.environ["AWS_REGION"])))
    _require(
        region == os.environ["AWS_REGION"],
        "this deployment only changes resources in its own Region",
    )

    now = utc_now()
    _require(
        observed_at <= now + timedelta(minutes=1), "evidence timestamp is in the future"
    )
    resource_arn = f"arn:{os.environ.get('AWS_PARTITION', 'aws')}:ec2:{region}:{current_account}:security-group/{group_id}"
    supplied_arn = target.get("resourceArn")
    _require(
        not supplied_arn or supplied_arn == resource_arn,
        "resourceArn does not match the target",
    )

    plan = {
        "schemaVersion": "1.0",
        "requestId": request_id,
        "createdAt": isoformat(now),
        "expiresAt": isoformat(now + timedelta(minutes=30)),
        "mode": mode,
        "environment": environment,
        "target": {
            "accountId": current_account,
            "region": region,
            "resourceArn": resource_arn,
            "groupId": group_id,
        },
        "change": {
            "type": "EC2_REVOKE_PUBLIC_INGRESS",
            "ipProtocol": "tcp",
            "fromPort": from_port,
            "toPort": to_port,
            "cidr": str(network),
        },
        "expectedState": {"publicIngressRuleAbsent": True},
        "compensation": {"type": "EC2_RESTORE_INGRESS_FROM_SNAPSHOT"},
        "evidence": {
            "observedAt": isoformat(observed_at),
            "confidence": confidence,
            "sources": sources,
        },
    }
    plan["planHash"] = calculate_plan_hash(plan)

    item = {
        "requestId": request_id,
        "planHash": plan["planHash"],
        "planJson": canonical_json(plan),
        "status": "PLANNED",
        "createdAt": plan["createdAt"],
        "expiresAt": plan["expiresAt"],
    }
    try:
        TABLE.put_item(Item=item, ConditionExpression="attribute_not_exists(requestId)")
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        existing = TABLE.get_item(
            Key={"requestId": request_id}, ConsistentRead=True
        ).get("Item", {})
        if existing.get("planHash") != plan["planHash"]:
            raise ValueError("requestId was already used for a different plan") from exc
        plan = json.loads(existing["planJson"])

    return {"plan": plan}
