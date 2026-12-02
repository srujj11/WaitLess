# WaitLess — AWS Account Setup & Cost Safety Checklist (Phase 5.0)

Target Region: **`ap-south-1` (Mumbai)**

## 1. Current AWS Free Tier Overview (Plain Words)
- **Always Free (stays free every month within limits):**
  - **AWS Lambda:** 1 million requests + 400,000 GB-seconds/month.
  - **Amazon DynamoDB:** 25 GB storage + up to 25 WCU/25 RCU provisioned (or equivalent low-traffic on-demand requests; note: on-demand pays tiny per-million-request fees if outside promotional credits, well under pennies for a demo app).
  - **Amazon CloudFront:** 1 TB data transfer out + 10,000,000 HTTP/HTTPS requests/month.
  - **Amazon Cognito:** Up to 50,000 Monthly Active Users (MAUs) on standard user pool tiers.
- **New-Account Credits / 12-Month Limits:**
  - **New AWS accounts** receive promotional Free Tier credits (up to $200 over 6 months under the updated AWS Free Tier framework) and/or 12-month allowances (e.g. **S3:** 5 GB storage, 20,000 GET, 2,000 PUT/month).
  - **API Gateway HTTP APIs** (~$1.00/million requests) and **Amazon SES** (~$0.10/1,000 emails) are tiny pay-per-use costs offset by new-account credits or costing pennies for student demos.
- **What could cost real money (avoided by our rules):**
  - NAT Gateways, EC2 instances, RDS databases, ElastiCache, Load Balancers, Elastic IPs, Route 53 hosted zones — **all forbidden** unless explicitly approved.
  - Leaving CloudWatch log retention at "Never expire" (we cap retention to 14 days in Phase 9).

## 2. Least Privilege (In Simple Words)
Instead of giving your deploy user full `AdministratorAccess` (which lets a leaked key delete your whole AWS account or spin up expensive servers), **least privilege** means creating an IAM deploy user/role that is only allowed to manage the exact WaitLess services (`CloudFormation`, `Lambda`, `API Gateway`, `DynamoDB`, `Cognito`, `S3`, `CloudFront`, `SES`, `EventBridge`, `CloudWatch`, `SNS`, `IAM` for SAM roles) in `ap-south-1`.

## 3. Mandatory Pre-Deploy Checklist
- [ ] **Root MFA:** Enable MFA on the AWS root user and stop using root for daily work.
- [ ] **Billing Budget / Alarm (REQUIRED FIRST):** Create a Zero-Spend / Monthly Cost Budget in AWS Billing (e.g. alert at **$2 / ₹200**) with your email confirmed.
- [ ] **Deploy Identity:** Create an IAM Identity Center user or IAM deploy user with MFA and scoped permissions (never paste keys in chat).
- [ ] **Install Tools Locally:** Install **AWS CLI v2** and **AWS SAM CLI**.
- [ ] **Configure CLI:** Run `aws configure` locally with region `ap-south-1` and `json` output.
- [ ] **Verify:** `aws sts get-caller-identity` returns your Account ID and deploy user ARN, and `sam --version` prints cleanly.
