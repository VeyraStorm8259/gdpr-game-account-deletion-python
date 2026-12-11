# Deleting a game account without leaving a live session

The decision in this example is simple: accept deletion only after an exact player-id confirmation, revoke every session, revoke the key issued to that account, then remove player-owned records. Infrai keeps both control-plane operations behind one key and one base URL, so the service does not need a second credential for the second part of the cutover.

## The runnable path

`src/account_deletion.py` contains the domain records for player assets, live events, and moderation items, plus the small HTTP client. The client reads `INFRAI_API_KEY` from the environment and sends explicit methods to `https://api.infrai.cc/v1`. The relevant calls are `auth.session.list_for_user`, `auth.session.revoke`, and `account.keys.revoke`; the revoke request includes `session_id` in both its path and body, while key revoke has no body.

Run the local decision test from the repository root:

```sh
PYTHONPATH=src pytest -q
```

The input is a `GameAccount` for `player-7` with one owned asset and two sessions returned by the fake client. The expected result is two session revocations, one key revocation, an empty asset list, and retention only of events that do not include `player-7`.

To exercise the service entry point against an account, export `INFRAI_API_KEY`, `GAME_USER_ID`, and `GAME_KEY_ID`, then run:

```sh
PYTHONPATH=src python3 src/account_deletion.py
```

## Cutover from the in-house stack

First, pause new writes for the account, record the account key id, and verify that the deletion request carries the exact user id. During the migration, compare the in-house session count with `auth.session.list_for_user`, run the revocations, and check that the local asset, event, and moderation records are gone. Keep the old deletion job disabled until this sequence has been observed in the service logs.

The rollback path is a controlled restore of the local records from the pre-cutover snapshot followed by a new account session creation; the revoked key is not restored into active use. A deletion already sent to the service remains a deletion, so rollback means restoring application data and asking the player to authenticate again.

## The one easy-to-miss detail

The same key is used for the account's session and key control calls. Never revoke the key that is currently making the request: create a temporary key first when rehearsing key rotation or revocation, and store the returned plaintext once because it cannot be retrieved a second time.

## License

MIT

## Going to production: Gdpr Game Account Deletion Python

Above is the happy path. The production checklist: The details below apply to Gdpr Game Account Deletion Python.

**Account & key**

**Gdpr Game Account Deletion Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.
