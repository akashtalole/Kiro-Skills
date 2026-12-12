"""Compensate a verified-bad change from the pre-change snapshot."""

from __future__ import annotations

import os

import boto3
from botocore.exceptions import ClientError
from common import assert_plan_integrity, isoformat, utc_now

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def _permission(plan: dict, description: str | None) -> dict:
    change = plan["change"]
    item = (
        {"CidrIp": change["cidr"]}
        if ":" not in change["cidr"]
        else {"CidrIpv6": change["cidr"]}
    )
    if description:
        item["Description"] = description
    key = "IpRanges" if "CidrIp" in item else "Ipv6Ranges"
    return {
        "IpProtocol": change["ipProtocol"],
        "FromPort": change["fromPort"],
        "ToPort": change["toPort"],
        key: [item],
    }


def handler(event, _context):
    plan = event["plan"]
    assert_plan_integrity(plan)
    snapshot = event["execution"]["snapshot"]
    restored = False
    if snapshot.get("ruleWasPresent"):
        ec2 = boto3.client("ec2", region_name=plan["target"]["region"])
        try:
            ec2.authorize_security_group_ingress(
                GroupId=plan["target"]["groupId"],
                IpPermissions=[_permission(plan, snapshot.get("description"))],
            )
            restored = True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "InvalidPermission.Duplicate":
                restored = True
            else:
                raise
    rollback = {
        "completed": True,
        "restoredRule": restored,
        "completedAt": isoformat(utc_now()),
    }
    TABLE.update_item(
        Key={"requestId": plan["requestId"]},
        UpdateExpression="SET #status = :status, rollbackResult = :result",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":status": "ROLLED_BACK", ":result": "PASS"},
    )
    return {**event, "rollback": rollback}
