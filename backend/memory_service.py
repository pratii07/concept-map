from collections import deque
from datetime import datetime
from typing import Any, Deque, Dict, List, Optional


class MemoryService:
    """Store and return the last 10 conversations."""

    def __init__(self, max_conversations: int = 10) -> None:
        self._max_conversations = max_conversations
        self._conversations: Deque[Dict[str, Any]] = deque(maxlen=max_conversations)

    def add_conversation(self, conversation: Dict[str, Any]) -> None:
        """Store a new conversation entry.

        The conversation payload can include any fields needed by the caller,
        such as topic, user_message, assistant_response, assessment, and timestamp.
        """
        entry = conversation.copy()
        entry.setdefault("timestamp", datetime.utcnow().isoformat() + "Z")
        self._conversations.append(entry)

    def get_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Return the most recent conversation history.

        Args:
            limit: Maximum number of conversations to return. Defaults to all stored.
        """
        if limit is None or limit > len(self._conversations):
            limit = len(self._conversations)

        return list(self._conversations)[-limit:]

    def get_last_conversation(self) -> Optional[Dict[str, Any]]:
        """Return the latest conversation if available."""
        if not self._conversations:
            return None
        return self._conversations[-1]

    def clear_history(self) -> None:
        """Clear all stored conversation history."""
        self._conversations.clear()
