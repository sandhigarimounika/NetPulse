import asyncio
from time import perf_counter

from app.services.probe import simulate_device_probe


async def main() -> None:
    ids = ["RTR-101", "SW-102", "SRV-103"]
    start = perf_counter()
    sequential = [await simulate_device_probe(device_id) for device_id in ids]
    print(f"Sequential ({perf_counter() - start:.3f}s): {sequential}")

    start = perf_counter()
    concurrent = await asyncio.gather(*(simulate_device_probe(device_id) for device_id in ids))
    print(f"Concurrent ({perf_counter() - start:.3f}s): {concurrent}")


if __name__ == "__main__":
    asyncio.run(main())
