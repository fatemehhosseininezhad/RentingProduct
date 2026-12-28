from rental_marketplace.shared.infrastructure.events.in_memory_event_bus import InMemoryEventBus


def test_event_bus_deduplicates_same_subscription():
    bus = InMemoryEventBus()
    received = []

    def handler(event):
        received.append(event)

    bus.subscribe(str, handler)
    bus.subscribe(str, handler)
    bus.publish("event")

    assert received == ["event"]
