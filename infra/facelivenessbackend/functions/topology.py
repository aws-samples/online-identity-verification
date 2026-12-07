from infra.facelivenessbackend.functions.definitions import FaceLivenessStartLivenessSession,FaceLivenessSessionResult,UploadSignUrl,GetComparefaceResult
from infra.interfaces import IRflStack
import aws_cdk as core
from constructs import Construct
from infra.cropface.topology import CropFace
from infra.facelivenessbackend.bucket.topology import FaceLivenessBucketSet
from aws_cdk import aws_dynamodb as dynamodb, aws_iam as iam

class FaceLivenessFunctionSet(Construct):
  def __init__(self, scope: Construct, id:str, rfl_stack:IRflStack, cropface: CropFace, faceLivenessBucket: FaceLivenessBucketSet, session_table: dynamodb.ITable ) -> None:
    super().__init__(scope, id)

    '''
    Define the functions...
    '''
    default_environment_var = {
      'REGION': core.Stack.of(self).region,
      'rfl_stack_NAME': rfl_stack.rfl_stack_name,
      'UPLOAD_BUCKET': cropface.bucket.bucket_name,
      'CROPED_BUCKET': cropface.faceCroppedBucket.bucket_name,
      'FACELIVENESS_BUCKET': faceLivenessBucket.face_image_bucket.bucket_name,
      'SESSION_TABLE': session_table.table_name
    }

    
    self.start_liveness_session = FaceLivenessStartLivenessSession(self,'StartFaceLivenessSession',
      rfl_stack=rfl_stack,  env=default_environment_var)

    self.liveness_session_result = FaceLivenessSessionResult(self,'FaceLivenessSessionResult',
      rfl_stack=rfl_stack, env=default_environment_var)

    self.upload_signed_url = UploadSignUrl(self,'UploadSignUrl',
      rfl_stack=rfl_stack, env=default_environment_var)
    
    self.get_compareface_result = GetComparefaceResult(self,'getComparefaceResult',
          rfl_stack=rfl_stack, env=default_environment_var)

    '''
    Least-privilege permissions for each function
    '''
    upload_bucket = cropface.bucket
    cropped_bucket = cropface.faceCroppedBucket
    face_bucket = faceLivenessBucket.face_image_bucket

    def allow_rekognition(fn, action):
      fn.add_to_role_policy(iam.PolicyStatement(actions=[action], resources=['*']))

    start = self.start_liveness_session.function
    allow_rekognition(start, 'rekognition:CreateFaceLivenessSession')
    session_table.grant(start, 'dynamodb:PutItem')

    result = self.liveness_session_result.function
    allow_rekognition(result, 'rekognition:GetFaceLivenessSessionResults')
    session_table.grant(result, 'dynamodb:GetItem')
    face_bucket.grant_put(result, 'referenceImage/*')

    upload = self.upload_signed_url.function
    session_table.grant(upload, 'dynamodb:GetItem')
    upload_bucket.grant_put(upload, 'upload/*')

    compare = self.get_compareface_result.function
    allow_rekognition(compare, 'rekognition:CompareFaces')
    session_table.grant(compare, 'dynamodb:GetItem')
    cropped_bucket.grant_read(compare, 'faces/*')
    face_bucket.grant_read(compare, 'referenceImage/*')
