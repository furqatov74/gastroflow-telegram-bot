"""FastAPI REST endpoints powering the Telegram Mini App."""

from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import (
    CartItemIn,
    CartItemOut,
    CartOut,
    CategoryOut,
    CreateOrderRequest,
    MenuResponse,
    OrderItemOut,
    OrderOut,
    ProductOut,
)
from app.api.security import get_verified_admin, get_verified_user
from app.config import settings
from app.db.models import Order, User
from app.db.repositories import (
    DELIVERY_FEE_UZS,
    FREE_DELIVERY_THRESHOLD_UZS,
    ORDER_STATUS_LABELS,
    compute_delivery_fee,
    create_order_from_items,
    get_admin_stats,
    get_cart_items,
    list_categories,
    list_products,
    list_user_orders,
    set_cart_quantity,
)
from app.db.session import get_session
from app.services.external_api import fetch_currency_rates, fetch_delivery_weather

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["MiniApp API"])


def _serialize_order(order: Order) -> OrderOut:
    """Convert ORM Order into Pydantic OrderOut."""
    return OrderOut(
        id=order.id,
        total_amount=order.total_amount,
        delivery_fee=order.delivery_fee,
        delivery_type=order.delivery_type,
        phone=order.phone,
        address=order.address,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        status=order.status,
        status_label=ORDER_STATUS_LABELS.get(order.status, order.status),
        source=order.source,
        notes=order.notes,
        created_at=order.created_at,
        items=[
            OrderItemOut(
                product_id=item.product_id,
                product_name=item.product_name,
                unit_price=item.unit_price,
                quantity=item.quantity,
            )
            for item in order.items
        ],
    )


def _serialize_cart(cart_items: list) -> CartOut:
    """Compute cart totals strictly on the server."""
    serialized: list[CartItemOut] = []
    subtotal = 0
    for ci in cart_items:
        line_total = ci.product.price * ci.quantity
        subtotal += line_total
        serialized.append(
            CartItemOut(
                product_id=ci.product_id,
                name=ci.product.name,
                unit_price=ci.product.price,
                quantity=ci.quantity,
                line_total=line_total,
                image_url=ci.product.image_url,
            )
        )
    delivery_fee = compute_delivery_fee(subtotal, "delivery")
    return CartOut(
        items=serialized,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total_delivery=subtotal + delivery_fee,
    )


async def _notify_new_order(request: Request, order: Order, user: User) -> None:
    """Notify customer and admins on Telegram when a Mini App order is created."""
    bot = getattr(request.app.state, "bot", None)
    if bot is None:
        return

    items_text = "\n".join(
        f"• {it.product_name} × {it.quantity} = {it.unit_price * it.quantity:,} so'm"
        for it in order.items
    )
    customer_msg = (
        f"🎉 <b>Mini App orqali buyurtma #{order.id} qabul qilindi!</b>\n\n"
        f"{items_text}\n"
        f"🚚 Yetkazish: {order.delivery_fee:,} so'm\n"
        f"💰 <b>Jami: {order.total_amount:,} so'm</b>\n"
        f"📍 Manzil: {order.address}\n"
        f"📞 Telefon: {order.phone}"
    )
    try:
        await bot.send_message(user.telegram_id, customer_msg)
    except Exception as exc:
        logger.warning("Foydalanuvchiga Mini App xabari ketmadi: %s", exc)

    admin_msg = (
        f"🆕 <b>Yangi Mini App buyurtma #{order.id}</b>\n"
        f"👤 {user.full_name} (@{user.username or 'yoq'})\n"
        f"📞 {order.phone}\n"
        f"📍 {order.address}\n\n"
        f"{items_text}\n"
        f"💰 <b>Jami: {order.total_amount:,} so'm</b>"
    )
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, admin_msg)
        except Exception as exc:
            logger.warning("Adminga xabar ketmadi: %s", exc)


@router.get("/health")
async def health_check(session: AsyncSession = Depends(get_session)) -> dict:
    """Verify FastAPI and database availability."""
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "service": "GastroFlow API", "database": "connected"}


@router.get("/menu", response_model=MenuResponse)
async def get_menu(
    category_id: int | None = None,
    q: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> MenuResponse:
    """Return active categories, available dishes, and live external API context."""
    categories = await list_categories(session, active_only=True)
    products = await list_products(
        session, category_id=category_id, available_only=True, search=q
    )
    currency = await fetch_currency_rates()
    weather = await fetch_delivery_weather()

    return MenuResponse(
        categories=[CategoryOut.model_validate(c) for c in categories],
        products=[
            ProductOut(
                id=p.id,
                category_id=p.category_id,
                category_name=p.category.name if p.category else "",
                name=p.name,
                description=p.description,
                price=p.price,
                stars_price=p.stars_price,
                image_url=p.image_url,
                prep_minutes=p.prep_minutes,
                is_available=p.is_available,
            )
            for p in products
        ],
        currency=currency,
        weather=weather,
        delivery_fee_uzs=DELIVERY_FEE_UZS,
        free_delivery_threshold_uzs=FREE_DELIVERY_THRESHOLD_UZS,
    )


@router.get("/cart", response_model=CartOut)
async def read_cart(
    user: User = Depends(get_verified_user),
    session: AsyncSession = Depends(get_session),
) -> CartOut:
    """Return verified user's server-stored cart."""
    items = await get_cart_items(session, user.id)
    return _serialize_cart(items)


@router.post("/cart", response_model=CartOut)
async def update_cart(
    payload: CartItemIn,
    user: User = Depends(get_verified_user),
    session: AsyncSession = Depends(get_session),
) -> CartOut:
    """Set quantity for a dish in the verified user's cart."""
    await set_cart_quantity(session, user.id, payload.product_id, payload.quantity)
    items = await get_cart_items(session, user.id)
    return _serialize_cart(items)


@router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: CreateOrderRequest,
    request: Request,
    user: User = Depends(get_verified_user),
    session: AsyncSession = Depends(get_session),
) -> OrderOut:
    """Create an order from Mini App items, computing total_amount strictly on server."""
    items_input = [(item.product_id, item.quantity) for item in payload.items]
    try:
        order = await create_order_from_items(
            session=session,
            user=user,
            items_input=items_input,
            delivery_type=payload.delivery_type,
            phone=payload.phone.strip(),
            address=payload.address.strip(),
            payment_method=payload.payment_method,
            source="webapp",
            notes=payload.notes.strip() if payload.notes else None,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    await _notify_new_order(request, order, user)
    return _serialize_order(order)


@router.get("/orders/my", response_model=list[OrderOut])
async def my_orders(
    user: User = Depends(get_verified_user),
    session: AsyncSession = Depends(get_session),
) -> list[OrderOut]:
    """Return recent orders for the verified Telegram user."""
    orders = await list_user_orders(session, user.id, limit=20)
    return [_serialize_order(o) for o in orders]


@router.get("/admin/stats")
async def admin_stats(
    _admin: User = Depends(get_verified_admin),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Protected admin analytics endpoint."""
    return await get_admin_stats(session)
