# WaitLess — AWS Teardown & Redeploy Guide

Use this checklist whenever you want to tear down a deployed AWS stack so ongoing charges drop strictly to **$0.00**.

> **Option A Note (`ADR 004`):** If you have never deployed to AWS yet, zero AWS resources exist and there is nothing to tear down.

---

## Step 1 — Empty and Delete the Frontend S3 Bucket
CloudFormation refuses to delete a non-empty S3 bucket (`FrontendBucket`):
```bash
BUCKET_NAME=$(aws cloudformation describe-stacks \
  --stack-name waitless-prod \
  --region ap-south-1 \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" \
  --output text)

aws s3 rm "s3://${BUCKET_NAME}" --recursive
```

## Step 2 — Delete the SAM Stack
```bash
sam delete --stack-name waitless-prod --region ap-south-1
```
*(Or replace `waitless-prod` with `waitless-dev` if tearing down a dev stack.)*

## Step 3 — Clean Up Retained Resources (If Desired)
In `infra/template.yaml`, `QueuesTable`, `TokensTable`, and `CountersTable` specify `DeletionPolicy: Retain` so accidental stack updates never wipe queue data. To permanently remove them after teardown:
1. Open **DynamoDB -> Tables** in AWS Console (`ap-south-1`).
2. Delete `waitless-queues-<stage>`, `waitless-tokens-<stage>`, and `waitless-counters-<stage>`.
3. Open **CloudWatch -> Log groups** and confirm `/aws/lambda/waitless-*` groups are removed (or expire cleanly after 14 days).
4. Optional: delete `aws-sam-cli-managed-*` S3 bucket in CloudFormation (`aws-sam-cli-managed-default`), your GitHub OIDC IAM Role (`WaitLessGitHubDeployRole`), and unconfirm/delete SNS alert subscriptions.

## Step 4 — Verify Zero Spend
1. Open **AWS Billing and Cost Management -> Bills** cleanly 24 hours after teardown.
2. Confirm no active CloudFront distributions, DynamoDB tables, or EC2/NAT/RDS charges remain.

---

## Redeploying Later in ~10 Minutes
All infrastructure and app code live in GitHub (`infra/template.yaml`):
```bash
sam build --template-file infra/template.yaml
sam deploy --guided --region ap-south-1
# Build frontend with stack outputs & sync via scripts/deploy-frontend.mjs
```
Or follow `docs/deploy-oidc.md` and trigger `.github/workflows/deploy.yml` from `main`.
