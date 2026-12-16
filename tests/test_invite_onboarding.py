from invite_onboarding import InviteOnboarding, MemberRequest


class RecordingClient:
    def __init__(self) -> None:
        self.calls = []

    def post(self, path, body):
        self.calls.append((path, body))
        if path.endswith("user/create"):
            return {"user_id": "user-7", "email": body["email"]}
        return {"id": "session-7"}


def test_invite_code_controls_registration_before_remote_writes():
    client = RecordingClient()
    service = InviteOnboarding(client, {"MEDIA-ALPHA"})

    rejected = service.admit(MemberRequest("NOPE", "a@example.com", "pw", "A", "member-1"))
    assert rejected == {"accepted": False, "reason": "invite_required"}
    assert client.calls == []

    accepted = service.admit(MemberRequest("MEDIA-ALPHA", "a@example.com", "pw", "A", "member-1"))
    assert accepted["accepted"] is True
    assert [path for path, _ in client.calls] == [
        "/v1/auth/user/create",
        "/v1/auth/session/create",
    ]
    assert client.calls[0][1]["idempotency_key"] == "member-1"
