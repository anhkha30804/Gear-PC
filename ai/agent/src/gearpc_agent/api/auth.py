"""Finds out who is calling, using the Java services' token checks and the gateway's revocation check."""

import logging
from typing import Annotated, Any
from uuid import UUID

import jwt
from fastapi import Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import SecretStr
from redis.asyncio import Redis
from redis.exceptions import RedisError

from gearpc_agent.api.errors import ApiError, ErrorCode

logger = logging.getLogger(__name__)

AUDIENCE = "pc-shopping-api"
ACCESS_TOKEN_TYPE = "access"  # noqa: S105 - a claim value, not a secret
ACTIVE_STATUS = "ACTIVE"
CLOCK_SKEW_SECONDS = 60  # Spring Security's default, so both sides accept the same tokens
# Written by identity-service's TokenRevocationService: tokens issued before this epoch second are void.
REVOKED_BEFORE_PREFIX = "revoked-before:account:"


class TokenVerifier:
    def __init__(self, signing_keys: jwt.PyJWKClient, issuer: str, redis: Redis) -> None:
        self._signing_keys = signing_keys
        self._issuer = issuer
        self._redis = redis

    async def account_id(self, token: str) -> UUID:
        """The account behind a valid access token; anything else is refused."""
        try:
            # Fetching the signing keys blocks, so it must not run on the event loop.
            claims = await run_in_threadpool(self._decode, token)
            account_id = UUID(str(claims.get("accountId")))
        except jwt.PyJWKClientConnectionError as exc:
            logger.warning("Signing keys are unavailable: %s", exc)
            raise ApiError(ErrorCode.SERVICE_UNAVAILABLE) from exc
        except (jwt.PyJWTError, ValueError) as exc:
            raise ApiError(ErrorCode.UNAUTHORIZED) from exc

        if claims.get("type") != ACCESS_TOKEN_TYPE or str(claims.get("status")).upper() != ACTIVE_STATUS:
            raise ApiError(ErrorCode.UNAUTHORIZED)
        if await self._is_revoked(account_id, claims["iat"]):
            raise ApiError(ErrorCode.UNAUTHORIZED)
        return account_id

    def _decode(self, token: str) -> dict[str, Any]:
        return jwt.decode(
            token,
            self._signing_keys.get_signing_key_from_jwt(token),
            algorithms=["RS256"],
            issuer=self._issuer,
            audience=AUDIENCE,
            leeway=CLOCK_SKEW_SECONDS,
            options={"require": ["exp", "iat", "iss", "aud"]},
        )

    async def _is_revoked(self, account_id: UUID, issued_at: float) -> bool:
        try:
            marker = await self._redis.get(f"{REVOKED_BEFORE_PREFIX}{account_id}")
        except RedisError as exc:
            # Refuse: a logged-out token must not slip through. 503, not 401, so the client keeps its session.
            logger.warning("Token revocation store is unavailable: %s", exc)
            raise ApiError(ErrorCode.SERVICE_UNAVAILABLE) from exc
        return marker is not None and int(issued_at) < int(marker)


_bearer = HTTPBearer(auto_error=False)


async def current_user(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> UUID:
    if credentials is None:
        raise ApiError(ErrorCode.UNAUTHORIZED)
    verifier: TokenVerifier = request.app.state.token_verifier
    return await verifier.account_id(credentials.credentials)


CurrentUser = Annotated[UUID, Depends(current_user)]


async def access_token(
    _user: CurrentUser, credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)]
) -> SecretStr:
    """The token of the current user, already verified, to call the shop in their name."""
    return SecretStr(credentials.credentials)


AccessToken = Annotated[SecretStr, Depends(access_token)]
