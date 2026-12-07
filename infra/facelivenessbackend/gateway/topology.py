import builtins
from infra.facelivenessbackend.functions.topology import FaceLivenessFunctionSet
from json import dumps
from infra.interfaces import IRflStack
from constructs import Construct
from aws_cdk import (
  aws_iam as iam,
  aws_apigateway as api,
  aws_ssm as ssm,
  aws_cognito as cognito,
)



class FaceLivenessGateway(Construct):
  '''
  Represents the root User Portal using API Gateway Construct.
  '''  
  @property
  def component_name(self)->str:
    return self.__class__.__name__

  def __init__(self, scope: Construct, id: builtins.str, rfl_stack:IRflStack, user_pool: cognito.IUserPool) -> None:
    super().__init__(scope, id)
    
    # Define the gateway...
    self.rest_api = api.RestApi(self,'FaceLiveness',
      rest_api_name='{}-FaceLiveness'.format(rfl_stack.rfl_stack_name),
      description='Gateway for {}'.format(self.component_name))
    
    # Specify the role to use with integrations...
    self.role = iam.Role(self,'Role',
      assumed_by=iam.ServicePrincipal(service='apigateway'),
   )

    # Every method requires a Cognito User Pool ID token.
    self.authorizer = api.CognitoUserPoolsAuthorizer(self, 'Authorizer',
      cognito_user_pools=[user_pool])

    # Return CORS headers on 4XX/5XX produced by API Gateway itself (e.g. 401)
    # so the browser can read the error.
    for response_type in (api.ResponseType.DEFAULT_4_XX, api.ResponseType.DEFAULT_5_XX):
      self.rest_api.add_gateway_response(response_type.response_type,
        type=response_type,
        response_headers={'Access-Control-Allow-Origin': "'*'"})


  def rest_api_url(self):
        return self.rest_api.url


  def bind_upload_signed_url(self, functions: FaceLivenessFunctionSet) -> api.ProxyResource:
      """
      Configure the service integration
      :param integration_http_method: The http method 
      """
      self.__bind_lambda_function(
          "uploadsignedurl", functions.upload_signed_url.function, "GET", True
      )



  def bind_start_liveness_session(self, functions: FaceLivenessFunctionSet) -> api.ProxyResource:
      """
      Configure the service integration
      :param integration_http_method: The http method 
      """
      self.__bind_lambda_function(
          "createfacelivenesssession", functions.start_liveness_session.function, "GET"
      )

  def bind_liveness_session_result(self, functions: FaceLivenessFunctionSet) -> api.ProxyResource:
      """
      Configure the service integration
      :param integration_http_method: The http method 
      """
      self.__bind_lambda_function(
          "getfacelivenesssessionresults", functions.liveness_session_result.function, "POST"
      )


  def bind_get_compareface_result(self, functions: FaceLivenessFunctionSet) -> api.ProxyResource:
      """
      Configure the service integration
      :param integration_http_method: The http method 
      """
      self.__bind_lambda_function(
          "getcomparefaceresult", functions.get_compareface_result.function, "GET", True
      )


  def __bind_lambda_function(self,resource_name: str,functions: FaceLivenessFunctionSet,integration_http_method: str,proxy: bool=True) -> None:
      # Proxy integration passes the authorizer claims to the function,
      # which checks that the caller owns the requested session.
      integration = api.LambdaIntegration(functions, proxy=True)

      """
      Configure the /resource-name...
      """
      resource = self.rest_api.root.add_resource(
          path_part=resource_name,
          default_cors_preflight_options=api.CorsOptions(
              allow_origins=api.Cors.ALL_ORIGINS,
              allow_methods=["OPTIONS", integration_http_method],
              allow_headers=["Authorization", "Content-Type"],
          ),
      )

      resource.add_method(
          http_method=integration_http_method,
          integration=integration,
          authorization_type=api.AuthorizationType.COGNITO,
          authorizer=self.authorizer,
      )
