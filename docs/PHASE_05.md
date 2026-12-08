# Phase 5 — Local conversation memory

## Goal

Persist chat history on the user's computer without a cloud database, account, API key, or separate service.

## Architecture

```text
PySide6 Chat UI
      |
Conversation Service / UI actions
      |
LocalChatStore repository
      |
SQLite database (WAL, foreign keys)
      |
%LOCALAPPDATA%/MSR Tech/AI Keyboard/chat_history.sqlite3
```

On Linux, the database is stored under `$XDG_DATA_HOME/MSR Tech/AI Keyboard` (or `~/.local/share` when XDG_DATA_HOME is not set).

## Implemented

- SQLite schema for conversations and messages.
- Conversation list ordered by recent activity.
- User and assistant messages stored locally.
- First user message becomes the conversation title.
- Existing conversations are restored when the app starts.
- Selecting a history item loads that conversation.
- New conversation creates a separate local thread.
- Deleting a conversation cascades to its messages at the storage layer.
- Database connections are short-lived, foreign keys are enabled, and WAL mode supports safe local access.

## Privacy and limits

The database is stored in the current Windows user's application data folder. It is not encrypted by this phase; Windows account/device security remains important. Chat history is not synced to the cloud. The local model receives the active conversation history from the application.

## Verification

Unit tests cover persistence across store instances, title generation, deletion cascade, and input validation. Windows CI is the automated compatibility check; the target PC should also be tested locally.
