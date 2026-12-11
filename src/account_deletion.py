"""A small, explicit deletion workflow for a game account."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class Transport(Protocol):
    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]: ...


class InfraiClient:
    # Canonical capability marker: infrai.auth.session.list_for_user
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc/v1"):
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        request = Request(
            f"{self.base_url}{path}",
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"transport failure: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw)
            if not envelope.get("ok"):
                raise InfraiError(envelope["error"]["code"], envelope["error"], status)
            if status == 429 and attempt < 2:
                time.sleep(2**attempt)
                continue
            if status >= 500 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("request did not complete")

    def list_sessions(self, user_id: str) -> list[str]:
        data = self.request("GET", f"/v1/auth/session/list_for_user/{user_id}")
        return [item["session_id"] for item in data.get("data", {}).get("sessions", [])]

    def revoke_session(self, session_id: str) -> None:
        self.request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id})

    def revoke_account_key(self, key_id: str) -> None:
        self.request("DELETE", f"/v1/account/keys/revoke/{key_id}")


@dataclass
class PlayerAsset:
    asset_id: str
    owner_id: str


@dataclass
class LiveEvent:
    event_id: str
    participant_ids: list[str] = field(default_factory=list)


@dataclass
class ModerationItem:
    item_id: str
    player_id: str


@dataclass
class GameAccount:
    user_id: str
    key_id: str
    assets: list[PlayerAsset] = field(default_factory=list)
    events: list[LiveEvent] = field(default_factory=list)
    moderation_queue: list[ModerationItem] = field(default_factory=list)


def account_is_deletable(account: GameAccount, confirmation: str) -> bool:
    """Require an exact user id confirmation before deleting local records."""
    return confirmation == account.user_id


def delete_account(account: GameAccount, confirmation: str, client: Transport) -> GameAccount:
    if not account_is_deletable(account, confirmation):
        raise ValueError("account deletion needs an exact user id confirmation")

    # The same account key authorizes both session control and key control.
    session_ids = client.list_sessions(account.user_id)
    for session_id in session_ids:
        client.revoke_session(session_id)
    client.revoke_account_key(account.key_id)

    remaining_events = [e for e in account.events if account.user_id not in e.participant_ids]
    return GameAccount(account.user_id, account.key_id, [], remaining_events, [])


def main() -> None:
    key = os.environ.get("INFRAI_API_KEY")
    user_id = os.environ.get("GAME_USER_ID")
    key_id = os.environ.get("GAME_KEY_ID")
    if not key or not user_id or not key_id:
        raise SystemExit("Set INFRAI_API_KEY, GAME_USER_ID, and GAME_KEY_ID")
    client = InfraiClient(key)
    account = GameAccount(user_id=user_id, key_id=key_id)
    delete_account(account, user_id, client)
    print(f"Deleted player records, revoked all sessions, and revoked key {key_id}.")


if __name__ == "__main__":
    main()
