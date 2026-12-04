# Phase 5 — Cloud Deployment (Explained Simply)

> **Option A Status (ADR 004):** Because we are currently building without an active AWS account, all AWS infrastructure code (`infra/template.yaml`), least-privilege IAM policies, Cognito JWT configuration, S3/CloudFront OAC hosting setup, deploy scripts, and smoke tests have been written and validated locally (`test_sam_template.py` and `test_smoke_test.py`). Live `sam deploy` to `ap-south-1` is ready to run whenever an AWS account is connected.

## The one-line summary
Instead of clicking buttons in the AWS Console, we wrote a single blueprint (`infra/template.yaml`) that creates WaitLess's DynamoDB tables, Lambdas, API Gateway, Cognito staff login, and private S3 + CloudFront hosting automatically.

## What we built (in simple words)
Imagine moving a food stall from your home kitchen into a shopping mall without manually rebuilding every table and counter by hand. AWS SAM reads `infra/template.yaml` and builds the exact database, API reception desk, security guard (Cognito), and global website delivery (S3 + CloudFront) from one version-controlled file.

### How it works, step by step
1. **Cost safety first (`docs/aws-setup.md`):** Before touching AWS, the checklist enforces root MFA, a `$2` billing alarm, and a scoped deploy identity—and stays inside Free Tier services (no EC2/RDS/NAT Gateways).
2. **Database & API (`infra/template.yaml`):** Defines `QueuesTable`, `TokensTable` (with 30-day TTL), and `CountersTable` (with 24h TTL) using `PAY_PER_REQUEST`, plus `PublicApiFunction` and `StaffApiFunction` behind `WaitLessHttpApi` with rate throttling.
3. **Least-privilege IAM:** `PublicApiFunction` only gets `DynamoDBReadPolicy` on `QueuesTable` (so public visitor code can never edit or delete queues), while `StaffApiFunction` gets CRUD access.
4. **Cognito JWT auth (`StaffUserPool`):** Disables public self sign-up (`AllowAdminCreateUserOnly: true`) and attaches a `CognitoJwt` authorizer to all 10 staff routes.
5. **Private S3 + CloudFront (`FrontendBucket` + `FrontendDistribution`):** Blocks all public S3 access, lets CloudFront read via Origin Access Control (OAC), and maps `403`/`404` back to `/index.html` (`200`) so React Router links like `/q/demo-clinic` work on page refresh.
6. **Smoke test & runbooks (`scripts/smoke_test.py`, `docs/runbook.md`):** Tests public queue lookup, `401` staff guard, idempotent join, token status, and cancel against any URL (`http://127.0.0.1:8000` locally or a deployed API URL).

### Words you should know
- **Infrastructure as Code (IaC)** — describing cloud servers, databases, and permissions in a text file (`template.yaml`) instead of clicking in a web console.
- **AWS SAM** — a shorter, developer-friendly wrapper around CloudFormation built for serverless apps (Lambda, API Gateway, DynamoDB).
- **Origin Access Control (OAC)** — a lock that keeps an S3 bucket completely private while letting CloudFront fetch files from it safely.

### Where to find it in the code
- `infra/template.yaml` & `infra/samconfig.toml` — full AWS SAM stack definition.
- `backend/tests/test_sam_template.py` — automated checks for billing modes, GSIs, TTLs, auth routes, and private S3.
- `scripts/smoke_test.py` & `backend/tests/test_smoke_test.py` — automated API smoke test.
- `scripts/deploy-frontend.mjs`, `docs/aws-setup.md`, `docs/runbook.md`, `docs/live-checklist.md` — setup, staff creation, and deploy guides.

---

## Interview questions & simple answers

### Q1. What is serverless? Does it mean "no servers"? *(Concept)*
**Answer:** Serverless still runs on real servers inside AWS data centers—it simply means *you* don't rent, patch, or keep those servers running 24/7. You upload code (Lambda) and data schemas (DynamoDB), and AWS automatically runs and scales them only when requests arrive.

### Q2. What is AWS Lambda? What is a cold start and does it matter for us? *(About our project)*
**Answer:** AWS Lambda is like a worker who sleeps until API Gateway rings the bell, runs our Python handler (`public.py` or `staff.py`), and goes back to sleep. A **cold start** is the extra ~200–500 ms when AWS wakes up a fresh Python container after idle time; for WaitLess's small pure-Python handlers (`tzdata` + `boto3`), cold starts are brief and totally acceptable for a clinic queue.

### Q3. What does API Gateway do that Lambda alone doesn't? *(Concept)*
**Answer:** Lambda is just a Python function—it doesn't listen on HTTPS ports, check CORS headers, verify Cognito JWT signatures, or throttle abusive traffic. `WaitLessHttpApi` handles HTTPS routing, rate throttling (`25 req/s`, burst `50`), CORS, and JWT verification before our Lambda even wakes up.

### Q4. What is Infrastructure as Code and why is `template.yaml` better than clicking in the console? *(About our project)*
**Answer:** Infrastructure as Code keeps our entire cloud setup inside `infra/template.yaml` in Git. Clicking in the AWS Console is error-prone and easy to forget; with `template.yaml`, anyone can review permissions in a diff, deploy identically to `dev` or `prod`, and tear everything down cleanly with `sam delete`.

### Q5. What is AWS SAM and how is it related to CloudFormation? *(Concept)*
**Answer:** CloudFormation is AWS's underlying deployment engine, and AWS SAM (`Transform: AWS::Serverless-2016-10-31`) is a shorthand layer on top of it. For example, one `AWS::Serverless::Function` block in SAM automatically expands into a CloudFormation Lambda function, IAM execution role, and API Gateway route.

### Q6. Explain IAM least privilege using one of our Lambda functions. *(About our project)*
**Answer:** Least privilege means giving each function only the minimum permissions it needs. In `infra/template.yaml`, `PublicApiFunction` gets `DynamoDBReadPolicy` (read-only) on `QueuesTable` instead of full write access—so even if a bug existed in public endpoints, it could never modify or delete queues.

### Q7. How does Cognito + a JWT authorizer protect the staff API? What is in a JWT? *(About our project)*
**Answer:** When staff log in via Cognito (`StaffUserPool`), Cognito issues a signed **JWT** (JSON Web Token) containing header, payload claims (like `sub` user ID, email, expiry), and cryptographic signature. `WaitLessHttpApi`'s `CognitoJwt` authorizer verifies that signature on every staff route *before* `StaffApiFunction` executes, and our `get_current_user()` reads `claims.sub`.

### Q8. Why is the S3 bucket private? How does CloudFront still serve it? *(About our project)*
**Answer:** `FrontendBucket` blocks all public access (`BlockPublicAcls`, `BlockPublicPolicy`, etc.) so nobody can bypass CloudFront or hit raw S3 URLs. `FrontendOAC` (Origin Access Control) gives `FrontendDistribution` a signed identity that `FrontendBucketPolicy` explicitly trusts for `s3:GetObject`.

### Q9. Why do single-page apps need the "403/404 → index.html" rule? *(What if / scenario)*
**Answer:** In a React SPA, routes like `/q/demo-clinic` or `/staff` don't exist as real files inside S3—only `index.html` and JS bundles exist. If someone refreshes `/q/demo-clinic`, S3 returns `403`/`404`, so CloudFront's `CustomErrorResponses` rewrites `403` and `404` to `/index.html` with status `200`, letting React Router render the right screen.

### Q10. How do you control costs on AWS? What did you set up first and why? *(About our project)*
**Answer:** `docs/aws-setup.md` requires setting root MFA and a `$2` AWS Billing Budget alert *before* creating any resources, uses serverless/on-demand services inside Free Tier limits, bans hourly-billed services (EC2/RDS/NAT Gateway), and provides `sam delete` teardown instructions.

### Q11. What is a region? Why `ap-south-1`? *(About our project)*
**Answer:** An AWS region is a physical cluster of data centers in one part of the world. `ap-south-1` (Mumbai) is closest to users in India, minimizing network latency for clinics and visitors.

### Q12. How would you roll back a bad deploy? *(What if / scenario)*
**Answer:** Because all infra is defined in CloudFormation via SAM (`infra/template.yaml`), CloudFormation automatically rolls back failed stack updates, and for a bad code release we can re-deploy the previous Git commit/tag (`git checkout phase-X-complete` → `sam build && sam deploy`) and run `scripts/smoke_test.py` + `deploy-frontend.mjs` (which invalidates CloudFront cache).

### Q13. Why are the Cognito pool ID and client ID safe to put in frontend code? *(Concept)*
**Answer:** `VITE_COGNITO_USER_POOL_ID` and `VITE_COGNITO_CLIENT_ID` are public identifiers telling the browser *which* login service to talk to (we set `GenerateSecret: false` on `StaffUserPoolClient`). Real security comes from the user's password and the signed JWT verified on the backend.

---

## 30-second pitch for this phase
> "In Phase 5, I defined WaitLess's entire cloud architecture as Infrastructure as Code in an AWS SAM template (`infra/template.yaml`): three on-demand DynamoDB tables with GSIs and TTLs, least-privilege Lambda functions, an API Gateway HTTP API with rate throttling and a Cognito JWT authorizer (self sign-up disabled), and private S3 + CloudFront OAC hosting with SPA routing fallback. Because we are running locally without an active AWS account right now (ADR 004), I verified the SAM template structure and end-to-end `smoke_test.py` locally against `dev_server.py` while keeping everything ready for one-command deployment."
