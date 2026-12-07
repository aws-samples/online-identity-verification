import base64
import importlib.util
import json
import os
from unittest.mock import MagicMock
from urllib.parse import urlparse, parse_qs

import boto3
import pytest
from moto import mock_aws

TABLE = "sessions"
UPLOAD_BUCKET = "upload-bucket"
CROPPED_BUCKET = "cropped-bucket"
FACE_BUCKET = "face-bucket"
OWNER = "owner-sub"
OTHER = "attacker-sub"
SESSION = "11111111-2222-3333-4444-555555555555"


def load(name):
    path = os.path.join("src", "backend", name, "handler.py")
    spec = importlib.util.spec_from_file_location(f"handler_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def event(sub=None, query=None, body=None):
    ev = {"queryStringParameters": query, "body": json.dumps(body) if body is not None else None,
          "requestContext": {}}
    if sub:
        ev["requestContext"]["authorizer"] = {"claims": {"sub": sub}}
    return ev


@pytest.fixture(autouse=True)
def aws(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("SESSION_TABLE", TABLE)
    monkeypatch.setenv("UPLOAD_BUCKET", UPLOAD_BUCKET)
    monkeypatch.setenv("CROPED_BUCKET", CROPPED_BUCKET)
    monkeypatch.setenv("FACELIVENESS_BUCKET", FACE_BUCKET)
    with mock_aws():
        ddb = boto3.client("dynamodb")
        ddb.create_table(TableName=TABLE, BillingMode="PAY_PER_REQUEST",
                         KeySchema=[{"AttributeName": "sessionId", "KeyType": "HASH"}],
                         AttributeDefinitions=[{"AttributeName": "sessionId", "AttributeType": "S"}])
        s3 = boto3.client("s3")
        for b in (UPLOAD_BUCKET, CROPPED_BUCKET, FACE_BUCKET):
            s3.create_bucket(Bucket=b)
        yield


def store_owner(owner=OWNER, session=SESSION):
    boto3.client("dynamodb").put_item(TableName=TABLE, Item={
        "sessionId": {"S": session}, "owner": {"S": owner}, "expiresAt": {"N": "9999999999"}})


# --- start-liveness-session -------------------------------------------------

def test_start_session_requires_identity():
    h = load("start-liveness-session")
    h.rek_client = MagicMock()
    res = h.lambda_handler(event(), None)
    assert res["statusCode"] == 401
    h.rek_client.create_face_liveness_session.assert_not_called()


def test_start_session_records_owner():
    h = load("start-liveness-session")
    h.rek_client = MagicMock()
    h.rek_client.create_face_liveness_session.return_value = {"SessionId": SESSION}
    res = h.lambda_handler(event(sub=OWNER), None)
    assert res["statusCode"] == 200
    assert json.loads(res["body"]) == {"sessionId": SESSION}
    item = boto3.client("dynamodb").get_item(TableName=TABLE, Key={"sessionId": {"S": SESSION}})["Item"]
    assert item["owner"]["S"] == OWNER


# --- upload-signed-url --------------------------------------------------------

def test_upload_url_requires_identity():
    store_owner()
    res = load("upload-signed-url").lambda_handler(event(query={"sessionid": SESSION}), None)
    assert res["statusCode"] == 401


def test_upload_url_rejects_other_users_session():
    store_owner()
    res = load("upload-signed-url").lambda_handler(event(sub=OTHER, query={"sessionid": SESSION}), None)
    assert res["statusCode"] == 403


def test_upload_url_rejects_unknown_session():
    res = load("upload-signed-url").lambda_handler(event(sub=OWNER, query={"sessionid": SESSION}), None)
    assert res["statusCode"] == 403


def test_upload_url_ignores_caller_chosen_key():
    store_owner()
    res = load("upload-signed-url").lambda_handler(
        event(sub=OWNER, query={"sessionid": SESSION, "key": "../victim"}), None)
    assert res["statusCode"] == 200
    url = json.loads(res["body"])["body"]
    assert urlparse(url).path.endswith(f"/upload/{SESSION}.jpg")


# --- compareface --------------------------------------------------------------

def test_compareface_rejects_other_users_session():
    store_owner()
    h = load("compareface")
    res = h.lambda_handler(event(sub=OTHER, query={"sessionid": SESSION}), None)
    assert res["statusCode"] == 403


def test_compareface_returns_short_lived_url_to_owner(monkeypatch):
    store_owner()
    h = load("compareface")
    fake = MagicMock()
    fake.compare_faces.return_value = {"FaceMatches": [{"Similarity": 98.5}]}
    real_client = boto3.client
    monkeypatch.setattr(h.boto3, "client", lambda name, *a, **k: fake if name == "rekognition" else real_client(name, *a, **k))
    res = h.lambda_handler(event(sub=OWNER, query={"sessionid": SESSION}), None)
    assert res["statusCode"] == 200
    body = json.loads(res["body"])
    assert body["similarityScore"] == 98.5
    qs = parse_qs(urlparse(body["croppedImage"]).query)
    assert int(qs["X-Amz-Expires"][0]) <= 300
    assert urlparse(body["croppedImage"]).path.endswith(f"/faces/{SESSION}.jpg")


# --- liveness-session-result --------------------------------------------------

def test_session_result_requires_identity():
    store_owner()
    h = load("liveness-session-result")
    h.rek_client = MagicMock()
    res = h.lambda_handler(event(body={"sessionid": SESSION}), None)
    assert res["statusCode"] == 401
    h.rek_client.get_face_liveness_session_results.assert_not_called()


def test_session_result_rejects_other_users_session():
    store_owner()
    h = load("liveness-session-result")
    h.rek_client = MagicMock()
    res = h.lambda_handler(event(sub=OTHER, body={"sessionid": SESSION}), None)
    assert res["statusCode"] == 403
    h.rek_client.get_face_liveness_session_results.assert_not_called()


def test_session_result_returns_reference_image_to_owner_only_fields():
    store_owner()
    h = load("liveness-session-result")
    h.rek_client = MagicMock()
    h.rek_client.get_face_liveness_session_results.return_value = {
        "SessionId": SESSION, "Status": "SUCCEEDED", "Confidence": 99.1,
        "ReferenceImage": {"Bytes": b"jpegbytes"}, "AuditImages": [{"Bytes": b"audit"}]}
    res = h.lambda_handler(event(sub=OWNER, body={"sessionid": SESSION}), None)
    assert res["statusCode"] == 200
    body = json.loads(res["body"])
    assert body["SessionId"] == SESSION
    assert body["Confidence"] == 99.1
    assert base64.b64decode(body["ReferenceImage"]["Bytes"]) == b"jpegbytes"
    assert "AuditImages" not in body
    obj = boto3.client("s3").get_object(Bucket=FACE_BUCKET, Key=f"referenceImage/{SESSION}.jpg")
    assert obj["Body"].read() == b"jpegbytes"
