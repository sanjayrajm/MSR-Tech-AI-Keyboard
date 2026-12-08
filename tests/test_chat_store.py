from msr_ai_keyboard.models.chat_store import LocalChatStore


def test_conversation_and_messages_survive_store_restart(tmp_path):
    database = tmp_path / "chat.sqlite3"
    store = LocalChatStore(database)
    conversation_id = store.create_conversation()
    store.add_message(conversation_id, "user", "  Hello MSR AI  ")
    store.add_message(conversation_id, "assistant", "Hello! How can I help?")

    reopened = LocalChatStore(database)
    conversations = reopened.list_conversations()
    messages = reopened.get_messages(conversation_id)

    assert len(conversations) == 1
    assert conversations[0].id == conversation_id
    assert conversations[0].title == "Hello MSR AI"
    assert [(message.role, message.content) for message in messages] == [
        ("user", "Hello MSR AI"),
        ("assistant", "Hello! How can I help?"),
    ]


def test_deleting_conversation_cascades_to_messages(tmp_path):
    store = LocalChatStore(tmp_path / "chat.sqlite3")
    conversation_id = store.create_conversation()
    store.add_message(conversation_id, "user", "Delete me")

    store.delete_conversation(conversation_id)

    assert store.list_conversations() == []
    try:
        store.get_messages(conversation_id)
    except KeyError:
        pass
    else:
        raise AssertionError("Expected missing conversation to raise KeyError")


def test_rejects_invalid_message_role_and_empty_content(tmp_path):
    store = LocalChatStore(tmp_path / "chat.sqlite3")
    conversation_id = store.create_conversation()

    for role, content, error in [
        ("system", "not allowed", ValueError),
        ("user", "   ", ValueError),
    ]:
        try:
            store.add_message(conversation_id, role, content)
        except error:
            pass
        else:
            raise AssertionError(f"Expected {error.__name__}")
