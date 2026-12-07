# Amazon Rekognition オンライン身元確認

Amazon Rekognitionを使ったオンライン身元確認フローのサンプルコードです。

このフローでは、顔検出(DetectFace)、顔比較(CompareFace)、およびフェイスライブネス(Face Liveness)を利用して、数秒で実在するユーザーを検出し、身元確認書類の顔画像とユーザの顔が一致するかを確認することで、不正な偽造を防ぐことができます。


## セキュリティに関する注意

このリポジトリはデモと学習のためのサンプルコードです。このままでは本番環境で使えません。このアプリは顔画像と本人確認書類を扱います。どちらも生体情報や個人情報にあたります。

サンプルが備えている対策は次のとおりです。

- すべてのAPIメソッドでCognitoユーザープールのIDトークンを必須にしています。利用者はサインイン画面でメールアドレスを使ってアカウントを作成します。Cognitoはそのアドレスに確認コードを送ります。
- Face Livenessのセッションごとに作成したユーザーを記録します。APIは画像と結果をそのユーザーにだけ返します。アップロード先のキーはそのセッションからサーバー側で決めます。
- IDプールは未認証ユーザーに認証情報を発行しません。サインインしたユーザーに許可する操作は`rekognition:StartFaceLivenessSession`だけです。
- S3の画像は7日で削除されます。署名付きURLの有効期限は5分です。

実際のユーザーに使う前に、少なくとも次を実施してください。

- セキュリティ担当者と設計をレビューし、脅威モデルを作成する。
- 利用者の同意を得て、生体情報に関する法令に従う。
- CORSをフロントエンドのドメインに限定し、AWS WAFとスロットリングを設定し、API Gatewayのアクセスログを有効にする。
- サインアップできる人を決める。自分で作成したユーザーだけに限る場合は、`infra/frontend/cognito/topology.py`で`self_sign_up_enabled=False`にする。CognitoユーザープールのMFAも有効にする。
- 画像の保存期間を決め、必要なら独自のAWS KMSキーで暗号化する。
- 使わなくなったスタックは`cdk destroy`で削除する。

デプロイ後は、スタックの出力にあるAmplifyのURL（`RflWebAPPStatusREACTAPPENVAPIURL...`）を開いてください。「Create Account」でメールアドレスと12文字以上のパスワードを入力し、届いた確認コードを入力するとサインインできます。

## アーキテクチャ

![アーキテクチャ](./imgs/architecture.png)

## コンポーネント
フェイスライブネスは以下の複数のコンポーネントを使用します。

* AWS Amplify SDKとFaceLivenessDetectorコンポーネント
* AWS SDK
* AWS Cloud API

## 前提条件

```sh
# AWS CLIのセットアップ
aws configure
```

ローカル環境にインストールするには、以下の手順が必要です。

1. [Docker](https://www.docker.com/ja-jp/)をローカルにインストールし、Docker Daemonを実行します(CDKのアセットバンドルに必要です)。
1. 公式ドキュメンテーション[の説明](https://docs.aws.amazon.com/cdk/latest/guide/getting_started.html)に従ってAWS CDKをローカルにインストールします。
    - **CDK CLIは最新に保ってください。** 本プロジェクトは`aws-cdk-lib`を比較的新しいバージョンに固定しています。CLIがライブラリより古いと`cdk synth`時に *"Cloud assembly schema version mismatch"* エラーが発生します。`npm install -g aws-cdk@latest`で更新してください(CLI >= 2.1132.0で動作確認済み)。
1. [AWSアカウントにCDKを初期化](https://github.com/aws/aws-cdk/blob/master/design/cdk-bootstrap.md)します。
1. [python.org](http://python.org/)からPython(3.9以降、**3.13以下を推奨**)をインストールします。
    - Python 3.14では現状virtualenvの作成に失敗します(`ensurepip`エラー)。Python 3.13以前を使用してください。例: `python3.13 -m venv .venv`
1. Pythonの仮想環境を作成します。
  ```sh
  python3 -m venv .venv
  ```

1. 仮想環境を有効化します。
  MacOSまたはLinuxの場合
  ```sh
  source .venv/bin/activate
  ```
  Windowsの場合
  ```sh
    .venv\Scripts\activate.bat
  ```

## ソリューションのデプロイ

[one-click.sh](https://github.com/aws-samples/amazon-rekognition-face-liveness/blob/main/one-click.sh)ユーティリティスクリプトは、AWSアカウントにRekognition Face Liveness(rfl)スタックをデプロイする推奨される手順です。依存関係のインストールやOut-Of-Band (OOB)操作の実行など、すべての手順を自動化します。さらに、既存の環境のアップグレードや、将来の要件への対応もサポートしています。

次の表は、上書き可能な環境変数を列挙したものです。このデプロイスクリプトは、同じアカウントおよびリージョン(例:us-east-1のProdとDev)に複数のスタックをデプロイすることをサポートしています。さらに、デフォルト設定では2億人の顔を一意に識別できます。これを超える場合は、rekognition-identity-verification@amazon.comまでご連絡ください。最後に、AWS CloudFormationではAmazon S3バケットとデプロイ先のリージョンが同じである必要があります。これらの値が異なる場合、*create-stack*コマンドは説明付きのエラーで失敗します。

```sh

# 同じリージョンに複数のインスタンスをデプロイすることができます(Prodとdev)
# この値を設定しない場合、デフォルトでは 'Rfl-Prod'になります。
# ランディングゾーン名の値を設定することで、この機能を制御できます。
export RFL_STACK_NAME=Rfl-Prod

# このコマンドを実行すると、依存関係(brew、yum、aptが必要な場合)がインストールされます。
# ローカルマシンの準備ができた後、環境にシンセサイズおよびデプロイされます。
./one-click.sh
```

> **リージョンに関する注意:** CDKはデプロイ先リージョンを、まず`AWS_REGION` / `AWS_DEFAULT_REGION`環境変数から解決し、次にプロファイルの`aws configure get region`にフォールバックします。意図しない値の`AWS_REGION`が設定されていると、そのリージョンにデプロイされます。デプロイ前に環境変数を解除するか、明示的にリージョンを指定してください:
> ```sh
> export CDK_DEFAULT_REGION=us-east-1
> ```

### one-click.shを使わない手動デプロイ(CDK直接実行)

`one-click.sh`は対話式で、`awscliv2`(pipパッケージ)を前提としています。すでにAWS CLIとCDKが設定済みであれば、直接デプロイできます:

```sh
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r infra/requirements.txt
export RFL_STACK_NAME=Rfl-Dev            # 既存スタックを上書きしないよう別名を使用
cdk deploy -a "python3 app.py" --require-approval never
```

## Amplifyアプリをローカルで実行するにはどうすればよいですか?
#まず、frontendディレクトリに.env.localファイルを作成し、以下の内容を記述します。

```
REACT_APP_ENV_API_URL=YOUR_API_GW_STAGE_URL
REACT_APP_IDENTITYPOOL_ID=AMAZON_COGNITO_IDENTITYPOOL_ID
REACT_APP_REGION=AMAZON_COGNITO_APP_REGION 
REACT_APP_USERPOOL_ID=AMAZON_COGNITO_APP_USERPOOL_ID
REACT_APP_WEBCLIENT_ID=AMAZON_COGNITO_APP_WEBCLIENT_ID
```

#依存関係をインストールしてアプリを起動します。

```
npm install
npm start
```

## コードの構成

- [infra](infra)。環境のプロビジョニングのためのCDK自動化
  - [cropface](infra/cropface/)。 身元確認書類の画像アップロード時にトリガーされる、顔検出と顔画像のクロップのバックエンド
  - [facelivenessbackend](infra/facelivenessbackend/)。RFLバックエンド
  - [frontend](infra/frontend/)。Amazon Rekognition Face LivenessのReactフロントエンドWebアプリのインフラ
- [src](src)。Lambdaファンクションやその他のコンピュートコンストラクトのバッキングコード
  - [liveness-session-result](src/backend/start-liveness-session/)。フェイスライブネスセッションを開始するバックエンド
  - [liveness-session-result](src/backend/liveness-session-result/)。フェイスライブネスセッション結果を取得するバックエンド  
  - [frontend](src/frontend)。Amazon Rekognition Face LivenessのReactフロントエンドWebアプリ