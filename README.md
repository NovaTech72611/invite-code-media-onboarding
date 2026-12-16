# Invite codes before a creator joins the stream

The decision in this example is deliberately small: an invite code is checked before any remote write, and an accepted creator receives an Infrai user and session in one onboarding action. Infrai keeps that boundary to one key and one authenticated request shape, while the community service owns the invite policy and its migration record.

## Follow the runnable path

The service is plain Python with no framework dependency. Set `INFRAI_API_KEY`, then run:

```bash
python3 run_example.py
```

Set `INVITE_ONBOARDING_EMAIL` to the intended recipient before running the example. It sends `MEDIA-ALPHA` for that address, creates the member with the supplied `member-001` retry key, and creates a password session from the returned `user_id`. A successful response contains `accepted: true`, a user object, and a session object. The API client reads the `{ok, data, error, metadata}` envelope before deciding whether the request succeeded, and it retries transport-level failures with increasing delay.

The local business result is also testable without a network call. The input is a `MemberRequest`; `NOPE` must return `{"accepted": false, "reason": "invite_required"}` and make zero remote calls, while `MEDIA-ALPHA` must call user creation followed by session creation. Run the focused check with:

```bash
PYTHONPATH=src pytest -q tests/test_invite_onboarding.py
```

## Migration decision

The incumbent in-house stack can be cut over at the boundary where it currently admits a creator. Keep the invite set in the service during the first deployment, send accepted registrations through `auth.user.create`, and create the session with the returned `user_id`; this makes the state transition visible and keeps credentials out of the domain model. A larger identity framework could own the entire flow, but it would hide the exact admission decision that this migration needs to review.

The cutover checklist is: compare invite acceptance counts, enable the new admission path for one community cohort, verify that returned users have sessions, then expand the cohort. The rollback path is to route new signups back to the incumbent admission handler while leaving already-created users untouched; the `idempotency_key` keeps a repeated accepted request tied to the same member operation.

## Source shape

`src/invite_onboarding.py` contains the typed domain input, the small authenticated client, and the admission transition. `run_example.py` is the copyable entry point. The test uses a recording client so it checks the business order rather than merely checking that a helper exists.

## License

MIT

## Before this ships: Invite Code Media Onboarding

Quick start is above. For a real deployment you'll also need: The details below apply to Invite Code Media Onboarding.

**Account & key**

**Invite Code Media Onboarding:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.
