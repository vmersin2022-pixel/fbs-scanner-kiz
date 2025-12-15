from app.cache import orders_cache
from app.api_wb import bind_kiz_api


async def bind_kiz(token: str, kiz: str) -> dict:
    """Главная функция привязки КИЗ к текущему заказу."""
    current_order = orders_cache.get("current")
    if not current_order:
        return {"error": "❌ Сначала просканируй QR стикера заказа!"}

    order_id = current_order["id"]
    return await bind_kiz_api(token, order_id, kiz)
