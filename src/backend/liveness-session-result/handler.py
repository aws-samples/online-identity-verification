import base64
import json
import os
from logging import Logger

import boto3

s3_client = boto3.client('s3')
rek_client = boto3.client('rekognition')
logger = Logger(name='FaceLivenessLambdaFunction')


class FaceLivenessError(Exception):
    '''
    Represents an error due to Face Liveness Issue.
    '''
    pass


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


def get_session_results(session_id):
    '''
    Get the session result and keep the reference image for CompareFaces.
    Only the fields the frontend displays are returned.
    '''
    try:
        result = rek_client.get_face_liveness_session_results(SessionId=session_id)
    except rek_client.exceptions.SessionNotFoundException:
        raise FaceLivenessError('SessionNotFound')
    except rek_client.exceptions.AccessDeniedException:
        raise FaceLivenessError('AccessDeniedError')
    except rek_client.exceptions.InvalidParameterException:
        raise FaceLivenessError('InvalidParameterException')
    except rek_client.exceptions.ThrottlingException:
        raise FaceLivenessError('ThrottlingException')

    reference = (result.get('ReferenceImage') or {}).get('Bytes')
    body = {
        'SessionId': result.get('SessionId'),
        'Status': result.get('Status'),
        'Confidence': result.get('Confidence'),
    }
    if reference:
        s3_client.put_object(Bucket=os.getenv('FACELIVENESS_BUCKET'),
                             Key='referenceImage/' + session_id + '.jpg',
                             Body=reference, ContentType='image/jpeg')
        body['ReferenceImage'] = {'Bytes': base64.b64encode(reference).decode('ascii')}
    return body


def lambda_handler(event, context):
    owner = caller_sub(event)
    if not owner:
        return response(401, {'error': 'Unauthorized'})

    try:
        session_id = json.loads(event.get('body') or '{}').get('sessionid')
    except (TypeError, ValueError):
        return response(400, {'error': 'Invalid request body'})

    if not is_session_owner(session_id, owner):
        return response(403, {'error': 'Forbidden'})

    try:
        return response(200, get_session_results(session_id))
    except FaceLivenessError as e:
        logger.error(str(e))
        return response(500, {'error': str(e)})
