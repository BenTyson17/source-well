# AWS demo deployment and production scaling plan

Sourcewell was deployed for a temporary assignment demo to a single Amazon Linux 2023 EC2 instance. The app ran in Docker, with local ChromaDB data stored in a named Docker volume on that instance. The deployment used HTTP on port 8000 and a security-group rule limited to the demo operator’s IP. It was a demonstration, not a production setup. The production architecture below is a proposal; the app does not currently use these managed AWS services.

## Reproduce the temporary EC2 demo

1. Launch an Amazon Linux 2023 EC2 instance and allow SSH (TCP 22) only from your IP in its security group. Connect using the matching key pair.
2. Install Docker and Git, then clone the public repository and build the image:

```bash
sudo dnf update -y
sudo dnf install -y git docker
sudo systemctl enable --now docker
git clone https://github.com/BenTyson17/source-well.git
cd source-well
sudo docker volume create sourcewell-chroma
sudo docker build -t sourcewell .
```

3. Start the container with persistent Chroma storage:

```bash
sudo docker run -d --name sourcewell --restart unless-stopped \\
  -p 8000:8000 \\
  --mount source=sourcewell-chroma,target=/app/data/chroma \\
  sourcewell
sudo docker ps
```

4. In the security group attached to that instance, add inbound **Custom TCP**, port `8000`, source **My IP**. Open `http://<EC2-public-IPv4>:8000` in a browser. The address changes if the instance receives a new public IPv4 address.

This demo command does not pass an OpenAI API key, so it uses the local extractive answer path. To use generated answers, configure `OPENAI_API_KEY` as a secret on the host and pass it to the container securely; never commit a real key. The named volume persists across container replacement on that instance, but it is not a backup and is not shared across instances. This deployment has no HTTPS, custom domain, authentication, automated deployment pipeline, or production monitoring. Restrict inbound access and terminate the temporary instance when finished; review and remove any leftover EBS volumes or other billable resources.

## Proposed production architecture

For a production version, the app would migrate local ChromaDB vectors and document metadata into shared RDS PostgreSQL with pgvector. Service sizes and costs should be selected only after measuring expected traffic, document sizes, retention requirements, and model usage.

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

