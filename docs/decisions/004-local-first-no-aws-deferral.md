# ADR 004: Local-First Completion Without an Active AWS Account (Option A)

## Context
Phase 5 originally assumes the Owner creates and signs into an AWS Free Tier account (`ap-south-1`). Currently the Owner is unable to sign into an AWS account and wants zero risk of charges.

## Options considered
1. **Block the entire project on AWS account sign-in**
   - Leaves Phases 5–10 unbuilt indefinitely.
2. **Switch stack away from AWS (e.g. Render / SQLite / Vercel)**
   - Loses the serverless AWS + DynamoDB + SAM architecture already designed and tested in Phases 1–4.
3. **Option A — Build deploy-ready AWS IaC + complete all runnable features locally**
   - Write and validate the full AWS SAM infrastructure (`infra/template.yaml`) and runbook/checklists so the project can be deployed in minutes once an AWS account is available.
   - Run all automated tests against `moto` (simulated AWS) and `InMemoryRepository` / `dev_server.py`.
   - Build and run browser notifications, QR poster, local no-show sweeper, analytics dashboard (Phase 8), CI/security hardening (Phase 9), and portfolio/interview docs (Phase 10) locally.
   - Maintain strict honesty: never claim live AWS deployment or cloud-only metrics as observed until actually deployed.

## Decision
Adopt **Option A**: keep the AWS serverless architecture intact and deploy-ready while completing and verifying all runnable features locally.

## Trade-offs
- **Gained:** Zero cloud cost or card requirement, uninterrupted progress through Analytics, CI, security hardening, and interview readiness, plus production-ready SAM infrastructure.
- **Given up:** Live `cloudfront.net` / `execute-api` URLs, real SES email delivery, and live AWS CloudWatch/WebSocket latency benchmarks remain deferred until AWS deployment.
