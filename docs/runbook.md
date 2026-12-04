# WaitLess — Operations Runbook

## 1. Deploy Backend & Cloud Infrastructure (when AWS CLI + SAM CLI are configured)
```powershell
cd f:\projectsu\infra
sam validate --lint
sam build
sam deploy --guided
```
Record the stack outputs (`ApiUrl`, `CloudFrontUrl`, `FrontendBucketName`, `UserPoolId`, `UserPoolClientId`).

## 2. How to Add a New Staff Member (Amazon Cognito)
Self sign-up is intentionally disabled in `infra/template.yaml` (`AllowAdminCreateUserOnly: true`). Only an admin creates staff accounts:

```powershell
aws cognito-idp admin-create-user `
  --region ap-south-1 `
  --user-pool-id <UserPoolId> `
  --username staff@example.com `
  --user-attributes Name=email,Value=staff@example.com Name=email_verified,Value=true
```
Cognito emails a temporary password to the staff member, who sets their own password on first sign-in.

## 3. Build & Sync Frontend to S3 + CloudFront
Set `VITE_API_URL`, `VITE_AUTH_MODE=cognito`, `VITE_COGNITO_USER_POOL_ID`, and `VITE_COGNITO_CLIENT_ID` in `frontend/.env.production.local`, then run:
```powershell
node scripts/deploy-frontend.mjs <FrontendBucketName> <CloudFrontDistributionId>
```
