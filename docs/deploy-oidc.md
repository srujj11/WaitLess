# Continuous Deployment Setup with GitHub OIDC (No AWS Access Keys)

WaitLess deploys from GitHub Actions using **OpenID Connect (OIDC)** federation rather than long-lived `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secrets.

## Why OIDC?
- **No static keys to leak:** GitHub issues a short-lived signed JWT per workflow run; AWS STS exchanges it for temporary credentials that expire in minutes.
- **Branch & repo pinned:** The IAM trust policy refuses every repository except `srujj11/WaitLess` and every branch except `refs/heads/main`.

## Step 1 — Create the GitHub OIDC Identity Provider in AWS IAM
1. Open **IAM -> Identity providers -> Add provider**.
2. Provider type: **OpenID Connect**.
3. Provider URL: `https://token.actions.githubusercontent.com`
4. Audience: `sts.amazonaws.com`

## Step 2 — Create the Deploy IAM Role
Attach the following trust policy (replace `<YOUR_ACCOUNT_ID>`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::<YOUR_ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:srujj11/WaitLess:ref:refs/heads/main"
        }
      }
    }
  ]
}
```

Grant the role deploy-only permissions for CloudFormation (`waitless-*`), SAM deployment bucket (`aws-sam-cli-managed-*`), IAM PassRole scoped to Lambda/EventBridge Scheduler, Lambda, API Gateway v2, DynamoDB, Cognito, SQS, SNS, CloudWatch, S3 (`FrontendBucket`), and CloudFront (`CreateInvalidation`).

## Step 3 — Configure GitHub Repository Variable & Environment
1. In GitHub **Settings -> Environments**, create an environment named **`production`** (optionally add yourself as a required reviewer).
2. Add repository variable **`AWS_DEPLOY_ROLE_ARN`** (`arn:aws:iam::<YOUR_ACCOUNT_ID>:role/WaitLessGitHubDeployRole`).
3. Optional: add repository variable **`SMOKE_TEST_QUEUE_ID`** (default `demo-clinic` or a pre-seeded queue ID).
4. **Option A status (`ADR 004`):** Live AWS OIDC setup awaits an active AWS account; until `AWS_DEPLOY_ROLE_ARN` is set, automated `deploy.yml` runs stop early with a clear setup error instead of storing keys.
