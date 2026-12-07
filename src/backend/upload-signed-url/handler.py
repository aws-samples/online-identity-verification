import json
import os
from logging import Logger

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

logger = Logger(name='PresignURLLambdaFunction')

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
    '''
    True only when the session was created by this user (see start-liveness-session).
    '''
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

    # The object key is derived on the server from a session the caller owns.
    object_key = 'upload/' + session_id + '.jpg'
    try:
        url = boto3.client('s3', config=Config(signature_version='s3v4')).generate_presigned_url(
            'put_object',
            Params={'Bucket': os.getenv('UPLOAD_BUCKET'), 'Key': object_key, 'ContentType': 'image/jpeg'},
            ExpiresIn=EXPIRATION_SECONDS)
    except ClientError as e:
        logger.error(e)
        return response(500, {'error': 'Error generating presigned URL'})

    return response(200, {'body': url})
