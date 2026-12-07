import json
import os
from logging import Logger

import boto3
from botocore.config import Config

logger = Logger(name='CompareFaceLambdaFunction')

EXPIRATION_SECONDS = 300


def response(status, body):
    return {
        'statusCode': status,
        'body': json.dumps(body),
        'headers': {
            'Access-Control-Allow-Origin': '*',
            'Content-Type': 'application/json'
        }
    }


def caller_sub(event):
    claims = ((event or {}).get('requestContext') or {}).get('authorizer', {}).get('claims') or {}
    return claims.get('sub')


def is_session_owner(session_id, owner):
    if not session_id or not owner:
        return False
    item = boto3.client('dynamodb').get_item(
        TableName=os.environ['SESSION_TABLE'],
        Key={'sessionId': {'S': session_id}},
        ConsistentRead=True,
    ).get('Item')
    return bool(item) and item.get('owner', {}).get('S') == owner


def lambda_handler(event, context):
    owner = caller_sub(event)
    if not owner:
        return response(401, {'error': 'Unauthorized'})

    session_id = (event.get('queryStringParameters') or {}).get('sessionid')
    if not is_session_owner(session_id, owner):
        return response(403, {'error': 'Forbidden'})

    cropped_bucket = os.getenv('CROPED_BUCKET')
    cropped_key = 'faces/' + session_id + '.jpg'
    reference_key = 'referenceImage/' + session_id + '.jpg'
    try:
        cropped_url = boto3.client('s3', config=Config(signature_version='s3v4')).generate_presigned_url(
            'get_object',
            Params={'Bucket': cropped_bucket, 'Key': cropped_key},
            ExpiresIn=EXPIRATION_SECONDS)
        result = boto3.client('rekognition').compare_faces(
            SourceImage={'S3Object': {'Bucket': cropped_bucket, 'Name': cropped_key}},
            TargetImage={'S3Object': {'Bucket': os.getenv('FACELIVENESS_BUCKET'), 'Name': reference_key}},
            SimilarityThreshold=50)
    except Exception as e:
        logger.error(f"Error comparing faces: {e}")
        return response(500, {'error': 'Failed to compare faces.'})

    matches = result.get('FaceMatches') or []
    similarity_score = matches[0]['Similarity'] if matches else 0
    return response(200, {'croppedImage': cropped_url, 'similarityScore': similarity_score})
