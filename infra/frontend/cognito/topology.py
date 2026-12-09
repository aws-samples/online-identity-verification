import builtins
from infra.interfaces import IRflStack
from constructs import Construct
from os import path
from aws_cdk import (
    CfnOutput,
    aws_iam as iam,
    aws_cognito as cognito
)


root_directory = path.dirname(__file__)
bin_directory = path.join(root_directory, "bin")


class FaceLivenessCognito(Construct):
    '''
    Represents the root construct to create Amplify APP
    '''

    # def __init__(self, scope: Construct, id: builtins.str, rfl_stack: IVpcRFLStack) -> None:
    def __init__(self, scope: Construct, id: builtins.str, rfl_stack: IRflStack) -> None:
        super().__init__(scope, id)

        # Users create an account from the sign-in screen with their email
        # address, so no manual step is needed after deployment. Cognito sends
        # a code to verify the address before the first sign-in.
        self.cognito = cognito.UserPool(
            self, "RFL-Cognito-User-Pool", user_pool_name=rfl_stack.stack_name,
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=True)),
            password_policy=cognito.PasswordPolicy(min_length=12),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY)
        # self.cognito.add_client("RFL-Cogito-app", supported_identity_providers=[
        #                         cognito.UserPoolClientIdentityProvider.COGNITO])

        self.client = cognito.UserPoolClient(
            self, "RFL-Cognito-Client", user_pool=self.cognito, user_pool_client_name=rfl_stack.stack_name)

        # Only signed-in users get AWS credentials from the identity pool.
        self.idp = cognito.CfnIdentityPool(self, "RFL-IdentityPool", identity_pool_name=rfl_stack.stack_name, allow_unauthenticated_identities=False, cognito_identity_providers=[cognito.CfnIdentityPool.CognitoIdentityProviderProperty(
            client_id=self.client.user_pool_client_id, provider_name=self.cognito.user_pool_provider_name, server_side_token_check=None)])

        # The FaceLivenessDetector component streams video with these credentials.
        # It needs rekognition:StartFaceLivenessSession only.
        # https://ui.docs.amplify.aws/react/connected-components/liveness
        self.authRole = iam.Role(self, 'RFLIdentityPoolAuthRole',
                                 assumed_by=iam.FederatedPrincipal('cognito-identity.amazonaws.com', conditions=({
                                     "StringEquals": {"cognito-identity.amazonaws.com:aud": self.idp.ref},
                                     "ForAnyValue:StringLike": {"cognito-identity.amazonaws.com:amr": "authenticated"}
                                 }), assume_role_action='sts:AssumeRoleWithWebIdentity'),
                                 description='role for signed-in users of the rfl app',
                                 inline_policies={
                                     'FaceLivenessStreaming': iam.PolicyDocument(statements=[
                                         iam.PolicyStatement(
                                             actions=['rekognition:StartFaceLivenessSession'],
                                             resources=['*'])
                                     ])
                                 })

        self.idpAttachment = cognito.CfnIdentityPoolRoleAttachment(
            self, 'RFL-IdentityPool-Role-Attachment', identity_pool_id=self.idp.ref, roles={"authenticated": self.authRole.role_arn})

        CfnOutput(self, "REACT-APP-IDENTITYPOOL-ID",
            value=self.idp.ref,
            export_name="REACT-APP-IDENTITYPOOL-ID" + rfl_stack.stack_name)
        CfnOutput(self, "REACT-APP-USERPOOL-ID",
            value=self.cognito.user_pool_id,
            export_name="REACT-APP-USERPOOL-ID" + rfl_stack.stack_name)
        CfnOutput(self, "REACT-APP-WEBCLIENT-ID",
            value=self.client.user_pool_client_id,
            export_name="REACT-APP-WEBCLIENT-ID" + rfl_stack.stack_name)