# GearPC AI

The GearPC shopping assistant. `agent/` is the chat service (Python, FastAPI, LangGraph). `mcp_server/` lets it
look up the shop's products and build PCs through the gateway; start both.

Clients reach the agent through the API gateway, under `http://localhost:8080/ai-service/**`; the gateway finds it at
`AI_AGENT_URL` (default `http://127.0.0.1:8000`). Port 8000 itself should stay private.

Needs [uv](https://docs.astral.sh/uv/); uv installs Python 3.12 by itself. Run everything from this folder:

| Command | What it does |
|---|---|
| `uv sync` | Install dependencies |
| `uv run gearpc-agent` | Start the agent at `http://localhost:8000` (`/health`, `/docs`) |
| `uv run gearpc-mcp` | Start the MCP server at `http://localhost:8100/mcp`; needs the gateway, catalog and search |
| `uv run alembic -c agent/alembic.ini upgrade head` | Create or update the tables |
| `uv run pytest` | Run all tests; needs Postgres, each database test uses its own temporary database |
| `uv run pytest agent/tests/unit mcp_server/tests` | Run the tests that need nothing else running |
| `uv run ruff check` / `uv run ruff format` | Lint / format |
| `uv run mypy` | Check types |

The agent stores conversations in `assistant_db`, on the Postgres of `../server/docker-compose.yml` (port 5433; if
`POSTGRES_PORT` says otherwise, set `AGENT_DATABASE_URL` in `.env`). A new
Postgres volume creates that database by itself. On an older volume, create it once:

```bash
docker exec pcshop-postgres createdb -U postgres assistant_db
```

Every route except `/health` needs an access token from identity-service, so that service and Redis must be running.

The LLM is Gemini, called directly in production or through a local router in tests. The two differ only in
`AGENT_LLM_BASE_URL` and `AGENT_LLM_API_KEYS` (a JSON array); see `.env.example`.

To change settings, copy `.env.example` to `.env`: it lists every setting, among them how many messages a customer
may send a minute and a day, timeouts, token budgets and tool rounds. Restart the service afterwards.
