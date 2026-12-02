# ADR 003: DynamoDB Table Design and Separate Counters Table

## Context
WaitLess needs to store queues, daily tokens (with fast lookup both by queue-day and by `tokenId`), atomic sequential token numbers per day, and idempotency keys on join—all within AWS Free Tier limits and simple enough for a student project to explain.

## Options considered
1. **Single-table design (`PK`/`SK` overloaded for everything)**
   - Minimizes table count, but mixes queues, tokens, counters, and idempotency records behind generic `PK`/`SK` keys that are harder to read in the AWS Console and explain in an interview.
2. **Three purpose-named tables (`waitless-queues`, `waitless-tokens`, `waitless-counters`)**
   - Each table has clear key names (`queueId`, `queueDay` + `number`, `counterKey`) and mirrors our `QueueRepository` methods directly.
   - Keeping atomic daily counters in `waitless-counters` avoids mixing counter items into the `waitless-tokens` partition (where `number` is a Number sort key).

## Decision
Use three on-demand DynamoDB tables (`waitless-queues`, `waitless-tokens`, `waitless-counters`) with two GSIs (`owner-index` and `tokenId-index`), conditional writes for token transitions, and TTL on tokens (30 days) and idempotency records (24 hours).

## Trade-offs
- **Gained:** Crystal-clear schema in the AWS Console, zero `Scan` queries on hot paths, atomic daily numbering, and easy explanation.
- **Given up:** Slightly more CloudFormation/SAM table definitions (3 tables instead of 1), and reading a queue + today's tokens takes two fast calls (`GetItem` + `Query`) instead of one combined query.
