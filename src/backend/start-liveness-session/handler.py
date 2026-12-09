import json
import os
import time
from logging import Logger

import boto3

rek_client = boto3.client('rekognition')
logger = Logger(name='FaceLivenessLambdaFunction')

SESSION_TTL_SECONDS = 24 * 60 * 60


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
    '''
    Returns the Cognito user (sub) verified by the API Gateway authorizer.
    '''
    claims = ((event or {}).get('requestContext') or {}).get('authorizer', {}).get('claims') or {}
    return claims.get('sub')


def create_session():
    '''
    Create a Face Liveness session.
    '''
    try:
        return rek_client.create_face_liveness_session().get('SessionId')
    except rek_client.exceptions.AccessDeniedException:
        logger.error('Access Denied Error')
        raise FaceLivenessError('AccessDeniedError')
    except rek_client.exceptions.InternalServerError:
        logger.error('InternalServerError')
        raise FaceLivenessError('InternalServerError')
    except rek_client.exceptions.InvalidParameterException:
        logger.error('InvalidParameterException')
        raise FaceLivenessError('InvalidParameterException')
    except rek_client.exceptions.ThrottlingException:
        logger.error('ThrottlingException')
        raise FaceLivenessError('ThrottlingException')
    except rek_client.exceptions.ProvisionedThroughputExceededException:
        logger.error('ProvisionedThroughputExceededException')
        raise FaceLivenessError('ProvisionedThroughputExceededException')


def lambda_handler(event, context):
    '''
    Creates a session and records the signed-in user as its owner.
    '''
    owner = caller_sub(event)
    if not owner:
        return response(401, {'error': 'Unauthorized'})

    session_id = create_session()
    boto3.client('dynamodb').put_item(
        TableName=os.environ['SESSION_TABLE'],
        Item={
            'sessionId': {'S': session_id},
            'owner': {'S': owner},
            'expiresAt': {'N': str(int(time.time()) + SESSION_TTL_SECONDS)},
        },
        ConditionExpression='attribute_not_exists(sessionId)',
    )
    return response(200, {'sessionId': session_id})
