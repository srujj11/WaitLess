# ADR 001: Serverless AWS, Python, React, and DynamoDB Tech Stack

## Context
WaitLess needs a backend API, a database for queues and daily tokens, staff authentication, real-time updates, and static web hosting. It is built by a final-year BCA student, must stay inside the AWS Free Tier, and needs to be easy to explain in technical interviews.

## Options considered
1. **Traditional always-on server (PHP + MySQL on shared hosting or an EC2 VM)**
   - Familiar relational model and SQL joins.
   - Requires managing a server, OS patches, always-on hosting costs, and manual scaling during busy clinic mornings.
2. **Serverless AWS (Python 3.12 on AWS Lambda, API Gateway, DynamoDB on-demand, Cognito, S3 + CloudFront, AWS SAM) + React 18 (Vite, JavaScript)**
   - Pay-per-request pricing fits a student project with bursty morning traffic and zero idle usage overnight.
   - Pure Python domain logic stays decoupled from AWS SDK calls (`boto3`), making local testing fast and free.
   - Plain JavaScript (instead of TypeScript) keeps the learning curve focused on React, state, and system design.

## Decision
Use **React 18 + Vite (JavaScript)** for the frontend and **Python 3.12 on AWS Lambda + API Gateway + DynamoDB + Cognito + S3/CloudFront**, defined via **AWS SAM** in `ap-south-1` (Mumbai). Keep Phases 0–4 100% local and free using an in-memory repository and `moto` for tests.

## Trade-offs
- **Gained:** Zero idle server cost, automatic scaling, Infrastructure as Code in one SAM template, and hands-on cloud/event-driven experience (WebSockets, Streams, EventBridge).
- **Given up:** Ad-hoc SQL joins and complex relational reporting (unlike MySQL), plus occasional Lambda cold starts and DynamoDB data-modeling constraints (access patterns must be designed upfront).
