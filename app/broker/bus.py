from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable

EventHandler = Callable[[dict], None]


@dataclass
class InMemoryBroker:
    _subscribers: dict[str, list[EventHandler]] = field(
        default_factory=lambda: defaultdict(list)
    )
    _processed_ids: set[str] = field(default_factory=set)

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        self._subscribers[topic].append(handler)

    def publish(self, topic: str, event: dict, event_id: str | None = None) -> bool:
        if event_id is not None:
            if event_id in self._processed_ids:
                return False
            self._processed_ids.add(event_id)

        for handler in list(self._subscribers.get(topic, [])):
            handler(event)
        return True
