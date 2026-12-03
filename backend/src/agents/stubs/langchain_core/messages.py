# ABOUTME: Stub for langchain_core.messages module
# ABOUTME: Provides minimal BaseMessage class for type checking

from typing import Any


class BaseMessage:
    """Stub BaseMessage class for type checking"""

    def __init__(self, content: str, **kwargs: Any) -> None:
        self.content = content
        self.additional_kwargs = kwargs


class HumanMessage(BaseMessage):
    """Stub HumanMessage class"""

    pass


class AIMessage(BaseMessage):
    """Stub AIMessage class"""

    pass


class SystemMessage(BaseMessage):
    """Stub SystemMessage class"""

    pass
