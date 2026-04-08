import asyncio
from config import OZON_SHOPS
from shops.ozon import build_ozon_clients

async def test_ozon():
    clients = build_ozon_clients(OZON_SHOPS)
    if not clients:
        print("No Ozon clients configured (check API keys in .env)")
        return

    for shop_id, client in clients.items():
        print(f"Testing {client.shop_name}...")
        stock = await client.get_stock_levels()
        if stock is not None:
            print(f"✅ {client.shop_name}: Found {len(stock)} products")
            if stock:
                print(f"  Sample: {stock[0]}")
        else:
            print(f"❌ {client.shop_name}: API call failed (check credentials)")

if __name__ == "__main__":
    asyncio.run(test_ozon())