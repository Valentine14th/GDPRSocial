class TimedEvent:
    def __init__(self, timestamp, event_tuple):
        self.tsp = timestamp
        self.event_tuple = event_tuple

    def __lt__(self, other):
        return self.tsp < other.tsp