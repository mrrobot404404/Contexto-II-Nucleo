from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from adapters.postgres_approval import Approval
from adapters.telegram_approval import Gateway
from core.approval import ApprovalState
from core.approval_signature import ApprovalProof
from core.data import Document, canonical, sha256


class FakeQueue:
    def __init__(self) -> None:
        payload = {"message": "laboratorio"}
        self.item = Approval(
            uuid4(), payload, sha256(canonical(payload)), ApprovalState.PENDING,
            datetime.now(UTC) + timedelta(hours=1),
        )
        self.decisions = 0

    async def get(self, approval_id: UUID) -> Approval | None:
        return self.item if approval_id == self.item.id else None

    async def pending(self) -> list[Approval]:
        return [self.item] if self.item.state is ApprovalState.PENDING else []

    async def expire_due(self) -> int:
        return 0

    async def digest(self) -> dict[str, int]:
        return {self.item.state.value: 1}

    async def signature_timestamp(self, attempt_id: UUID) -> int | None:
        return None

    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str,
        attempt_id: UUID | None = None, proof: ApprovalProof | None = None,
    ) -> ApprovalState:
        assert approval_id == self.item.id and expected_hash == self.item.payload_hash
        assert actor == "telegram:123" and proof is not None
        self.decisions += 1
        self.item = replace(self.item, state=decision)
        return decision


class FakeAPI:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Document]] = []

    async def call(self, method: str, payload: Document) -> object:
        self.calls.append((method, payload))
        return None


def update(data: str, user: int = 123, chat_type: str = "private") -> Document:
    return {"callback_query": {"id": "q", "data": data, "from": {"id": user},
            "message": {"chat": {"id": user, "type": chat_type}}}}


async def test_notification_binding_and_authorized_callback() -> None:
    queue, api = FakeQueue(), FakeAPI()
    gateway = Gateway(queue, api, 123, b"k" * 32, signing_key=b"s" * 32)
    await gateway.notify()
    await gateway.notify()
    assert len(api.calls) == 1
    data = gateway.callback(queue.item, ApprovalState.APPROVED)
    assert len(data.encode()) <= 64
    await gateway.handle(update(data, 456))
    await gateway.handle(update(data, chat_type="group"))
    await gateway.handle(update("R" + data[1:]))
    assert queue.decisions == 0
    await gateway.handle(update(data))
    assert queue.decisions == 1
    assert queue.item.state is ApprovalState.APPROVED


async def test_changed_payload_and_digest() -> None:
    queue, api = FakeQueue(), FakeAPI()
    gateway = Gateway(queue, api, 123, b"k" * 32, signing_key=b"s" * 32)
    data = gateway.callback(queue.item, ApprovalState.REJECTED)
    payload = {"message": "different"}
    queue.item = replace(queue.item, payload=payload, payload_hash=sha256(canonical(payload)))
    await gateway.handle(update(data))
    assert queue.decisions == 0
    await gateway.handle({"message": {"from": {"id": 123},
                         "chat": {"id": 123, "type": "private"}, "text": "/digest"}})
    assert api.calls[-1][0] == "sendMessage"
    assert "PENDING: 1" in api.calls[-1][1]["text"]
