from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api_wb import (
    get_orders_by_supply,
    get_stickers_for_orders,
    get_photo_by_nmid,
)
from app.services import bind_kiz
from app.cache import orders_cache
from app.ui_web import render_order_info

app = FastAPI()

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "token": "", "supply_id": "", "confirm_count": 0},
    )

@app.post("/start")
async def start(
    request: Request,
    token: str = Form(...),
    supply_id: str = Form(...),
):
    """Загрузка заказов поставки."""
    print(f"🔄 Загрузка заказов для поставки {supply_id}")

    orders = await get_orders_by_supply(token, supply_id)
    print("RAW ORDERS SAMPLE:", orders[:3])

    # Пока считаем все заказы "на сборке"
    confirm_orders = orders
    confirm_count = len(confirm_orders)

    print(f"✅ Найдено заказов на сборке: {confirm_count}")

    # Кэшируем заказы и служебные данные
    orders_cache.clear()
    orders_cache["orders"] = {o["id"]: o for o in confirm_orders}
    orders_cache["token"] = token
    orders_cache["supply_id"] = supply_id

    # Загружаем стикеры и строим barcode_map
    order_ids = [o["id"] for o in confirm_orders]
    barcode_map = await get_stickers_for_orders(token, order_ids)
    orders_cache["barcode_map"] = barcode_map

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "token": token,
            "supply_id": supply_id,
            "confirm_count": confirm_count,
        },
    )

@app.post("/scan")
async def scan_input(
    request: Request,
    input_value: str = Form(...),
    token: str = Form(...),
    supply_id: str = Form(...),
):
    """Обработка скана QR или КИЗ."""
    scanned_code = input_value.strip()
    print(f"📱 Скан: {scanned_code} (repr={repr(scanned_code)})")

    barcode_map = orders_cache.get("barcode_map", {})
    orders_by_id = orders_cache.get("orders", {})

    print("🔍 barcodes в карте (первые 10):", list(barcode_map.keys())[:10])

    # 1. Поиск по barcode (QR стикер WB)
    order_id = barcode_map.get(scanned_code)
    if order_id:
        order = orders_by_id.get(order_id)
        if order:
            orders_cache["current"] = order
            orders_cache["waiting_for_kiz"] = True

            # Артикул продавца ИЗ КОРНЯ заказа
            seller_article = order.get("article", "")
            nm_id = order.get("nmId")  # ← nm_id ОПРЕДЕЛЯЕТСЯ ЗДЕСЬ

            # Фото (пока без await)
            photo_url = None
            # TODO: добавить фото после стабилизации

            order_info = {
                "article": seller_article,
                "nmId": nm_id,
                "barcode": scanned_code,
                "photo": photo_url,
                "success": f"✅ Заказ {order_id} готов к КИЗ",
            }

            return render_order_info(
                request,
                order_info,
                orders_cache["token"],
                orders_cache["supply_id"],
                len(orders_by_id),
            )

    # 2. Если ждём КИЗ — привязываем его
    if orders_cache.get("waiting_for_kiz"):
        result = await bind_kiz(orders_cache["token"], scanned_code)
        orders_cache["current"] = None
        orders_cache["waiting_for_kiz"] = False

        return render_order_info(
            request,
            result,
            orders_cache["token"],
            orders_cache["supply_id"],
            len(orders_by_id),
        )

    # 3. Если ни заказ, ни КИЗ не подошли
    return render_order_info(
        request,
        {
            "error": f"❌ Код {scanned_code} не найден среди barcode WB. Сначала отсканируй QR стикера WB"
        },
        token,
        supply_id,
        len(orders_by_id),
    )



if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)