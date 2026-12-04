# WaitLess Security Review Checklist & Threat Model

> **Honest Option A Status (`ADR 004`):** Infrastructure policies (throttling, CloudFront security headers, least-privilege IAM, PITR) are defined in `infra/template.yaml` and verified by `tests/test_sam_template.py`. Live AWS CloudFront header inspection and runtime WAF/pen-testing await deployment.

## 1. Security Hardening Checklist
| Item | Status | Notes / Evidence |
| --- | --- | --- |
| API Gateway stage throttling | Done | `DefaultRouteSettings`: 25 req/s rate, 50 burst (`infra/template.yaml`) |
| Stricter throttling on visitor Join endpoint | Done | `POST /queues/{queueId}/tokens`: 5 req/s rate, 10 burst (`RouteSettings`) |
| Per-queue waiting cap | Done | `max_waiting` (default 100, bounded 1..500) checked in `QueueService.join_queue` |
| Input type, length & body-size validation | Done | 32 KB limit on HTTP (`common/http.py`), 4 KB on WebSocket (`handlers/realtime.py`), string/range checks in `domain/service.py` |
| Strict CORS allowlist | Done | Production CORS uses `!Ref CorsAllowOrigin` (`http://localhost:5173` included only alongside configurable origin in SAM) |
| CloudFront security response headers | Done (IaC) | `FrontendSecurityHeadersPolicy`: `HSTS` (1yr + subdomains), `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `CSP` |
| Least-privilege IAM per Lambda | Done | Scoped table CRUD/Read policies, strict `@connections/*` ManageConnections ARN, single verified identity `ses:SendEmail` |
| Secrets & PII exclusion from logs & public APIs | Done | `common/logging.py` strips PII keys; `Board` / `WS` / `CSV` omit `visitorName` & `visitorEmail`; zero AWS keys in repo (OIDC used) |
| Cross-tenant staff authorization | Done | Verified in `test_staff_handlers.py`, `test_analytics_api.py`, and `test_security_authz_validation.py` |
| Dependency audit (`pip-audit` & `npm audit`) | Done | `pip-audit`: 0 known CVEs; `npm audit`: `react-router` advisory evaluated (`ADR` / `phase-09` notes) |
| Live deployed CSP & Cognito end-to-end check | Not yet (Option A) | Awaits live `sam deploy` + CloudFront URL verification |

## 2. IAM Least-Privilege Inventory
- **`PublicApiFunction`:** DynamoDB Read (`QueuesTable`), DynamoDB CRUD (`TokensTable`, `CountersTable`, `ConnectionsTable`), `execute-api:ManageConnections` (`POST/@connections/*` only). *No access to `QueuesTable` writes or SES.*
- **`StaffApiFunction`:** DynamoDB CRUD (`QueuesTable`, `TokensTable`, `CountersTable`, `ConnectionsTable`), `execute-api:ManageConnections`. *No SES access.*
- **`RealtimeFunction`:** DynamoDB Read (`QueuesTable`), DynamoDB CRUD (`ConnectionsTable`). *No access to `TokensTable`, counters, or SES.*
- **`NotifierFunction`:** DynamoDB Read (`QueuesTable`), DynamoDB CRUD (`TokensTable`), SQS Send (`NotifierDeadLetterQueue`), `ses:SendEmail` scoped strictly to `SenderEmail` identity ARN.
- **`SweeperFunction`:** DynamoDB Read (`QueuesTable`), DynamoDB CRUD (`TokensTable`, `ConnectionsTable`), `execute-api:ManageConnections`.

## 3. Threat Model
| Threat | Risk | Mitigation in WaitLess | Remaining Gap |
| --- | --- | --- | --- |
| **Spam joins / fake visitors filling queue** | High | Stricter route throttle (`5 req/s`) on `POST /queues/{queueId}/tokens`, `Idempotency-Key` dedup, per-queue `max_waiting` cap, staff skip/cancel controls | No CAPTCHA/bot challenge yet; distributed botnet across many IPs could fill `max_waiting` until tightened or CAPTCHA added |
| **Token link guessing** | High | Tokens use `tok_` + `secrets.token_urlsafe(12)` (~96 bits entropy) — brute force is infeasible | Shared public devices still remember active token in `localStorage` until completed/cancelled |
| **Priority flag abuse** | Medium | Public join accepts visitor request only where enabled cleanly; queue staff see `Priority` badge clearly on staff console | Public callers aren't identity-verified for eligibility; reception verifies ID when called |
| **Staff account takeover** | High | `StaffUserPool` sets `AllowAdminCreateUserOnly: true` (no public signup), Cognito SRP auth, HTTPS-only endpoints | MFA is not yet enforced in Cognito UserPool for zero-cost student setup (should be `OPTIONAL`/`ON` in clinical prod) |
| **API / WebSocket DoS flood** | Medium | Stage throttling, 32 KB / 4 KB body caps, 2-hour WS TTL, `PAY_PER_REQUEST` DynamoDB isolation | No AWS WAF WebACL attached yet ($5/mo+ WAF cost kept off per zero-spend budget) |
