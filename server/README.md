# GearPC Backend

The services behind GearPC, a PC hardware shop: accounts, catalog, PC builder, cart, orders, discounts, payments, search and media. Java 25, Spring Boot 4 and Spring Cloud, built as one Maven reactor. On a development machine the services run on the host and their infrastructure runs in Docker Compose.

## Architecture

```mermaid
flowchart TB
    client[Web] --> gw["API Gateway :8080"]
    gw --> identity["identity :8081"]
    gw --> catalog["catalog :8082"]
    gw --> order["order :8083"]
    gw --> payment["payment :8084"]
    gw --> search["search :8086"]
    gw --> media["media :8087"]
    gw --> sync["sync :8088"]
    gw -- "/ai-service/**" --> agent["AI agent :8000"]

    catalog <--> kafka[[Kafka]]
    order <--> kafka
    payment <--> kafka
    catalog -. "Debezium CDC" .-> kafka
    kafka --> sync
    sync --> meili[(Meilisearch)]
    search --> meili
```

Services find each other through Eureka (`:8761`). Each one that stores data owns its own PostgreSQL database.

| Module | Port | Database | Responsibility |
|---|---:|---|---|
| `api-gateway` | 8080 | none | Single entry point, routing, token checks |
| `discovery-server` | 8761 | none | Eureka service discovery |
| `identity-service` | 8081 | `identity_db` | Accounts, JWT, email OTP, Google sign-in |
| `catalog-service` | 8082 | `catalog_db` | Products, stock, PC builder, compatibility rules |
| `order-service` | 8083 | `order_db` | Cart, orders, discounts |
| `payment-service` | 8084 | `payment_db` | Payments (VNPAY), refunds |
| `search-service` | 8086 | `search_db` | Product search |
| `media-service` | 8087 | `media_db` | Images in S3 storage |
| `sync-service` | 8088 | none | Keeps the search index in step with the catalog |
| `common-lib` | | | Shared responses, errors, security and tracing |

### Events

Services publish through an outbox table and consumers record what they have handled, so a message is neither lost nor applied twice.

| Topic | From | To |
|---|---|---|
| `stock.commands` | order | catalog |
| `stock.reserved`, `stock.reserve-failed` | catalog | order |
| `payment.completed`, `payment.failed` | payment | order |
| `order.cancelled` | order | payment |
| `catalog.changed` | Debezium (`catalog_db`) | sync |

A stock command that fails three retries is parked on `stock.commands.DLT`.

## Getting started

### Requirements

- JDK 25, with `JAVA_HOME` set
- Maven 3.9+
- Docker Desktop with Docker Compose

### Run everything

From this folder:

```powershell
./run-all.ps1
```

The script starts the containers, creates `.env` from `.env.example` if it is missing, builds the project, opens each service in its own window and starts the web app. It runs the jars with JVM options that keep memory low. It does not start the AI; see the [AI README](../ai/README.md).

### Run by hand

Start the infrastructure and build:

```powershell
docker compose up -d
```

```powershell
mvn clean install -DskipTests
```

Spring Boot does not read `.env` by itself. Load it in each terminal that starts a service:

```powershell
Get-Content .env | Where-Object { $_ -match '^\s*([^#][^=]*)=(.*)$' } | ForEach-Object { Set-Item -Path "Env:$($Matches[1].Trim())" -Value $Matches[2].Trim() }
```

Then start `discovery-server`, the business services and finally `api-gateway`, each in its own terminal:

```powershell
mvn -pl discovery-server spring-boot:run
```

```powershell
mvn -pl <service> spring-boot:run
```

Services started this way use noticeably more memory than with `run-all.ps1`.

### Infrastructure

| Container | Address | Purpose |
|---|---|---|
| PostgreSQL | `localhost:5433` (`postgres` / `postgres`) | Databases; change the host port with `POSTGRES_PORT` |
| Redis | `localhost:6379` | Cache, revoked tokens |
| Kafka | `localhost:29092` | Events |
| Meilisearch | http://localhost:7700 | Search index |
| Kafka Connect | `localhost:18083` | Debezium change feed |
| Grafana LGTM | http://localhost:3300 | Traces, metrics, logs |

These credentials and the unprotected Meilisearch are for local development only.

Two things are outside `docker-compose.yml`:

- **Image store.** `media-service` needs S3 storage on port 8333. The [root README](../README.md#2-create-the-image-store-once) shows how to create it with SeaweedFS.
- **Change feed.** Register the Debezium connector once with `docker/debezium/register-catalog-connector.sh` (needs `bash`, `curl` and `python3`), or with the PowerShell command in the [root README](../README.md#4-load-the-sample-data-once).

## Configuration

Copy `.env.example` to `.env`. Never commit real credentials.

| Variable | Used by | Purpose |
|---|---|---|
| `MAIL_USERNAME`, `MAIL_PASSWORD` | identity | OTP emails; Gmail needs an app password |
| `JWT_PRIVATE_KEY`, `JWT_PUBLIC_KEY` | identity | Base64 PKCS#8 and X.509 keys for RS256 |
| `JWT_ALLOW_DEV_KEY_GENERATION` | identity | Generates a local key pair under `identity-service/.local`; set `false` elsewhere |
| `JWT_JWKS_URI`, `JWT_SECURITY_ISSUER` | gateway and services | Where and how tokens are verified |
| `VNPAY_TMN_CODE`, `VNPAY_HASH_SECRET` | payment | VNPAY sandbox |
| `AI_AGENT_URL` | gateway | Address of the chat agent |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | all | Telemetry endpoint, default `http://localhost:4318` |

## Calling the API

Call services through the gateway on `http://localhost:8080`.

| Path | Goes to |
|---|---|
| `/auth/**`, `/.well-known/jwks.json` | identity |
| `/product-variants/**` | catalog |
| `/cart/**`, `/orders/**` | order |
| `/payments/**` | payment |
| `/<service-name>/**` | that service, with the prefix removed |
| `/promotion-service/**` | order, which now owns the discounts |
| `/ai-service/**` | the chat agent, a Python service outside Eureka |

Sign-in routes, catalog reads, product search, compatibility checks, build suggestions, VNPAY callbacks and available discount codes are public. Everything else needs a bearer token. The exact list is in the gateway's `SecurityConfig`.

Each service reports its health on `/actuator/health`.

## Data

### Sample catalog

The seed runs from the catalog jar. It migrates the databases, inserts missing records from `scripts/seed/` and uploads missing images; existing rows are left as they are.

```powershell
java -jar catalog-service/target/catalog-service-0.0.1-SNAPSHOT.jar --seed-prod
```

New variants have no stock. For demo data only, this sets eligible stock to 10:

```powershell
java -jar catalog-service/target/catalog-service-0.0.1-SNAPSHOT.jar --seed-demo-stock
```

Both need database and S3 settings in the environment. [`scripts/README.md`](scripts/README.md) (in Vietnamese) lists them, together with the data correction scripts and the licence of the source data.

### Older volumes

- Discounts from before they moved into `order-service` are still in `promotion_db`: start `order-service` once, then run `scripts/copy-discounts-to-order-db.sh`.
- The AI needs `assistant_db`; see the [AI README](../ai/README.md#getting-started).

## Observability

Every service sends traces, metrics and logs over OTLP to the `lgtm` container. Open Grafana at http://localhost:3300 (`admin` / `admin123`; set `GRAFANA_ADMIN_PASSWORD` before the volume is first created).

- **Dashboards, PC Shopping - Services Overview:** request rate, errors, latency, JVM memory and recent error traces.
- **Explore, Tempo:** `{ resource.service.name = "catalog-service" }` or `{ status = error }`.
- **Explore, Loki:** `{service_name="order-service"}`, plus `| trace_id="<id>"` to follow one request.

Error responses carry a `traceId`. Traces continue through Kafka, so one order can be followed from the gateway to every consumer. A new outbox publisher should keep this with `TraceSupport.currentTraceparent()` and `TraceSupport.restore(...)`. Dashboards are in `docker/grafana/dashboards/`.

## Testing and delivery

```powershell
mvn verify
```

Some tests need the PostgreSQL, Redis, Kafka and Meilisearch containers. Do not point them at a database whose data you care about: tests apply migrations.

The workflow `.github/workflows/server.yml` runs `mvn verify`, then builds one image per service (`ghcr.io/<owner>/backend-<service>`) from `main` and `release/vX.Y.Z` branches, using `docker/Dockerfile.service`. It is currently disabled on GitHub. This repository does not deploy: deployment belongs to a separate infrastructure repository. The image sets no JVM memory limit, so set one (for example with `JAVA_TOOL_OPTIONS`) where it runs.

## Troubleshooting

| Symptom | Fix |
|---|---|
| A service cannot reach PostgreSQL, Redis or Kafka | `docker compose ps`; only one PostgreSQL may use port 5433 |
| A service does not register | Start `discovery-server` first and check http://localhost:8761 |
| The build cannot delete a jar | Close the running service windows |
| `NoClassDefFoundError` after changing `common-lib` | Rebuild and restart every service |
| Product lists answer 503 just after start | Wait about a minute for `media-service` to register |
| No data in Grafana | Check the `lgtm` container and wait about 30 seconds |

`docker compose down` stops the containers and keeps the data. `docker compose down -v` **deletes all local data**.
