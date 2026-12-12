"""Task-token approval broker: notifications contain no Step Functions token."""

from __future__ import annotations

import json
import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from common import canonical_json, response

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
SNS = boto3.client("sns")
SFN = boto3.client("stepfunctions")
TOPIC_ARN = os.environ.get("APPROVAL_TOPIC_ARN", "")
API_URL = os.environ.get("APPROVAL_API_URL", "")


def request_handler(event, _context):
    token = event["taskToken"]
    plan = event["plan"]
    policy = event["policy"]
    TABLE.update_item(
        Key={"requestId": plan["requestId"]},
        UpdateExpression="SET #status = :status, taskToken = :token",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "AWAITING_APPROVAL",
            ":token": token,
            ":hash": plan["planHash"],
        },
        ConditionExpression="planHash = :hash",
    )
    if TOPIC_ARN:
        message = {
            "requestId": plan["requestId"],
            "resourceArn": plan["target"]["resourceArn"],
            "change": plan["change"],
            "riskScore": policy["riskScore"],
            "reasons": policy["reasons"],
            "decisionEndpoint": f"{API_URL}requests/{plan['requestId']}/decision",
            "instructions": "POST an IAM-SigV4 signed JSON body: {approved: true|false, reason: string}",
        }
        SNS.publish(
            TopicArn=TOPIC_ARN,
            Subject=f"AEGIS approval required: {plan['requestId']}",
            Message=canonical_json(message),
        )
    return {"queued": True}


def decision_handler(event, _context):
    request_id = (event.get("pathParameters") or {}).get("requestId", "")
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return response(400, {"error": "body must be valid JSON"})
    approved = body.get("approved")
    reason = body.get("reason")
    if (
        not isinstance(approved, bool)
        or not isinstance(reason, str)
        or not reason.strip()
    ):
        return response(
            400, {"error": "approved must be boolean and reason must be non-empty"}
        )

    item = TABLE.get_item(Key={"requestId": request_id}, ConsistentRead=True).get(
        "Item"
    )
    if not item:
        return response(404, {"error": "request not found"})
    if item.get("status") != "AWAITING_APPROVAL" or not item.get("taskToken"):
        return response(409, {"error": "request is not awaiting approval"})

    identity = (event.get("requestContext") or {}).get("identity") or {}
    approver = (
        identity.get("userArn")
        or identity.get("caller")
        or "iam-authenticated-principal"
    )
    callback = {"approved": approved, "reason": reason[:500], "approver": approver}
    try:
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET #status = :dispatching",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":waiting": "AWAITING_APPROVAL",
                ":dispatching": "APPROVAL_DISPATCHING",
            },
            ConditionExpression="#status = :waiting",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(409, {"error": "approval was already submitted"})
        raise

    try:
        SFN.send_task_success(
            taskToken=item["taskToken"], output=canonical_json(callback)
        )
    except (BotoCoreError, ClientError):
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET #status = :waiting",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":waiting": "AWAITING_APPROVAL"},
        )
        raise

    TABLE.update_item(
        Key={"requestId": request_id},
        UpdateExpression="SET #status = :status, approvedBy = :approver, approvalReason = :reason REMOVE taskToken",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": "APPROVED" if approved else "REJECTED",
            ":approver": approver,
            ":reason": reason[:500],
        },
    )
    return response(
        202, {"requestId": request_id, "accepted": True, "approved": approved}
    )


def expire_handler(event, _context):
    """Invalidate a callback token after the approval window closes."""
    request_id = event["plan"]["requestId"]
    try:
        TABLE.update_item(
            Key={"requestId": request_id},
            UpdateExpression="SET #status = :expired REMOVE taskToken",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":waiting": "AWAITING_APPROVAL",
                ":expired": "APPROVAL_TIMED_OUT",
            },
            ConditionExpression="#status = :waiting",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    return event
