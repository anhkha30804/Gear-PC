# GearPC AI

The shopping assistant of GearPC. A customer asks in Vietnamese; the assistant looks things up in the shop and answers with real products, prices and PC builds.

One rule shapes the design: **the shop decides, the model only understands and explains.** Prices, stock, part selection and compatibility are computed by the backend. The model chooses which tool to call and puts the result into words.

## Overview

Two processes, both Python 3.12, in one [uv](https://docs.astral.sh/uv/) workspace:

| Package | Process | Port | Responsibility |
|---|---|---|---|
| `agent/` | `gearpc-agent` | 8000 | Chat API (FastAPI), model and tool loop (LangGraph), answer checking, conversation storage |
| `mcp_server/` | `gearpc-mcp` | 8100 | The shop as MCP tools. Stateless: no model, no database |

```mermaid
flowchart LR
    web[Web] --> gw["API Gateway :8080"]
    gw -- "/ai-service/**" --> agent["Agent :8000"]
    agent --> gemini{{Gemini}}
    agent -- MCP --> mcp["MCP server :8100"]
    mcp --> gw
    agent --> pg[("assistant_db")]
    agent --> redis[("Redis")]
```

Clients reach the agent through the API gateway, under `http://localhost:8080/ai-service/**`. The gateway finds it at `AI_AGENT_URL` (default `http://127.0.0.1:8000`). Ports 8000 and 8100 should stay private.

## A chat turn

1. The agent checks the access token (signature, expiry, logout) and the customer's message limits.
2. It builds the prompt from the system prompt, recent turns, the customer's requirements and the build under discussion, within a token budget.
3. The model asks for tools; the agent runs them and returns the results, for a bounded number of rounds.
4. Every price and specification in the answer is compared with what the tools returned. A wrong one is sent back once to be rewritten; if it is still wrong, the sentence is dropped.
5. The answer is streamed as server-sent events, with cards for products, builds and the cart.

The assistant never changes anything on its own. Saving a build or adding to the cart happens only when the customer presses the button. The model never sees the customer's token.

## Tools

Served by the MCP server:

| Tool | Purpose |
|---|---|
| `search_products` | Find products by name, category, brand and price |
| `get_products` | Details of specific products |
| `build_pc` | Build a PC for a need and a budget |
| `change_build` | Change parts of an existing build |
| `choose_build` | Pick one of the proposed builds |
| `get_builds` | Read the versions of a build |
| `get_saved_builds` | List the builds the customer saved |
| `check_compatibility` | Check whether chosen parts work together |
| `get_cart` | Read the cart with current prices |

Run inside the agent:

| Tool | Purpose |
|---|---|
| `update_requirements` | Record what the customer needs (use, budget, owned parts) |
| `offer_action` | Offer a "save" or "add to cart" button |

## Getting started

The shop has to be running first: PostgreSQL, Redis, identity-service, catalog, search and the gateway. See the [backend README](../server/README.md).

Run these from this folder. uv installs Python 3.12 by itself.

```powershell
Copy-Item .env.example .env
```

Set `AGENT_LLM_API_KEYS` in `.env`, a JSON array such as `["key-1","key-2"]`, with keys from [Google AI Studio](https://aistudio.google.com/apikey). Then:

```powershell
uv sync
```

```powershell
uv run alembic -c agent/alembic.ini upgrade head
```

Start each process in its own terminal:

```powershell
uv run gearpc-mcp
```

```powershell
uv run gearpc-agent
```

The agent answers on `/health`, and documents its API at `http://localhost:8000/docs`.

Conversations are stored in `assistant_db` on the PostgreSQL of `../server/docker-compose.yml` (port 5433; if yours differs, set `AGENT_DATABASE_URL`). A new volume creates the database by itself. On an older volume, create it once:

```powershell
docker exec pcshop-postgres createdb -U postgres assistant_db
```

## API

All routes are under `/api/v1` and need an access token from identity-service.

| Method and path | Purpose |
|---|---|
| `POST /conversations` | Create a conversation |
| `GET /conversations` | List conversations, most recently used first |
| `GET /conversations/{id}/turns` | Read the turns of a conversation |
| `DELETE /conversations/{id}` | Delete a conversation and its memory |
| `POST /conversations/{id}/chat` | Send a message and receive the answer as SSE |

The chat body is `{"request_id": "<uuid>", "message": "..."}`. Sending the same `request_id` again never creates a second turn. The stream carries these events:

| Event | Meaning |
|---|---|
| `start` | The turn was accepted |
| `searching` | The assistant is looking something up |
| `delta` | A piece of the answer |
| `completed` | The full turn, with its cards |
| `error` | The turn failed (`AI_RUN_FAILED`) or the server is busy (`AI_SERVER_BUSY`) |

## Configuration

[`.env.example`](.env.example) lists every setting. Restart the process after a change; a value outside its allowed range stops the agent at startup.

| Setting | Default | Meaning |
|---|---|---|
| `AGENT_LLM_MODEL` | `gemini-3.5-flash-lite` | Model |
| `AGENT_LLM_API_KEYS` | none | Keys, used in turn when one is refused |
| `AGENT_LLM_BASE_URL` | empty | Empty calls Google directly; otherwise a router |
| `AGENT_LLM_REQUESTS_PER_MINUTE` | 20 | Model requests for the whole shop |
| `AGENT_CHAT_TURNS_PER_MINUTE` | 6 | Messages per customer; 0 removes the limit |
| `AGENT_CHAT_TURNS_PER_DAY` | 100 | Messages per customer and day |
| `AGENT_TURN_TIMEOUT_SECONDS` | 45 | Time for a whole answer |
| `AGENT_MAX_TOOL_ROUNDS` | 6 | Tool rounds in one answer |
| `AGENT_EVIDENCE_MODE` | `enforce` | `log` only reports unsupported figures |

## Development

| Command | What it does |
|---|---|
| `uv run pytest` | All tests; needs PostgreSQL, each database test uses its own temporary database |
| `uv run pytest agent/tests/unit mcp_server/tests` | Tests that need nothing else running |
| `uv run ruff check` and `uv run ruff format` | Lint and format |
| `uv run mypy` | Type check |

```text
agent/src/gearpc_agent/
  api/            HTTP: authentication, routes, error codes
  conversations/  life of a turn: start, save, deduplicate, recover, quota
  graph/          the model and tool loop
  context/        what the model sees and what gets checked
  tools/          MCP client and the agent's own tools
  llm/            Gemini client, key rotation, rate limit
  prompts/        system prompt

mcp_server/src/gearpc_mcp/
  tools/          what the model sees
  backend/        calls to the shop's API
```
