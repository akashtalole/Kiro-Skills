"""Create a KMS signature over the immutable plan digest."""

from __future__ import annotations

import base64
import os

import boto3
from common import assert_plan_integrity, isoformat, utc_now

KMS = boto3.client("kms")
KEY_ID = os.environ["SIGNING_KEY_ID"]
ALGORITHM = "RSASSA_PSS_SHA_256"


def handler(event, _context):
    plan = event["plan"]
    assert_plan_integrity(plan)
    signed = KMS.sign(
        KeyId=KEY_ID,
        Message=bytes.fromhex(plan["planHash"]),
        MessageType="DIGEST",
        SigningAlgorithm=ALGORITHM,
    )
    attestation = {
        "keyId": signed["KeyId"],
        "algorithm": ALGORITHM,
        "signedAt": isoformat(utc_now()),
        "signature": base64.b64encode(signed["Signature"]).decode("ascii"),
    }
    return {**event, "attestation": attestation}
