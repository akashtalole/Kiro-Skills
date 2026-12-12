"""Verify the declared postcondition from live AWS state."""

from __future__ import annotations

import os

import boto3
from common import assert_plan_integrity, isoformat, utc_now

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def _rule_present(group: dict, plan: dict) -> bool:
    change = plan["change"]
    range_key = "IpRanges" if ":" not in change["cidr"] else "Ipv6Ranges"
    cidr_key = "CidrIp" if range_key == "IpRanges" else "CidrIpv6"
    for permission in group.get("IpPermissions", []):
        if (
            permission.get("IpProtocol") == change["ipProtocol"]
            and permission.get("FromPort") == change["fromPort"]
            and permission.get("ToPort") == change["toPort"]
            and any(
                item.get(cidr_key) == change["cidr"]
                for item in permission.get(range_key, [])
            )
        ):
            return True
    return False


def handler(event, _context):
    plan = event["plan"]
    assert_plan_integrity(plan)
    ec2 = boto3.client("ec2", region_name=plan["target"]["region"])
    group = ec2.describe_security_groups(GroupIds=[plan["target"]["groupId"]])[
        "SecurityGroups"
    ][0]
    verified = not _rule_present(group, plan)
    verification = {
        "verified": verified,
        "checkedAt": isoformat(utc_now()),
        "postcondition": "target public ingress rule is absent",
    }
    TABLE.update_item(
        Key={"requestId": plan["requestId"]},
        UpdateExpression="SET #status = :status, verificationResult = :result",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "VERIFIED" if verified else "VERIFICATION_FAILED",
            ":result": "PASS" if verified else "FAIL",
        },
    )
    return {**event, "verification": verification}
