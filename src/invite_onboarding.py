"""Invite-gated onboarding for a small media streaming community."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


AUTH_USER_CREATE_CAPABILITY = "auth.user.create"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                self._check_envelope(envelope, status)
                return envelope["data"]
            except HTTPError as error:
                payload = json.loads(error.read().decode("utf-8"))
                self._check_envelope(payload, error.code)
                raise AssertionError("an unsuccessful envelope should raise")
            except URLError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        raise AssertionError("retry loop must return or raise")

    @staticmethod
    def _check_envelope(envelope: dict[str, Any], status: int) -> None:
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)


@dataclass(frozen=True)
class MemberRequest:
    invite_code: str
    email: str
    password: str
    name: str
    idempotency_key: str


class InviteOnboarding:
    def __init__(self, client: InfraiClient, invite_codes: set[str]) -> None:
        self.client = client
        self.invite_codes = invite_codes

    def admit(self, request: MemberRequest) -> dict[str, Any]:
        if request.invite_code not in self.invite_codes:
            return {"accepted": False, "reason": "invite_required"}

        user = self.client.post(
            "/v1/auth/user/create",
            {
                "email": request.email,
                "password": request.password,
                "name": request.name,
                "metadata": {"community": "media-streaming"},
                "vendor": "in-house",
                "mode": "default_vendor",
                "idempotency_key": request.idempotency_key,
            },
        )
        session = self.client.post(
            "/v1/auth/session/create",
            {"user_id": user["user_id"], "method": "password", "mfa_factor": None, "require_mfa": False},
        )
        return {"accepted": True, "user": user, "session": session}


def example() -> dict[str, Any]:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("Set INFRAI_API_KEY before running the live example.")
    email = os.environ.get("INVITE_ONBOARDING_EMAIL")
    if not email:
        raise RuntimeError("Set INVITE_ONBOARDING_EMAIL before running the live example.")
    service = InviteOnboarding(InfraiClient(key), {"MEDIA-ALPHA"})
    return service.admit(MemberRequest("MEDIA-ALPHA", email, "choose-a-password", "Creator", "member-001"))


if __name__ == "__main__":
    print(json.dumps(example(), indent=2))
