"""Verify the signed plan, snapshot state, and run one allowlisted adapter."""

from __future__ import annotations

import base64
import json
import os

import boto3
from botocore.exceptions import ClientError
from common import assert_plan_integrity, canonical_json, isoformat, parse_time, utc_now

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
KMS = boto3.client("kms")


def _permission(plan: dict, description: str | None = None) -> dict:
    change = plan["change"]
    range_value = (
        {"CidrIp": change["cidr"]}
        if ":" not in change["cidr"]
        else {"CidrIpv6": change["cidr"]}
    )
    if description:
        range_value["Description"] = description
    range_key = "IpRanges" if "CidrIp" in range_value else "Ipv6Ranges"
    return {
        "IpProtocol": change["ipProtocol"],
        "FromPort": change["fromPort"],
        "ToPort": change["toPort"],
        range_key: [range_value],
    }


def _find_description(group: dict, plan: dict) -> tuple[bool, str | None]:
    change = plan["change"]
    range_key = "IpRanges" if ":" not in change["cidr"] else "Ipv6Ranges"
    cidr_key = "CidrIp" if range_key == "IpRanges" else "CidrIpv6"
    for permission in group.get("IpPermissions", []):
        if (
            permission.get("IpProtocol") == change["ipProtocol"]
            and permission.get("FromPort") == change["fromPort"]
            and permission.get("ToPort") == change["toPort"]
        ):
            for item in permission.get(range_key, []):
                if item.get(cidr_key) == change["cidr"]:
                    return True, item.get("Description")
    return False, None


def handler(event, _context):
    plan = event["plan"]
    policy = event["policy"]
    attestation = event["attestation"]
    assert_plan_integrity(plan)
    if parse_time(plan["expiresAt"]) <= utc_now():
        raise ValueError("plan expired before execution")
    if policy["decision"] not in {"AUTO", "APPROVAL"}:
        raise ValueError("policy did not authorize execution")
    if policy["decision"] == "APPROVAL" and not event.get("approval", {}).get(
        "approved"
    ):
        raise ValueError("required approval is absent")

    verified = KMS.verify(
        KeyId=attestation["keyId"],
        Message=bytes.fromhex(plan["planHash"]),
        MessageType="DIGEST",
        Signature=base64.b64decode(attestation["signature"]),
        SigningAlgorithm=attestation["algorithm"],
    )
    if not verified.get("SignatureValid"):
        raise ValueError("plan signature is invalid")

    request_id = plan["requestId"]
    existing = TABLE.get_item(Key={"requestId": request_id}, ConsistentRead=True).get(
        "Item", {}
    )
    if existing.get("executionState") == "EXECUTED" and existing.get("executionJson"):
        return {**event, "execution": json.loads(existing["executionJson"])}
    try:
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET executionState = :running, #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":running": "RUNNING", ":status": "EXECUTING"},
            ConditionExpression="attribute_not_exists(executionState)",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise RuntimeError(
                "request is already executing or requires operator recovery"
            ) from exc
        raise

    ec2 = boto3.client("ec2", region_name=plan["target"]["region"])
    changed = False
    snapshot = None
    try:
        groups = ec2.describe_security_groups(GroupIds=[plan["target"]["groupId"]])[
            "SecurityGroups"
        ]
        if len(groups) != 1:
            raise RuntimeError("security group lookup was not unique")
        present, description = _find_description(groups[0], plan)
        snapshot = {"ruleWasPresent": present, "description": description}
        if present:
            ec2.revoke_security_group_ingress(
                GroupId=plan["target"]["groupId"],
                IpPermissions=[_permission(plan)],
            )
            changed = True
        execution = {
            "status": "CHANGED" if changed else "NOOP",
            "executedAt": isoformat(utc_now()),
            "snapshot": snapshot,
        }
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET executionState = :done, #status = :status, executionJson = :result",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":done": "EXECUTED",
                ":status": "EXECUTED",
                ":result": canonical_json(execution),
            },
        )
        return {**event, "execution": execution}
    except Exception:
        if changed and snapshot:
            try:
                ec2.authorize_security_group_ingress(
                    GroupId=plan["target"]["groupId"],
                    IpPermissions=[_permission(plan, snapshot.get("description"))],
                )
            except ClientError as rollback_error:
                if (
                    rollback_error.response["Error"]["Code"]
                    != "InvalidPermission.Duplicate"
                ):
                    raise RuntimeError(
                        "execution failed and inline compensation also failed"
                    ) from rollback_error
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET executionState = :failed, #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":failed": "FAILED",
                ":status": "EXECUTION_FAILED",
            },
        )
        raise
