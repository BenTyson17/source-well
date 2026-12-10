# AWS production and scaling plan

This is a target architecture for a production version of Sourcewell. The current app uses a local persistent ChromaDB collection for document vectors; it has not been deployed to AWS. The proposed AWS version migrates those vectors and document metadata into shared RDS PostgreSQL with pgvector. Service sizes and costs should be selected only after measuring expected traffic, document sizes, retention requirements, and model usage.

## Proposed architecture

```mermaid
flowchart LR
  U[Users] --> R53[Route 53 DNS]
  R53 --> WAF[AWS WAF]
  WAF --> ALB[HTTPS Application Load Balancer]
  ALB --> API[ECS Fargate API service in private subnets]
  API --> DB[(RDS PostgreSQL with pgvector)]
  API --> S3[(Private S3 document bucket)]
  API --> Q[SQS ingestion queue]
  Q --> Worker[ECS Fargate ingestion workers]
  Worker --> S3
  Worker --> DB
  API --> Secrets[AWS Secrets Manager]
  API --> Logs[CloudWatch Logs and metrics]
  Worker --> Logs
  CI[GitHub Actions with OIDC] --> ECR[Amazon ECR]
  ECR --> API
  ECR --> Worker
```

## Request and ingestion flow

1. Route 53 directs HTTPS traffic to an Application Load Balancer. Attach AWS WAF rules for common web attacks and request-rate controls.
2. Run the FastAPI container as an ECS Fargate service in private subnets; keep only the load balancer public. Add at least two tasks across Availability Zones for a resilient service, then scale task count using measured CPU, memory, and request load. ECS services support load balancers and service auto scaling ([ECS service documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs_services.html)).
3. Store uploaded originals in a private S3 bucket with public access blocked, encryption, lifecycle/retention rules, and per-user authorization. S3 buckets are private by default and AWS documents additional security practices ([S3 security best practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)).
4. Put ingestion jobs on SQS so uploads can be processed outside the request path. Use idempotent workers, retry limits, and a dead-letter queue because standard queues can deliver a message more than once ([SQS documentation](https://docs.aws.amazon.com/sqs/)).
5. Store user, document, chunk, conversation, and access-control metadata in RDS PostgreSQL. For this application's combined metadata and vector retrieval, enable pgvector and keep vectors near the records they describe. AWS documents pgvector support in RDS PostgreSQL and Aurora PostgreSQL ([AWS RAG retriever guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/retrieval-augmented-generation-options/rag-custom-retrievers.html)). Reassess OpenSearch if vector-search throughput, scale, or search features outgrow PostgreSQL.
6. Store session conversations in PostgreSQL or a TTL-backed cache instead of process memory so requests can reach any API task. Add real authentication (for example, an OIDC identity provider) and enforce tenant and document authorization on every request.
7. Put the OpenAI key and database credentials in Secrets Manager; use separate least-privilege ECS task and execution roles. ECS documents task roles and secret access ([ECS IAM roles](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/security-iam-roles.html)).
8. Send container logs to CloudWatch and add structured request, retrieval, model latency, token/cost, error, and abstention metrics with dashboards and alarms ([ECS CloudWatch logging](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_awslogs.html)).

## Changes required in the application

- Replace the process-local document and conversation dictionaries with repositories backed by PostgreSQL and a cache where appropriate.
- Make ingestion asynchronous: store the original in S3, enqueue a job, report processing state, and make retries safe.
- Bake the FastEmbed model into a versioned container image or download it during image build; avoid a model download on a user's first request.
- Add authentication, tenant-aware authorization, document deletion, retention rules, malware/content checks, and audit logs.
- Add request rate limits, stricter upload/page/token budgets, timeouts, retry/backoff policy, and provider usage limits.
- Validate that each generated citation maps to a retrieved passage. Add confidence-based abstention and human-reviewed answer-quality, citation-faithfulness, and unsupported-question metrics.
- Add automated unit/API/UI tests, CI checks, database migrations, infrastructure as code, deployment rollback, backups, and recovery procedures.
- Use HTTPS throughout, private database networking, encryption at rest, least-privilege IAM, secret rotation, and redaction of document content and credentials from logs.

## Deployment sequence

1. Build a production container and publish immutable image tags to Amazon ECR.
2. Provision networking, ALB/TLS, WAF, ECS, S3, SQS, RDS, IAM, Secrets Manager, and CloudWatch using Terraform or AWS CDK.
3. Apply database migrations and deploy a worker service before enabling asynchronous upload processing.
4. Deploy the API behind the ALB; configure health checks, minimum capacity, autoscaling bounds, and alarms.
5. Run migration, security, load, retrieval-quality, citation, and recovery checks with non-sensitive sample data.
6. Roll out gradually, watch latency/errors/costs and answer-quality metrics, and keep a rollback path.

RDS automated backups and Multi-AZ options are available for recovery and availability planning ([RDS backup documentation](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html), [RDS Multi-AZ documentation](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html)).

This architecture introduces managed services and operating costs. It is a scale-up plan, not a claim that this small assignment needs them.

