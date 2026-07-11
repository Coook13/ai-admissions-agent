import pytest
from app import conversation


@pytest.fixture(autouse=True)
def reset_store():
    conversation._store.clear()
    yield
    conversation._store.clear()


def test_get_returns_empty_list_for_new_user():
    assert conversation.get("Uxxxxxxxxx") == []


def test_append_adds_user_and_assistant_messages():
    conversation.append("Uxxxxxxxxx", "hi", "hello")
    history = conversation.get("Uxxxxxxxxx")
    assert history == [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]


def test_append_truncates_to_max_pairs():
    for i in range(25):
        conversation.append("Uxxxxxxxxx", f"u{i}", f"a{i}")
    history = conversation.get("Uxxxxxxxxx")
    assert len(history) == 40
    assert history[0] == {"role": "user", "content": "u5"}
    assert history[-1] == {"role": "assistant", "content": "a24"}


def test_users_are_isolated():
    conversation.append("Uaaa", "hi from A", "reply to A")
    conversation.append("Ubbb", "hi from B", "reply to B")
    assert len(conversation.get("Uaaa")) == 2
    assert len(conversation.get("Ubbb")) == 2
    assert conversation.get("Uaaa")[0]["content"] == "hi from A"
