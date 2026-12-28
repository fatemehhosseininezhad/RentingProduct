from collections import defaultdict
from typing import Callable


class InMemoryEventBus:

    def __init__(self):
        self._handlers: dict[type, list[Callable]] = defaultdict(list)

    def subscribe(
        self,
        event_type: type,
        handler: Callable,
    ) -> None:
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def publish(self, event: object) -> None:
        event_type = type(event)

        handlers = self._handlers.get(event_type, [])

        for handler in handlers:
            handler(event)
