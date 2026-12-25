from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from gearpc_agent.api.envelope import ApiResponse

router = APIRouter(tags=["health"])


class Health(BaseModel):
    status: Literal["UP"] = "UP"


@router.get("/health")
async def health() -> ApiResponse[Health]:
    """The process answers requests. It does not check dependencies."""
    return ApiResponse(data=Health())
