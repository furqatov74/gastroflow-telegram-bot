"""Repository functions encapsulating all database reads and writes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import (
    CartItem,
    Category,
    Order,
    OrderItem,
    Product,
    Review,
    User,
)

DELIVERY_FEE_UZS = 15_000
FREE_DELIVERY_THRESHOLD_UZS = 120_000

ORDER_STATUS_LABELS: dict[str, str] = {
    "pending": "⏳ Kutilmoqda",
    "confirmed": "✅ Tasdiqlandi",
    "preparing": "👨‍🍳 Tayyorlanmoqda",
    "delivering": "🛵 Yetkazilmoqda",
    "completed": "🎉 Yetkazildi",
    "cancelled": "❌ Bekor qilindi",
}


def compute_delivery_fee(subtotal: int, delivery_type: str) -> int:
    """Calculate delivery fee strictly on the server."""
    if delivery_type == "pickup" or subtotal <= 0:
        return 0
    return 0 if subtotal >= FREE_DELIVERY_THRESHOLD_UZS else DELIVERY_FEE_UZS


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    full_name: str,
    username: str | None = None,
    is_admin_default: bool = False,
) -> User:
    """Fetch existing user by telegram_id or register a new one."""
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            telegram_id=telegram_id,
            full_name=full_name[:150] or "Mehmon",
            username=username,
            is_admin=is_admin_default,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    changed = False
    clean_name = (full_name or user.full_name)[:150]
    if clean_name and user.full_name != clean_name:
        user.full_name = clean_name
        changed = True
    if user.username != username:
        user.username = username
        changed = True
    if is_admin_default and not user.is_admin:
        user.is_admin = True
        changed = True
    if changed:
        await session.commit()
        await session.refresh(user)
    return user


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    """Return User matching telegram_id, or None."""
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def update_user_contact(
    session: AsyncSession,
    user_id: int,
    phone: str | None = None,
    address: str | None = None,
    is_vip: bool | None = None,
) -> User | None:
    """Update saved phone, address, or VIP status for a user."""
    user = await session.get(User, user_id)
    if user is None:
        return None
    if phone is not None:
        user.phone = phone[:32]
    if address is not None:
        user.address = address[:300]
    if is_vip is not None:
        user.is_vip = is_vip
    await session.commit()
    await session.refresh(user)
    return user


async def list_categories(session: AsyncSession, active_only: bool = True) -> list[Category]:
    """List menu categories ordered by sort_order."""
    stmt = select(Category).order_by(Category.sort_order.asc(), Category.id.asc())
    if active_only:
        stmt = stmt.where(Category.is_active.is_(True))
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def create_category(
    session: AsyncSession, name: str, emoji: str = "🍽", sort_order: int = 0
) -> Category:
    """Create a new menu category."""
    cat = Category(name=name.strip()[:100], emoji=emoji.strip()[:16] or "🍽", sort_order=sort_order)
    session.add(cat)
    await session.commit()
    await session.refresh(cat)
    return cat


async def list_products(
    session: AsyncSession,
    category_id: int | None = None,
    available_only: bool = True,
    search: str | None = None,
) -> list[Product]:
    """List products optionally filtered by category, availability, and search query."""
    stmt = (
        select(Product)
        .options(selectinload(Product.category))
        .order_by(Product.id.asc())
    )
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if available_only:
        stmt = stmt.where(Product.is_available.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Product.name.ilike(pattern) | Product.description.ilike(pattern))
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    """Fetch a single product with its category."""
    stmt = (
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.id == product_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def create_product(
    session: AsyncSession,
    category_id: int,
    name: str,
    description: str,
    price: int,
    stars_price: int | None = None,
    image_url: str | None = None,
    prep_minutes: int = 20,
) -> Product:
    """Insert a new product into the catalog."""
    computed_stars = stars_price if stars_price is not None else max(1, round(price / 2000))
    product = Product(
        category_id=category_id,
        name=name.strip()[:150],
        description=description.strip(),
        price=price,
        stars_price=computed_stars,
        image_url=image_url,
        prep_minutes=prep_minutes,
        is_available=True,
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product


async def toggle_product_availability(session: AsyncSession, product_id: int) -> Product | None:
    """Flip availability flag of a product."""
    product = await session.get(Product, product_id)
    if product is None:
        return None
    product.is_available = not product.is_available
    await session.commit()
    await session.refresh(product)
    return product


async def delete_product(session: AsyncSession, product_id: int) -> bool:
    """Delete a product by ID. Returns True if a row was deleted."""
    product = await session.get(Product, product_id)
    if product is None:
        return False
    await session.delete(product)
    await session.commit()
    return True


async def get_cart_items(session: AsyncSession, user_id: int) -> list[CartItem]:
    """Return user's cart items with loaded products."""
    stmt = (
        select(CartItem)
        .options(selectinload(CartItem.product))
        .where(CartItem.user_id == user_id)
        .order_by(CartItem.id.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def add_to_cart(
    session: AsyncSession, user_id: int, product_id: int, delta: int = 1
) -> CartItem | None:
    """Increment/decrement product quantity in cart, removing if <= 0."""
    product = await session.get(Product, product_id)
    if product is None or not product.is_available:
        return None

    stmt = select(CartItem).where(
        CartItem.user_id == user_id, CartItem.product_id == product_id
    )
    item = (await session.execute(stmt)).scalar_one_or_none()
    if item is None:
        if delta <= 0:
            return None
        item = CartItem(user_id=user_id, product_id=product_id, quantity=delta)
        session.add(item)
        await session.commit()
        await session.refresh(item)
        return item

    new_qty = item.quantity + delta
    if new_qty <= 0:
        await session.delete(item)
        await session.commit()
        return None

    item.quantity = min(new_qty, 99)
    await session.commit()
    await session.refresh(item)
    return item


async def set_cart_quantity(
    session: AsyncSession, user_id: int, product_id: int, quantity: int
) -> CartItem | None:
    """Set exact quantity for a product in cart (removes if quantity <= 0)."""
    stmt = select(CartItem).where(
        CartItem.user_id == user_id, CartItem.product_id == product_id
    )
    item = (await session.execute(stmt)).scalar_one_or_none()
    if quantity <= 0:
        if item is not None:
            await session.delete(item)
            await session.commit()
        return None

    product = await session.get(Product, product_id)
    if product is None or not product.is_available:
        return None

    if item is None:
        item = CartItem(user_id=user_id, product_id=product_id, quantity=min(quantity, 99))
        session.add(item)
    else:
        item.quantity = min(quantity, 99)
    await session.commit()
    await session.refresh(item)
    return item


async def clear_cart(session: AsyncSession, user_id: int) -> None:
    """Remove all items from a user's cart."""
    await session.execute(delete(CartItem).where(CartItem.user_id == user_id))
    await session.commit()


async def create_order_from_items(
    session: AsyncSession,
    user: User,
    items_input: list[tuple[int, int]],
    delivery_type: str,
    phone: str,
    address: str,
    payment_method: str,
    source: str = "webapp",
    notes: str | None = None,
) -> Order:
    """Create an order calculating all prices strictly from DB product records."""
    if not items_input:
        raise ValueError("Savat bo'sh")

    qty_by_product: dict[int, int] = {}
    for product_id, qty in items_input:
        if qty <= 0 or qty > 99:
            raise ValueError("Mahsulot soni 1 dan 99 gacha bo'lishi kerak")
        qty_by_product[product_id] = qty_by_product.get(product_id, 0) + qty

    result = await session.execute(
        select(Product).where(Product.id.in_(list(qty_by_product.keys())))
    )
    products = {p.id: p for p in result.scalars().all()}

    subtotal = 0
    order_items: list[OrderItem] = []
    for pid, qty in qty_by_product.items():
        product = products.get(pid)
        if product is None or not product.is_available:
            raise ValueError(f"Mahsulot (ID={pid}) mavjud emas")
        subtotal += product.price * qty
        order_items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=qty,
            )
        )

    delivery_fee = compute_delivery_fee(subtotal, delivery_type)
    total_amount = subtotal + delivery_fee

    order = Order(
        user_id=user.id,
        total_amount=total_amount,
        delivery_fee=delivery_fee,
        delivery_type=delivery_type,
        phone=phone[:32],
        address=address[:350],
        payment_method=payment_method,
        payment_status="unpaid",
        status="pending",
        source=source,
        notes=notes,
        items=order_items,
    )
    session.add(order)
    user.phone = phone[:32]
    if delivery_type == "delivery" and address:
        user.address = address[:300]

    await session.execute(delete(CartItem).where(CartItem.user_id == user.id))
    await session.commit()
    await session.refresh(order)
    return await get_order(session, order.id)


async def create_order_from_cart(
    session: AsyncSession,
    user: User,
    delivery_type: str,
    phone: str,
    address: str,
    payment_method: str,
    source: str = "bot",
    notes: str | None = None,
) -> Order:
    """Convert the user's persistent cart into a confirmed order."""
    cart_items = await get_cart_items(session, user.id)
    if not cart_items:
        raise ValueError("Savatingiz bo'sh")
    items_input = [(item.product_id, item.quantity) for item in cart_items]
    return await create_order_from_items(
        session=session,
        user=user,
        items_input=items_input,
        delivery_type=delivery_type,
        phone=phone,
        address=address,
        payment_method=payment_method,
        source=source,
        notes=notes,
    )


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    """Fetch order with items and user."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .where(Order.id == order_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_user_orders(
    session: AsyncSession, user_id: int, limit: int = 15
) -> list[Order]:
    """List orders belonging to a specific user, newest first."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user_id)
        .order_by(Order.id.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def list_recent_orders(session: AsyncSession, limit: int = 15) -> list[Order]:
    """List recent orders across all users for the admin panel."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .order_by(Order.id.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_order_status(
    session: AsyncSession, order_id: int, status: str
) -> Order | None:
    """Update order workflow status."""
    if status not in ORDER_STATUS_LABELS:
        raise ValueError(f"Noto'g'ri status: {status}")
    order = await get_order(session, order_id)
    if order is None:
        return None
    order.status = status
    await session.commit()
    await session.refresh(order)
    return order


async def mark_order_paid(
    session: AsyncSession, order_id: int, payment_status: str = "paid"
) -> Order | None:
    """Mark an order as paid after Telegram payment confirmation."""
    order = await get_order(session, order_id)
    if order is None:
        return None
    order.payment_status = payment_status
    if order.status == "pending":
        order.status = "confirmed"
    await session.commit()
    await session.refresh(order)
    return order


async def create_review(
    session: AsyncSession,
    user_id: int,
    rating: int,
    comment: str,
    order_id: int | None = None,
) -> Review:
    """Store a verified customer review."""
    review = Review(
        user_id=user_id,
        order_id=order_id,
        rating=max(1, min(5, rating)),
        comment=comment.strip(),
    )
    session.add(review)
    await session.commit()
    await session.refresh(review)
    return review


async def list_stale_pending_orders(
    session: AsyncSession, older_than_minutes: int = 15
) -> list[Order]:
    """Find pending orders older than threshold for APScheduler reminder."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=older_than_minutes)
    stmt = (
        select(Order)
        .options(selectinload(Order.user))
        .where(Order.status == "pending", Order.created_at <= cutoff)
        .order_by(Order.id.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def list_active_telegram_ids(session: AsyncSession) -> list[int]:
    """Return all active user Telegram IDs for broadcast."""
    stmt = select(User.telegram_id).where(User.is_active.is_(True))
    result = await session.execute(stmt)
    return [row[0] for row in result.all()]


async def get_admin_stats(session: AsyncSession) -> dict:
    """Aggregate dashboard statistics for admin panel & /api/admin/stats."""
    total_users = (await session.execute(select(func.count(User.id)))).scalar_one()
    total_products = (await session.execute(select(func.count(Product.id)))).scalar_one()
    total_orders = (await session.execute(select(func.count(Order.id)))).scalar_one()
    pending_orders = (
        await session.execute(
            select(func.count(Order.id)).where(Order.status == "pending")
        )
    ).scalar_one()
    total_revenue = (
        await session.execute(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                Order.status != "cancelled"
            )
        )
    ).scalar_one()
    avg_rating_raw = (
        await session.execute(select(func.avg(Review.rating)))
    ).scalar_one()
    reviews_count = (await session.execute(select(func.count(Review.id)))).scalar_one()

    top_stmt = (
        select(OrderItem.product_name, func.sum(OrderItem.quantity).label("qty"))
        .group_by(OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    )
    top_rows = (await session.execute(top_stmt)).all()

    return {
        "total_users": int(total_users or 0),
        "total_products": int(total_products or 0),
        "total_orders": int(total_orders or 0),
        "pending_orders": int(pending_orders or 0),
        "total_revenue": int(total_revenue or 0),
        "avg_rating": round(float(avg_rating_raw), 2) if avg_rating_raw else 0.0,
        "reviews_count": int(reviews_count or 0),
        "top_products": [{"name": r[0], "qty": int(r[1])} for r in top_rows],
    }
