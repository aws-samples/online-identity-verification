import aws_cdk as core
import pytest
from aws_cdk.assertions import Template

from infra.topologies import DefaultRflStack


@pytest.fixture(scope="module")
def template():
    app = core.App()
    stack = DefaultRflStack(app, "Rfl-Test", rfl_stack_name="Rfl-Test",
                            env=core.Environment(account="123456789012", region="us-east-1"))
    return Template.from_stack(stack).to_json()


def resources(template, type_name):
    return {k: v for k, v in template["Resources"].items() if v["Type"] == type_name}


def test_every_api_method_requires_cognito_user_pool(template):
    methods = resources(template, "AWS::ApiGateway::Method")
    non_options = {k: v for k, v in methods.items() if v["Properties"]["HttpMethod"] != "OPTIONS"}
    assert len(non_options) == 4
    for name, method in non_options.items():
        props = method["Properties"]
        assert props.get("AuthorizationType") == "COGNITO_USER_POOLS", name
        assert "AuthorizerId" in props, name


def test_api_has_cognito_authorizer(template):
    authorizers = resources(template, "AWS::ApiGateway::Authorizer")
    assert len(authorizers) == 1
    assert list(authorizers.values())[0]["Properties"]["Type"] == "COGNITO_USER_POOLS"


def test_identity_pool_disallows_unauthenticated_identities(template):
    pools = resources(template, "AWS::Cognito::IdentityPool")
    assert len(pools) == 1
    assert list(pools.values())[0]["Properties"]["AllowUnauthenticatedIdentities"] is False


def test_identity_pool_attaches_only_authenticated_role(template):
    attachments = resources(template, "AWS::Cognito::IdentityPoolRoleAttachment")
    roles = list(attachments.values())[0]["Properties"]["Roles"]
    assert set(roles.keys()) == {"authenticated"}


def test_authenticated_role_allows_only_start_face_liveness_session(template):
    roles = resources(template, "AWS::IAM::Role")
    def is_identity_pool_role(role):
        statements = role["Properties"]["AssumeRolePolicyDocument"]["Statement"]
        return any(s.get("Principal", {}).get("Federated") == "cognito-identity.amazonaws.com"
                   for s in statements)

    federated = [r for r in roles.values() if is_identity_pool_role(r)]
    assert len(federated) == 1
    role = federated[0]["Properties"]
    assert "ManagedPolicyArns" not in role
    statements = [s for p in role["Policies"] for s in p["PolicyDocument"]["Statement"]]
    actions = set()
    for s in statements:
        a = s["Action"]
        actions.update(a if isinstance(a, list) else [a])
    assert actions == {"rekognition:StartFaceLivenessSession"}
    assume = str(role["AssumeRolePolicyDocument"])
    assert "authenticated" in assume and "unauthenticated" not in assume


def test_no_role_uses_full_access_managed_policies(template):
    text = str(template)
    assert "AmazonRekognitionFullAccess" not in text
    assert "AmazonS3FullAccess" not in text


def test_session_owner_table_exists(template):
    tables = resources(template, "AWS::DynamoDB::Table")
    assert len(tables) == 1
    props = list(tables.values())[0]["Properties"]
    assert props["KeySchema"] == [{"AttributeName": "sessionId", "KeyType": "HASH"}]
    assert props["TimeToLiveSpecification"]["Enabled"] is True


def test_user_pool_allows_self_sign_up_with_verified_email(template):
    # Users create their own account from the sign-in screen, so deployment
    # stays a single command. Email ownership is verified before sign-in.
    pools = resources(template, "AWS::Cognito::UserPool")
    props = list(pools.values())[0]["Properties"]
    assert props["AdminCreateUserConfig"]["AllowAdminCreateUserOnly"] is False
    assert props["UsernameAttributes"] == ["email"]
    assert props["AutoVerifiedAttributes"] == ["email"]
