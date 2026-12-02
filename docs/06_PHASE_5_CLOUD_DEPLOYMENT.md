# Phase 5 â€” Cloud Deployment (AWS)

**Goal:** Put the whole app on the internet: DynamoDB + Lambda + API Gateway + Cognito login + S3/CloudFront hosting, all defined as code with AWS SAM.
**You (the Owner) will learn:** serverless, Infrastructure as Code, IAM least privilege, JWT auth, static hosting with a CDN, cost control.
**Needs AWS?** **Yes.** This is the first phase that does. Region: `ap-south-1` (Mumbai).
**Explanation file to maintain:** `docs/learn/phase-05-cloud-deployment.md`

> Several steps here need the Owner by hand. Use the **USER ACTION** format from the Master file and wait for "done".
> Before starting, check the **current** AWS Free Tier rules (they change) and explain in plain words what is free, for how long, and what could cost money.

---

## Part 5.0 â€” AWS account, safety and tools (USER ACTION heavy)

**Do:**
- ðŸ‘¤ USER ACTION: create/open an AWS account, enable **MFA on the root user**, and stop using root for daily work.
- ðŸ‘¤ USER ACTION: create a **billing budget/alarm** (e.g. alert at â‚¹200 / $3) with email notifications. **Nothing else is created until this is confirmed.**
- ðŸ‘¤ USER ACTION: create a deploy identity (IAM Identity Center user or an IAM user with MFA) with permissions limited to the services in the Master file. Explain "least privilege" in plain words. Configure the CLI locally with `aws configure` (never paste keys in chat). Region `ap-south-1`.
- Install/check: AWS CLI v2, AWS SAM CLI (and Docker only if the Owner wants `sam local`).
- Verify: `aws sts get-caller-identity` shows the right account and region.

**Commit (docs only):** `docs(infra): add aws account setup and cost safety checklist`

## Part 5.1 â€” SAM template: database and API

**Build:** `infra/template.yaml` (SAM) with:
- DynamoDB tables from Phase 2's design: **on-demand billing**, GSIs, TTL attribute, `DeletionPolicy`/`UpdateReplacePolicy: Retain` decision documented in an ADR (explain: safer vs. harder teardown).
- Lambda functions (Python 3.12) for each handler group (public, staff), small memory (256 MB), short timeout (10s), environment variables for table names, `AUTH_MODE=cognito`.
- **Least-privilege IAM per function** using SAM policy templates (e.g. `DynamoDBCrudPolicy` limited to the needed table only).
- **HTTP API** with all routes from `docs/api.md`, CORS settings, default throttling limits (burst/rate) set low for a demo app.
- Stack outputs: API URL, table names.
- `infra/samconfig.toml` with sensible defaults (stack name `WaitLess-dev`, region) â€” no secrets.
- `sam validate --lint` passes.

**Done when:** `sam build` succeeds locally.
**Commits:** `feat(infra): add sam template for dynamodb tables` â†’ `feat(infra): add lambda functions and http api routes`

## Part 5.2 â€” First deploy and smoke test (backend only)

**Do:**
- `sam build && sam deploy` (guided the first time, then saved config). Staff routes will still be protected only by dev header at this point â€” **so for this Part only**, deploy with `AUTH_MODE=dev` **restricted** (staff routes disabled or protected) OR deploy only public routes and enable staff routes after 5.3. Pick the safer option and explain it in the notes. **Never leave an unauthenticated staff API on the internet.**
- `scripts/smoke_test.py` (or `.mjs`): hits the live API (get queue, join, get token) and prints PASS/FAIL. Accept the API URL as an argument.
- Check CloudWatch logs of one Lambda together with the Owner and explain what they see.

**Done when:** smoke test passes against the real URL.
**Commits:** `chore(infra): deploy backend stack to aws` â†’ `test: add live api smoke test script`

## Part 5.3 â€” Cognito login for staff

**Build (in the SAM template):**
- Cognito **User Pool** (email sign-in, strong password policy, self sign-up **disabled** â€” admin creates staff users), **User Pool Client** (no client secret, SRP auth), and a **JWT authorizer** on the HTTP API for every staff route.
- Backend reads `sub` from the JWT claims (already done in Phase 2). Remove any dev-mode shortcut from the deployed stack.
- ðŸ‘¤ USER ACTION: create the first staff user with `aws cognito-idp admin-create-user` (the Owner chooses the email; the temporary password is typed locally, never pasted in chat or committed).
- Document the process in `docs/runbook.md` ("How to add a new staff member").
- Test with a real token: staff call without a token â†’ 401; with token â†’ 200.

**Done when:** `curl` with a real JWT works; without it fails.
**Commits:** `feat(infra): add cognito user pool and jwt authorizer for staff routes` â†’ `docs: add runbook for adding staff users`

## Part 5.4 â€” Real login in the frontend

**Build:**
- Implement `cognito` mode in `AuthProvider` using `amazon-cognito-identity-js` (or the Amplify auth package â€” choose the lighter one and note why): sign-in, handle the "new password required" challenge, sign-out, token refresh, attach `Authorization: Bearer <idToken>`.
- `.env.example` gets `VITE_AUTH_MODE`, `VITE_COGNITO_USER_POOL_ID`, `VITE_COGNITO_CLIENT_ID`, `VITE_API_URL` (these IDs are public identifiers, not secrets â€” explain why).
- Local frontend + **live** backend: staff can log in and manage queues.

**Done when:** the Owner logs in from `localhost:5173` against the cloud API and runs a queue.
**Commit:** `feat(frontend): implement cognito sign-in with token refresh`

## Part 5.5 â€” Host the frontend (S3 + CloudFront)

**Build (SAM or a second small template â€” document the choice):**
- **Private** S3 bucket (block all public access) + **CloudFront distribution** using Origin Access Control, HTTPS only, default root `index.html`, and SPA fallback (403/404 â†’ `/index.html` with 200).
- Cache policy: long cache for hashed assets, no-cache for `index.html`.
- `scripts/deploy-frontend` (npm script): `vite build` with the live env values â†’ `aws s3 sync` â†’ CloudFront invalidation.
- Update API **CORS** to allow only the CloudFront domain (plus `localhost:5173` for dev).

**Done when:** the app works at `https://xxxx.cloudfront.net` including deep links like `/q/<id>` and `/staff`.
**Commits:** `feat(infra): add s3 bucket and cloudfront distribution for frontend` â†’ `feat: add frontend deploy script with cache invalidation`

## Part 5.6 â€” Live end-to-end test, cost check, explanation

**Do:**
- Seed a demo queue in the cloud (`scripts/seed_cloud.py`), then run the full demo with a real phone (visitor) + laptop (staff).
- Write `docs/live-checklist.md` (what to verify after every deploy).
- Look at the AWS Billing/Cost Explorer page with the Owner and write the real current cost in the notes.
- Complete `docs/learn/phase-05-cloud-deployment.md`.
- Update README with the live URL **only if the Owner approves** making it public.

**Commits:** `test: add cloud seed script and live checklist` â†’ `docs: add phase 5 explained notes`

---

## Phase 5 wrap-up
Tag `phase-5-complete`. Phase Report: live URL, architecture screenshot request, cost so far.

## Seed interview questions
1. What is serverless? Does it mean "no servers"?
2. What is AWS Lambda? What is a cold start and does it matter for us?
3. What does API Gateway do that Lambda alone doesn't?
4. What is Infrastructure as Code and why is `template.yaml` better than clicking in the console?
5. What is AWS SAM and how is it related to CloudFormation?
6. Explain IAM least privilege using one of our Lambda functions.
7. How does Cognito + a JWT authorizer protect the staff API? What is in a JWT?
8. Why is the S3 bucket private? How does CloudFront still serve it?
9. Why do single-page apps need the "403/404 â†’ index.html" rule?
10. How do you control costs on AWS? What did you set up first and why?
11. What is a region? Why `ap-south-1`?
12. How would you roll back a bad deploy?
13. Why are the Cognito pool ID and client ID safe to put in frontend code?
