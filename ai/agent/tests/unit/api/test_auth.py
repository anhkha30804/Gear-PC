import asyncio
import json
import time
from typing import Any
from uuid import UUID, uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from gearpc_agent.api.auth import TokenVerifier
from gearpc_agent.api.errors import ApiError, ErrorCode
from gearpc_agent.config import Settings
from gearpc_agent.main import create_app

ISSUER = "http://identity-service"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
ACCOUNT = uuid4()


class FakeSigningKeys(jwt.PyJWKClient):
    """Serves KEY as identity-service would, without a network call."""

    def __init__(self, reachable: bool = True) -> None:
        super().__init__("http://unused")
        self._reachable = reachable

    def fetch_data(self) -> Any:
        if not self._reachable:
            raise jwt.PyJWKClientConnectionError("down")
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
        return {"keys": [{**jwk, "kid": "key-1", "use": "sig", "alg": "RS256"}]}


class FakeRedis(Redis):
    def __init__(self, marker: str | None = None, reachable: bool = True) -> None:
        self._marker = marker
        self._reachable = reachable

    async def get(self, name: Any) -> Any:
        if not self._reachable:
            raise RedisConnectionError("down")
        return self._marker if name == f"revoked-before:account:{ACCOUNT}" else None

    def __del__(self, *_: Any) -> None:
        """The real client closes its connections here; this one has none."""


def make_token(key: rsa.RSAPrivateKey = KEY, kid: str = "key-1", **changes: Any) -> str:
    now = int(time.time())
    claims = {
        "sub": "user@example.com",
        "iss": ISSUER,
        "aud": ["pc-shopping-api"],
        "accountId": str(ACCOUNT),
        "role": "CUSTOMER",
        "status": "ACTIVE",
        "type": "access",
        "iat": now,
        "exp": now + 900,
        **changes,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


def verify(token: str, redis: Redis | None = None, keys: jwt.PyJWKClient | None = None) -> UUID:
    verifier = TokenVerifier(keys or FakeSigningKeys(), ISSUER, redis or FakeRedis())
    return asyncio.run(verifier.account_id(token))


def test_valid_token_gives_the_account() -> None:
    assert verify(make_token()) == ACCOUNT


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("not-a-token", id="garbage"),
        pytest.param(make_token(key=OTHER_KEY), id="signed by someone else"),
        pytest.param(make_token(kid="unknown"), id="unknown key"),
        pytest.param(make_token(exp=int(time.time()) - 120), id="expired"),
        pytest.param(make_token(exp=None), id="never expires"),
        pytest.param(make_token(iss="http://evil"), id="other issuer"),
        pytest.param(make_token(aud=["other-api"]), id="other audience"),
        pytest.param(make_token(aud=None, type="REFRESH"), id="refresh token"),
        pytest.param(make_token(type="REFRESH"), id="wrong type"),
        pytest.param(make_token(status="LOCKED"), id="locked account"),
        pytest.param(make_token(accountId=None), id="no account"),
        pytest.param(make_token(accountId="123"), id="malformed account"),
        pytest.param(jwt.encode({"accountId": str(ACCOUNT)}, "", algorithm="none"), id="unsigned"),
    ],
)
def test_bad_token_is_refused(token: str) -> None:
    with pytest.raises(ApiError) as refused:
        verify(token)
    assert refused.value.code is ErrorCode.UNAUTHORIZED


def test_token_issued_before_logout_is_refused() -> None:
    now = int(time.time())
    with pytest.raises(ApiError) as refused:
        verify(make_token(iat=now - 10), FakeRedis(marker=str(now)))
    assert refused.value.code is ErrorCode.UNAUTHORIZED


def test_token_issued_after_logout_is_accepted() -> None:
    now = int(time.time())
    assert verify(make_token(iat=now), FakeRedis(marker=str(now))) == ACCOUNT


def test_unreachable_dependencies_refuse_without_blaming_the_token() -> None:
    for redis, keys in ((FakeRedis(reachable=False), None), (None, FakeSigningKeys(reachable=False))):
        with pytest.raises(ApiError) as refused:
            verify(make_token(), redis, keys)
        assert refused.value.code is ErrorCode.SERVICE_UNAVAILABLE


def test_request_without_a_token() -> None:
    response = TestClient(create_app(Settings())).get("/api/v1/conversations")
    assert (response.status_code, response.json()["message"]) == (401, "UNAUTHORIZED")
    assert response.headers["www-authenticate"] == "Bearer"
