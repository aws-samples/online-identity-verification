import builtins

from infra.facelivenessbackend.functions.topology import FaceLivenessFunctionSet
from infra.facelivenessbackend.bucket.topology import FaceLivenessBucketSet
from infra.facelivenessbackend.gateway.topology import FaceLivenessGateway
from json import dumps
from infra.interfaces import IRflStack
from constructs import Construct
from infra.cropface.topology import CropFace
import aws_cdk as core
from aws_cdk import aws_cognito as cognito, aws_dynamodb as dynamodb

class FaceLiveness(Construct):
  def __init__(self, scope: Construct, id: builtins.str, rfl_stack:IRflStack, cropface: CropFace, user_pool: cognito.IUserPool) -> None:
    super().__init__(scope, id)

    '''
    Create the Bucket 
    '''
    self.bucket = FaceLivenessBucketSet(self,'Bucket',
      rfl_stack=rfl_stack)
    
    '''
    Records which signed-in user owns each Face Liveness session
    '''
    self.session_table = dynamodb.Table(self, 'SessionOwnerTable',
      partition_key=dynamodb.Attribute(name='sessionId', type=dynamodb.AttributeType.STRING),
      billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
      time_to_live_attribute='expiresAt',
      encryption=dynamodb.TableEncryption.AWS_MANAGED,
      removal_policy=core.RemovalPolicy.DESTROY)

    '''
    Declare the function set that powers the backend
    '''
    self.functions = FaceLivenessFunctionSet(self,'Functions',
      rfl_stack=rfl_stack, cropface=cropface, faceLivenessBucket=self.bucket,
      session_table=self.session_table)

    '''
    Create an Amazon API Gateway 
    '''
    self.api_gateway = FaceLivenessGateway(self,'Gateway', rfl_stack=rfl_stack, user_pool=user_pool)

    self.api_gateway.bind_start_liveness_session(self.functions)

    self.api_gateway.bind_liveness_session_result(self.functions)
    
    self.api_gateway.bind_upload_signed_url(self.functions)

    self.api_gateway.bind_get_compareface_result(self.functions)

