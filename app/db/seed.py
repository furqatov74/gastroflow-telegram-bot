"""Seed initial categories and 12 dishes so the catalog is ready for demo."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Category, Product

SEED_CATEGORIES = [
    {"name": "Milliy taomlar", "emoji": "🍛", "sort_order": 1},
    {"name": "Fast Food & Burger", "emoji": "🍔", "sort_order": 2},
    {"name": "Ichimliklar", "emoji": "🥤", "sort_order": 3},
    {"name": "Shirinliklar", "emoji": "🍰", "sort_order": 4},
]

SEED_PRODUCTS = [
    {
        "category": "Milliy taomlar",
        "name": "Toshkentcha To'y Oshi",
        "description": "Devzira guruch, yumshoq mol go'shti, sariq sabzi, no'xat va mayiz bilan an'anaviy palov.",
        "price": 48_000,
        "stars_price": 24,
        "prep_minutes": 20,
        "image_url": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Milliy taomlar",
        "name": "Qo'zi Go'shtli Qozon Kabob",
        "description": "Ko'mada qovurilgan yumshoq qo'zichoq qovurg'asi va qarsildoq kartoshka.",
        "price": 68_000,
        "stars_price": 34,
        "prep_minutes": 25,
        "image_url": "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Milliy taomlar",
        "name": "Samarqandcha Manti (5 dona)",
        "description": "Qo'lda yoyilgan yupqa xamir, maydalangan go'sht va piyoz bilan bug'da pishirilgan.",
        "price": 38_000,
        "stars_price": 19,
        "prep_minutes": 22,
        "image_url": "https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Fast Food & Burger",
        "name": "Gastro Smash Double Burger",
        "description": "Ikki qavatli Black Angus kotlet, cheddar pishloq, karamelizatsiyalangan piyoz va maxsus sous.",
        "price": 54_000,
        "stars_price": 27,
        "prep_minutes": 15,
        "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Fast Food & Burger",
        "name": "Pepperoni Wood-Fired Pizza",
        "description": "32 sm yupqa italyan xamiri, mozzarella pishlog'i va dudlangan pepperoni kolbasa.",
        "price": 76_000,
        "stars_price": 38,
        "prep_minutes": 20,
        "image_url": "https://images.unsplash.com/photo-1628840042765-356cda07504e?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Fast Food & Burger",
        "name": "Tovuqli Sezar Lavash",
        "description": "Grilda pishirilgan tovuq filesi, aysberg salati, parmezan va Sezar sousi bilan.",
        "price": 36_000,
        "stars_price": 18,
        "prep_minutes": 12,
        "image_url": "https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Fast Food & Burger",
        "name": "Trüfelli Kartoshka Fri",
        "description": "Qarsildoq belgiya kartoshkasi, parmezan qirindisi va sarimsoqli sous.",
        "price": 24_000,
        "stars_price": 12,
        "prep_minutes": 10,
        "image_url": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Ichimliklar",
        "name": "Mango-Marakuyya Limonad (0.5L)",
        "description": "Tabiiy mango pyuresi, marakuyya, yalpiz va muzdek gazlangan suv.",
        "price": 22_000,
        "stars_price": 11,
        "prep_minutes": 5,
        "image_url": "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Ichimliklar",
        "name": "Ice Caramel Latte",
        "description": "Yangi qovurilgan arabika espresso, sovuq sut va tuzlangan karamel siropi.",
        "price": 28_000,
        "stars_price": 14,
        "prep_minutes": 5,
        "image_url": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Ichimliklar",
        "name": "Mevali Choy (Limon & Zanjabil)",
        "description": "Immunitetni ko'taruvchi issiq choy: yangi limon, zanjabil, asal va yalpiz.",
        "price": 20_000,
        "stars_price": 10,
        "prep_minutes": 7,
        "image_url": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Shirinliklar",
        "name": "San Sebastian Cheesecake",
        "description": "Kuygan karamel qobiqli yumshoq krem-pishloqli ispan chizkeyki, belgiya shokoladi bilan.",
        "price": 42_000,
        "stars_price": 21,
        "prep_minutes": 5,
        "image_url": "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?auto=format&fit=crop&w=800&q=80",
    },
    {
        "category": "Shirinliklar",
        "name": "Pistali Medovik",
        "description": "Asalli yupqa korjlar, qaymoqli krem va maydalangan xandon pista.",
        "price": 35_000,
        "stars_price": 17,
        "prep_minutes": 5,
        "image_url": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80",
    },
]


async def seed_initial_data(session: AsyncSession) -> bool:
    """Populate initial categories and 12 dishes if the catalog is empty."""
    existing_count = (await session.execute(select(func.count(Product.id)))).scalar_one()
    if existing_count > 0:
        return False

    cat_map: dict[str, Category] = {}
    existing_cats = (await session.execute(select(Category))).scalars().all()
    for c in existing_cats:
        cat_map[c.name] = c

    for c_data in SEED_CATEGORIES:
        if c_data["name"] not in cat_map:
            cat = Category(**c_data)
            session.add(cat)
            await session.flush()
            cat_map[cat.name] = cat

    for p_data in SEED_PRODUCTS:
        cat = cat_map[p_data["category"]]
        session.add(
            Product(
                category_id=cat.id,
                name=p_data["name"],
                description=p_data["description"],
                price=p_data["price"],
                stars_price=p_data["stars_price"],
                prep_minutes=p_data["prep_minutes"],
                image_url=p_data["image_url"],
                is_available=True,
            )
        )

    await session.commit()
    return True
