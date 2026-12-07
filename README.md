# Amazon Rekognition online identity verification

A sample code to implement online identity verification flow with Amazon Rekognition.

This flow use Detectface Compareface and Face Liveness to detect real users and deter bad actors using spoofs in seconds during facial verification and check if real user face match identity verification doc face image .


## Security notice

This repository is sample code for demonstration and learning. It is not ready for production use as is. The app handles face images and identity documents, which are biometric and personal data.

What the sample does:

- Every API method requires a Cognito User Pool ID token. Users create an account with their email address on the sign-in screen, and Cognito verifies the address with a code.
- Each Face Liveness session is recorded with the user who created it. The API returns images and results only to that user, and the upload key is derived on the server from that session.
- The identity pool does not issue credentials to unauthenticated users. Signed-in users get `rekognition:StartFaceLivenessSession` only.
- Images in the S3 buckets expire after 7 days. Presigned URLs expire after 5 minutes.

Before you use it with real users, at least do the following:

- Review the design with your security team and complete a threat model.
- Get consent from users and follow the laws on biometric data that apply to you.
- Restrict CORS to your frontend domain, add AWS WAF and throttling, and enable API Gateway access logs.
- Decide who may sign up. To allow only users you create, set `self_sign_up_enabled=False` in `infra/frontend/cognito/topology.py`. Also turn on MFA in the Cognito user pool.
- Decide how long to keep images, and encrypt them with your own AWS KMS key if required.
- Delete stacks you no longer use: `cdk destroy`.

### Use the app

Open the Amplify URL in the stack outputs (`RflWebAPPStatusREACTAPPENVAPIURL...`). Choose **Create Account**, enter your email address and a password of at least 12 characters, and enter the code that Cognito sends to that address.

### Run the tests

```sh
pip install -r infra/requirements.txt pytest moto
python -m pytest tests
(cd src/frontend && npm ci && npm test)
```

## Architecture

![Architetcture](./docs/imgs/architecture.png)

## Components
Face Liveness uses multiple components:

* AWS Amplify SDK with FaceLivenessDetector component
* AWS SDKs
* AWS Cloud APIs


## Prerequisites


```sh
# Setup the AWS CLI
aws configure                                                                     
```

Locally installing on a workstation requires the following steps. 

1. Locally install [Docker](https://www.docker.com/ja-jp/) and Docker Daemon is running (required for CDK asset bundling)
1. Locally install AWS CDK as the [official documentation](https://docs.aws.amazon.com/cdk/latest/guide/getting_started.html) describes.
    - **Keep the CDK CLI up to date.** This project pins `aws-cdk-lib` to a recent version. If the CLI is older than the library you will see a *"Cloud assembly schema version mismatch"* error during `cdk synth`. Upgrade with `npm install -g aws-cdk@latest` (CLI >= 2.1132.0 is known to work).
1. [Bootstrap CDK for AWS Account](https://github.com/aws/aws-cdk/blob/master/design/cdk-bootstrap.md) 
1. Install Python (>=3.9, **<=3.13 recommended**) from [python.org](http://python.org/)
    - Python 3.14 currently fails to create a virtualenv here (`ensurepip` error). Use Python 3.13 or earlier, e.g. `python3.13 -m venv .venv`.
1. Create a Python virtual environment
  ```sh
  python3 -m venv .venv                                      
  ```

1. Activate virtual environment
  On MacOS or Linux
  ```sh
  source .venv/bin/activate                                       
  ```
  On Windows
  ```sh
    .venv\Scripts\activate.bat                                        
  ```



## Solution Deployment

The [one-click.sh](https://github.com/aws-samples/amazon-rekognition-face-liveness/blob/main/one-click.sh) utility script is the recommended procedure for deploying a Rekognition Face Liveness(rfl) stack into an AWS Account.  It automates every step including installing missing dependency and executing all Out-Of-Band (OOB) operations.  Additionally, there is support for upgrading existing environments and seamlessly handling any future requirements.  


This table enumerates the overridable environment variables.  The deployment script supports deploying multiple stacks within the same account (but only us-east-1 region).  Additionally, the default settings support 200M unique faces.  Please contact us at rekognition-identity-verification@amazon.com for instructions beyond this threshold.  Lastly, AWS CloudFormation requires the Amazon S3 bucket and deployment only in us-east-1 region.  When these values differ the *create-stack* command fails with a descriptive error.

```sh

# You can deploy multiple instances (e.g. Dev and Test)
# If this value is not set then it defaults to 'Rfl-Prod'
# You control this functionality by setting the Landing Zone Name value
export RFL_STACK_NAME=Rfl-Prod

# Running this command will install any dependencies (brew, yum, or apt required)
# After preparing the local machine it will synthesize and deploy into your environment.
./one-click.sh
```

> **Note on region:** CDK resolves the target region from `AWS_REGION` / `AWS_DEFAULT_REGION` first, then falls back to the profile's `aws configure get region`. If an `AWS_REGION` env var is set to something other than what you intend, the stack deploys there. Unset it or export the region explicitly before deploying:
> ```sh
> export CDK_DEFAULT_REGION=us-east-1
> ```

### Deploying without one-click.sh (manual CDK)

`one-click.sh` is interactive and assumes `awscliv2` (the pip package). If you already have the AWS CLI and CDK configured, you can deploy directly:

```sh
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r infra/requirements.txt
export RFL_STACK_NAME=Rfl-Dev            # use a distinct name to avoid clobbering an existing stack
cdk deploy -a "python3 app.py" --require-approval never
```


## How do I run the amplify app locally
#First create a .env.local file in the frontend directory with the following contents:

```
REACT_APP_ENV_API_URL=https://YOUR_API_GW_STAGE_URL
REACT_APP_IDENTITYPOOL_ID=AMAZON_COGNITO_IDENTITYPOOL_ID
REACT_APP_REGION=AMAZON_COGNITO_APP_REGION
REACT_APP_USERPOOL_ID=AMAZON_COGNITO_APP_USERPOOL_ID
REACT_APP_WEBCLIENT_ID=AMAZON_COGNITO_APP_WEBCLIENT_ID


```

#Install depedency and start the app

```
npm install
npm start

```


## How is the code organized


- [infra](infra).  CDK Automation for provisioning the environment(s)
  - [cropface](infra/cropface/).  detectface and crop face image backend triggered by  identity verification doc image upload
  - [facelivenessbackend](infra/facelivenessbackend/).  The RFL backend
  - [frontend](infra/frontend/). React Frontend Web App infra for Amazon Rekognition Face Liveness
- [src](src).  The backing code for Lambdas functions and other compute constructs
  - [liveness-session-result](src/backend/start-liveness-session/).  Backent to start the Face Liveness Session
  - [liveness-session-result](src/backend/liveness-session-result/).  Backent to get the Face Liveness Session Result
  - [frontend](src/frontend).  React Frontend Web App for Amazon Rekognition Face Liveness


