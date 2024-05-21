import asyncio
class TimedEvent:
    def __init__(self, timestamp, event_tuple):
        self.timestamp = timestamp
        self.event_tuple = event_tuple  # (tsp, asyncio.Queue(), stm)

    def __lt__(self, other):
        return self.timestamp < other.timestamp
class Instrument:
    async def __call__(self, target):
        # Do some async operations
        await asyncio.sleep(1)
        print("Async operations done")
        # Now call the original target class
        return target

# Original class to be decorated
class MyClass:
    def __init__(self):
        pass
    
    def method(self):
        print("Method called")

async def main():
    instrument = Instrument()
    # Decorate MyClass with async call
    decorated_class = await instrument(MyClass)  # This line calls __call__ synchronously
    # Create an instance of the decorated class
    instance = decorated_class()
    # Call a method of the decorated class
    instance.method()

asyncio.run(main())

