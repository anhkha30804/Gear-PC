"""What the tools about the customer's own data share."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from gearpc_mcp.backend.catalog import BackendUnavailableError
from gearpc_mcp.backend.customer import RefusedError, SignInRequiredError
from gearpc_mcp.tools.products import UNAVAILABLE

logger = logging.getLogger(__name__)

SIGN_IN = "The customer's sign-in has expired. Ask them to sign in again; nothing was built or changed."


@asynccontextmanager
async def refusals(tool: str) -> AsyncIterator[None]:
    """Says every failure in words the LLM can act on."""
    try:
        yield
    except SignInRequiredError as exc:
        raise ToolError(SIGN_IN) from exc
    except RefusedError as exc:
        raise ToolError(f"Nothing was changed. {exc}") from exc
    except BackendUnavailableError as exc:
        logger.warning("%s: %s", tool, exc)
        raise ToolError(UNAVAILABLE) from exc


def authorization(ctx: Context[Any, Any]) -> str | None:
    """Passed on as it came. Never an argument, which the LLM could see or invent."""
    return (ctx.headers or {}).get("authorization")
