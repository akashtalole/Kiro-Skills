"""Use Bedrock as a constrained adversarial reviewer, never as an authorizer."""

from __future__ import annotations

import json
import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from common import canonical_json

MODEL_ID = os.environ.get("ADVISOR_MODEL_ID", "")
ENABLED = os.environ.get("ADVISOR_ENABLED", "false").lower() == "true"
BEDROCK = boto3.client("bedrock-runtime")


def _fallback(reason: str) -> dict:
    return {
        "mode": "deterministic-fallback",
        "veto": False,
        "raiseRiskBy": 10,
        "concerns": [reason],
        "recommendedChecks": [
            "Confirm the target owner and active traffic before execution."
        ],
    }


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("advisor did not return JSON")
    value = json.loads(text[start : end + 1])
    concerns = value.get("concerns", [])
    checks = value.get("recommendedChecks", [])
    if not isinstance(concerns, list) or not isinstance(checks, list):
        raise TypeError("advisor lists are invalid")
    return {
        "mode": "bedrock-challenger",
        "veto": bool(value.get("veto", False)),
        "raiseRiskBy": min(30, max(0, int(value.get("raiseRiskBy", 0)))),
        "concerns": [str(item)[:300] for item in concerns[:5]],
        "recommendedChecks": [str(item)[:300] for item in checks[:5]],
    }


def handler(event, _context):
    plan = event["plan"]
    if not ENABLED:
        advisor = _fallback(
            "Bedrock challenger is disabled; risk is raised conservatively."
        )
    else:
        prompt = (
            "Review this AWS security-group change as an adversarial safety engineer. "
            "Do not propose commands and do not change the plan. Return only JSON with keys "
            "veto (boolean), raiseRiskBy (integer 0-30), concerns (array), and "
            "recommendedChecks (array). Veto only when evidence indicates likely outage, "
            "wrong target, stale evidence, or non-reversibility. Plan: "
            + canonical_json(plan)
        )
        try:
            result = BEDROCK.converse(
                modelId=MODEL_ID,
                system=[
                    {
                        "text": "You are a read-only change-safety challenger. You cannot authorize or execute changes."
                    }
                ],
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 700, "temperature": 0},
            )
            text = "".join(
                block.get("text", "")
                for block in result["output"]["message"]["content"]
                if "text" in block
            )
            advisor = _parse_json(text)
        except (BotoCoreError, ClientError, KeyError, TypeError, ValueError) as exc:
            # A failed AI review must make the workflow safer, not unavailable.
            advisor = _fallback(f"Bedrock review failed: {type(exc).__name__}")

    return {**event, "advisor": advisor}
