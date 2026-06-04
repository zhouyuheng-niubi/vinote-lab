import asyncio
from backend.services.search_providers.manager import SearchProviderManager

async def main():
    manager = SearchProviderManager(["local", "anp"])
    res = await manager.execute_search("Python编程", platform="bilibili")
    print(res)

asyncio.run(main())
