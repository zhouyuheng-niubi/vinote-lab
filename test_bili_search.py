import asyncio
from backend.services.search_providers.local_provider import LocalSearchProvider

async def main():
    provider = LocalSearchProvider()
    await provider.initialize()
    res = await provider.search("Python编程", max_results=5)
    print("Success:", res.get("success"))
    print("Count:", res.get("count"))
    for item in res.get("results", []):
        print(item)

asyncio.run(main())
