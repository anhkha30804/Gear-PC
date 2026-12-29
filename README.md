<div align="center">

# GearPC

**An online PC hardware store with a PC builder that checks compatibility, and an AI assistant that answers from the store's real data.**

![Java](https://img.shields.io/badge/Java-25-ED8B00?logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-4.1-6DB33F?logo=springboot&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-1C3C3C?logo=langchain&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)
![Kafka](https://img.shields.io/badge/Kafka-4.3-231F20?logo=apachekafka&logoColor=white)

[Features](#features) · [Architecture](#architecture) · [Getting started](#getting-started) · [Configuration](#configuration) · [Testing](#testing)

<img src="assets/screenshots/home.png" alt="GearPC home page" width="900">

</div>

## Features

| Area | What you get |
|---|---|
| **Storefront** | Browsing, filtering, typo-tolerant search (with or without Vietnamese diacritics), product pages, reviews, cart |
| **PC builder** | Pick parts one by one, check compatibility, save and share builds |
| **AI assistant** | Ask in Vietnamese for builds that fit a need and a budget, compare and evaluate products |
| **Orders** | Discount codes, VNPAY payment (sandbox), tracking, cancellation and refunds |
| **Accounts** | Sign-up with email OTP, Google sign-in, password recovery, address book |
| **Employee** | Orders, invoices, products, categories, brands, discounts, suppliers, payments, customers, reviews |
| **Admin** | Revenue overview, sales reports, employee accounts, search index |

The interface is available in two languages: `/vi` and `/en`.

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="assets/screenshots/assistant.png" alt="AI assistant proposing PC builds"><br><p align="center"><b>AI assistant</b>: three builds for a budget</p></td>
    <td width="50%"><img src="assets/screenshots/build-pc.png" alt="PC builder page"><br><p align="center"><b>PC builder</b>: pick parts, see the price at once</p></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/screenshots/products.png" alt="Product list"><br><p align="center"><b>Products</b>: filter by category and brand</p></td>
    <td width="50%"><img src="assets/screenshots/product-detail.png" alt="Product page"><br><p align="center"><b>Product page</b></p></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/screenshots/admin-dashboard.png" alt="Admin dashboard"><br><p align="center"><b>Admin</b>: operations overview</p></td>
    <td width="50%"><img src="assets/screenshots/employee-dashboard.png" alt="Employee dashboard"><br><p align="center"><b>Employee</b>: everyday tasks</p></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/screenshots/employee-orders.png" alt="Employee order management"><br><p align="center"><b>Employee</b>: order processing</p></td>
    <td width="50%"><img src="assets/screenshots/employee-products.png" alt="Employee product management"><br><p align="center"><b>Employee</b>: product management</p></td>
  </tr>
</table>

## Architecture

```mermaid
flowchart TB
    user([Browser]) --> web["Web · Next.js :3000<br/>BFF, keeps tokens in HttpOnly cookies"]

    web -- "/api/backend" --> gw["API Gateway :8080"]
    web -- "/api/ai (SSE)" --> gw
    gw -- "/ai-service/**" --> agent["AI Agent :8000<br/>FastAPI + LangGraph"]

    agent --> llm{{Gemini}}
    agent -- MCP --> mcp["MCP Server :8100<br/>store tools"]
    mcp --> gw

    subgraph services [Spring Boot microservices]
        identity["identity :8081"]
        catalog["catalog :8082"]
        order["order :8083"]
        payment["payment :8084"]
        search["search :8086"]
        media["media :8087"]
        sync["sync :8088"]
    end

    gw --> services

    subgraph data [Infrastructure]
        pg[("PostgreSQL :5433<br/>one database per service")]
        redis[("Redis :6379")]
        kafka[["Kafka :29092"]]
        meili[("Meilisearch :7700")]
        s3[("S3 image store :8333")]
    end

    services --> pg
    identity --> redis
    agent --> pg
    agent --> redis
    catalog <--> kafka
    order <--> kafka
    payment <--> kafka
    search --> meili
    media --> s3
    pg -. "Debezium CDC" .-> kafka
    kafka -.-> sync --> meili
```

The services register with **Eureka** (`:8761`) and send traces, metrics and logs through OpenTelemetry to **Grafana LGTM** (`:3300`).

### Components

| Directory | Component | Responsibility |
|---|---|---|
| `client/` | Web | Customer and admin UI, BFF in front of the backend and the AI |
| `server/api-gateway` | Gateway | Single entry point for the services and the AI agent, routing, token checks |
| `server/discovery-server` | Eureka | Service discovery |
| `server/identity-service` | Identity | Accounts, RS256 JWT, OTP |
| `server/catalog-service` | Catalog | Products, stock, PC builder, compatibility rules |
| `server/order-service` | Order | Cart, orders, discounts |
| `server/payment-service` | Payment | Payments, refunds |
| `server/search-service` | Search | Product search |
| `server/sync-service` | Sync | Keeps the search index in step with the catalog |
| `server/media-service` | Media | Image storage and management |
| `server/common-lib` | Shared library | Responses, security, telemetry |
| `ai/agent/` | Agent | Conversations, model and tool loop, answer checking |
| `ai/mcp_server/` | MCP server | Exposes store data to the AI as tools |

### Ordering: asynchronous messaging

The order, catalog and payment services coordinate through Kafka with the **outbox / inbox** pattern, so events are neither lost nor processed twice.

```mermaid
sequenceDiagram
    participant O as order-service
    participant K as Kafka
    participant C as catalog-service
    participant P as payment-service

    O->>K: stock.commands (reserve stock)
    K->>C: reserve stock
    C->>K: stock.reserved / stock.reserve-failed
    K->>O: update the order
    P->>K: payment.completed / payment.failed
    K->>O: update the payment state
    O->>K: order.cancelled
    K->>P: handle the refund
```

### AI assistant

**The store decides, the AI only understands and explains.** Prices, stock, part selection and compatibility are all computed by the backend.

```mermaid
sequenceDiagram
    actor U as Customer
    participant W as Web
    participant G as API Gateway
    participant A as Agent
    participant L as Gemini
    participant M as MCP Server
    participant S as Backend

    U->>W: "A gaming PC for about 25 million VND"
    W->>G: /ai-service/** with the access token
    G->>A: forwards once the token is checked
    loop until there is enough data (bounded rounds)
        A->>L: conversation + tool list
        L-->>A: tool request
        A->>M: run the tool
        M->>G: call the shop API
        G->>S: route to a service
        S-->>A: real data
    end
    L-->>A: answer
    A->>A: check prices and specs against tool data
    A-->>G: streamed answer + product cards
    G-->>W: passed on as it arrives (SSE)
    W-->>U: the customer presses "Save" or "Add to cart"
```

- An answer with a price or spec that no tool returned is sent back to be rewritten.
- The AI never changes a cart or an order on its own.
- The model never sees the customer's token.

## Getting started

The commands below are written for **Windows + PowerShell**.

### Prerequisites

| Tool | Version |
|---|---|
| Docker Desktop | with Docker Compose |
| JDK | 25, with `JAVA_HOME` set |
| Maven | 3.9+ |
| Node.js | 22, with `corepack enable` run once |
| [uv](https://docs.astral.sh/uv/) | only for the AI; installs Python 3.12 itself |

### 1. Get the code and create the config file

```powershell
git clone https://github.com/anhkha30804/Gear-PC.git
```

```powershell
cd Gear-PC
```

```powershell
Copy-Item server/.env.example server/.env
```

In `server/.env`, fill in SMTP (for OTP emails) and VNPAY if you want to try those features, then add the keys for the image store:

```ini
AWS_ACCESS_KEY_ID=devkey
AWS_SECRET_ACCESS_KEY=devsecret
```

### 2. Create the image store (once)

The S3 image store ([SeaweedFS](https://github.com/seaweedfs/seaweedfs)) is not part of `docker-compose.yml`. Create `server/tmp/s3.json`; its keys must match `server/.env`:

```json
{
  "identities": [
    {
      "name": "dev",
      "credentials": [{ "accessKey": "devkey", "secretKey": "devsecret" }],
      "actions": ["Admin", "Read", "Write", "List", "Tagging"]
    },
    { "name": "anonymous", "actions": ["Read"] }
  ]
}
```

```powershell
docker run -d --name pcshop-seaweedfs --restart unless-stopped -p 8333:8333 -v pcshop-seaweedfs-data:/data -v "$PWD/server/tmp/s3.json:/etc/seaweedfs/s3.json" chrislusf/seaweedfs:latest server -dir=/data -s3 -s3.config=/etc/seaweedfs/s3.json "-volume.max=100"
```

Wait about 20 seconds, then create the bucket:

```powershell
"s3.bucket.create -name pcshop-media" | docker exec -i pcshop-seaweedfs weed shell
```

The keys above are for local use only.

### 3. Run the backend and the web app

```powershell
cd server
```

```powershell
./run-all.ps1
```

The script starts the Docker infrastructure, builds with Maven, opens each service in its own window and then runs the web app. Service logs are in `server/logs/`.

### 4. Load the sample data (once)

Run this in `server/` after the services are up. The first run downloads thousands of images, so it takes a while.

```powershell
$env:POSTGRES_PASSWORD='postgres'; $env:S3_ENDPOINT='http://localhost:8333'; $env:S3_PUBLIC_BASE_URL='http://localhost:8333'; $env:AWS_ACCESS_KEY_ID='devkey'; $env:AWS_SECRET_ACCESS_KEY='devsecret'
```

```powershell
& "$env:JAVA_HOME/bin/java" -jar catalog-service/target/catalog-service-0.0.1-SNAPSHOT.jar --seed-prod
```

Newly seeded products have no stock. Set the demo stock to 10:

```powershell
& "$env:JAVA_HOME/bin/java" -jar catalog-service/target/catalog-service-0.0.1-SNAPSHOT.jar --seed-demo-stock
```

Then register the Debezium connector so the search index updates itself:

```powershell
Invoke-RestMethod -Method Put -Uri http://localhost:18083/connectors/catalog-connector/config -ContentType 'application/json' -Body ((Get-Content docker/debezium/catalog-connector.json -Raw | ConvertFrom-Json).config | ConvertTo-Json)
```

Finally, sign in as admin and open the **search index** page (`/en/admin/search-index`) to sync all products once.

### 5. Enable the AI assistant (optional)

In `ai/`:

```powershell
cd ../ai
```

```powershell
Copy-Item .env.example .env
```

Set `AGENT_LLM_API_KEYS` (a JSON array; get a key from [Google AI Studio](https://aistudio.google.com/apikey)), then:

```powershell
uv sync
```

```powershell
uv run alembic -c agent/alembic.ini upgrade head
```

Run the MCP server and the agent in **two separate windows**:

```powershell
uv run gearpc-mcp
```

```powershell
uv run gearpc-agent
```

The web app has the AI **off** by default. Close the `web-frontend` window, then start it again from `client/`:

```powershell
$env:NEXT_PUBLIC_AI_ENABLED='true'; yarn dev
```

To keep it on, put `NEXT_PUBLIC_AI_ENABLED=true` in `client/.env.local`.

### Where things run

| Service | Address |
|---|---|
| Web | http://localhost:3000/en |
| API Gateway | http://localhost:8080 |
| Eureka | http://localhost:8761 |
| Agent through the gateway (token needed) | http://localhost:8080/ai-service/api/v1 |
| Agent API docs (direct, local only) | http://localhost:8000/docs |
| Grafana | http://localhost:3300 (`admin` / `admin123`) |

### Test accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin.test@pcshop.local` | `Admin123` |
| Employee | `employee.test@pcshop.local` | `Employee123` |

> [!WARNING]
> A migration creates these accounts for local development. Change their passwords or delete them before any real deployment.

## Configuration

| File | Main settings |
|---|---|
| [`server/.env.example`](server/.env.example) | PostgreSQL, SMTP, JWT, VNPAY |
| [`client/.env.example`](client/.env.example) | Backend and AI addresses, AI switch, Google sign-in |
| [`ai/.env.example`](ai/.env.example) | Model, API keys, chat limits, token budgets |

## Testing

| Part | Directory | Commands |
|---|---|---|
| Backend | `server/` | `mvn verify` (needs the Docker infrastructure) |
| Web | `client/` | `yarn lint`, `yarn typecheck`, `yarn test:run`, `yarn test:e2e` |
| AI | `ai/` | `uv run pytest`, `uv run ruff check`, `uv run mypy` |

GitHub Actions checks the backend and the web app on pushes and pull requests; images are published to GHCR from `main` and `release/*` branches.

## Troubleshooting

| Symptom | Fix |
|---|---|
| The build cannot delete a jar file | Close the running service windows and try again |
| A service cannot connect to the database | Run `docker compose ps` in `server/`; only one PostgreSQL may use port 5433 |
| Product images do not load | `docker start pcshop-seaweedfs` |
| The AI assistant button is missing | Check `NEXT_PUBLIC_AI_ENABLED=true` and restart the web app |
| The chat says the server is busy | The Gemini quota is used up, or `AGENT_LLM_REQUESTS_PER_MINUTE` is exceeded |

To stop the infrastructure and keep the data, run `docker compose down` in `server/`. Adding `-v` **deletes all data**.

## More documentation

- [Backend](server/README.md): services, ports, observability
- [Web](client/README.md): BFF, API contracts
- [AI](ai/README.md): agent and MCP server
- [Seed data](server/scripts/README.md) (in Vietnamese)

## Data attribution

Some part specifications in the seed data come from [BuildCores OpenDB](https://github.com/buildcores/buildcores-open-db), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): **non-commercial use only**.
