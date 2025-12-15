from fastapi import Request
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="app/templates")


def render_order_info(
    request: Request,
    order_data: dict,
    token: str,
    supply_id: str,
    confirm_count: int = 0,
):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "token": token,
            "supply_id": supply_id,
            "confirm_count": confirm_count,
            "order_info": order_data,
        },
    )
