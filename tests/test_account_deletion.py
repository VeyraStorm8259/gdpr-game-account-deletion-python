from account_deletion import GameAccount, LiveEvent, PlayerAsset, delete_account


class RecordingClient:
    def __init__(self):
        self.calls = []

    def list_sessions(self, user_id):
        self.calls.append(("list", user_id))
        return ["session-a", "session-b"]

    def revoke_session(self, session_id):
        self.calls.append(("session", session_id))

    def revoke_account_key(self, key_id):
        self.calls.append(("key", key_id))


def test_deletion_revokes_sessions_and_key_and_removes_player_records():
    account = GameAccount(
        user_id="player-7",
        key_id="key-9",
        assets=[PlayerAsset("sword", "player-7")],
        events=[LiveEvent("raid", ["player-7", "player-8"]), LiveEvent("arena", ["player-8"])],
    )
    client = RecordingClient()

    result = delete_account(account, "player-7", client)

    assert client.calls == [("list", "player-7"), ("session", "session-a"), ("session", "session-b"), ("key", "key-9")]
    assert result.assets == []
    assert [event.event_id for event in result.events] == ["arena"]

