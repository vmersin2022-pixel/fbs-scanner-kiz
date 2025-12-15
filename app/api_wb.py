import httpx

BASE_URL = "https://marketplace-api.wildberries.ru"


async def get_orders_by_supply(token: str, supply_id: str):
    """
    Получить список заказов по поставке FBS.
    GET /api/v3/supplies/{supplyId}/orders
    """
    url = f"{BASE_URL}/api/v3/supplies/{supply_id}/orders"
    headers = {"Authorization": token}

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            # WB возвращает объект с полем "orders" или сразу список
            if isinstance(data, dict):
                return data.get("orders", [])
            return data
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP error get_orders_by_supply: {e.response.status_code} {e.response.text}")
        return []
    except Exception as e:
        print(f"❌ Ошибка get_orders_by_supply: {e}")
        return []


async def get_stickers_for_orders(token: str, order_ids: list[int]) -> dict[str, int]:
    """
    Получить карту barcode -> orderId для FBS‑заданий.
    POST /api/v3/orders/stickers
    """
    if not order_ids:
        return {}

    url = f"{BASE_URL}/api/v3/orders/stickers"
    headers = {"Authorization": token}

    barcode_map: dict[str, int] = {}
    chunk_size = 100  # максимум ID в одном запросе

    for i in range(0, len(order_ids), chunk_size):
        chunk = order_ids[i : i + chunk_size]
        payload = {
            "orders": chunk
        }
        params = {
            "type": "png",   # svg / zplv / zplh / png
            "width": 58,
            "height": 40,
        }

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, params=params, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                stickers = data.get("stickers", [])
                print("📦 Стикеры чанка:", stickers[:3])
                for item in stickers:
                    barcode = item.get("barcode")
                    oid = item.get("orderId")
                    if barcode and oid:
                        barcode_map[barcode] = oid
        except httpx.HTTPStatusError as e:
            print(f"❌ HTTP error get_stickers_for_orders: {e.response.status_code} {e.response.text}")
        except Exception as e:
            print(f"❌ Ошибка get_stickers_for_orders: {e}")

    print("ORDER IDS FOR STICKERS:", order_ids)
    print("BARCODE MAP (первые 10):", list(barcode_map.items())[:10])
    return barcode_map


async def bind_kiz_api(token: str, order_id: int, kiz_code: str) -> dict:
    """
    Привязать КИЗ (sgtin) к сборочному заданию.
    PUT /api/v3/orders/{orderId}/meta/sgtin
    """
    url = f"{BASE_URL}/api/v3/orders/{order_id}/meta/sgtin"
    headers = {"Authorization": token}
    payload = {"sgtins": [kiz_code]}

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.put(url, json=payload, headers=headers)

        if resp.status_code == 204:
            return {"success": f"✅ КИЗ {kiz_code} привязан к заказу {order_id}"}
        else:
            return {"error": f"❌ Ошибка при привязке КИЗ: {resp.status_code} - {resp.text}"}
    except Exception as e:
        return {"error": f"❌ Исключение bind_kiz_api: {e}"}


async def get_photo_by_nmid(token: str, nm_ids: list[int]) -> dict:
    """
    Получить данные карточек и фото по nmId (Content API).
    POST /content/v2/get/cards/list
    """
    if not nm_ids:
        return {}

    url = "https://content-api.wildberries.ru/content/v2/get/cards/list"
    headers = {
        "Authorization": token,
        "Content-Type": "application/json",
    }
    payload = {
        "settings": {
            "cursor": {"limit": len(nm_ids)},
            "filter": {
                "withPhoto": -1,
                "nmID": nm_ids,
            },
        }
    }

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP error get_photo_by_nmid: {e.response.status_code} {e.response.text}")
        return {}
    except Exception as e:
        print(f"❌ Ошибка get_photo_by_nmid: {e}")
        return {}
