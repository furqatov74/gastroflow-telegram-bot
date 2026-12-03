# 🍽 GastroFlow — Telegram Restoran Buyurtma Boti & Mini App

**GastroFlow** — kafe va restoranlar uchun buyurtmalarni avtomatlashtirish, savat boshqaruvi, **Telegram Mini App (Web App)**, **Telegram Stars / Click / Payme** to'lovlari va **Administrator paneli**ni o'z ichiga olgan to'liq full-stack Telegram ekotizimi.

🌐 **Jonli Mini App (Netlify):** https://candid-piroshki-acbf48.netlify.app/

---

## 🎯 Muammo va Yechim

**Muammo:** Kafe va restoranlarda buyurtmalar telefon orqali qo'lda qabul qilinadi — natijada manzil/raqamda xatolar ko'p, menyu yangilanishi qiyin va mijozlar buyurtma holatini ko'ra olmaydi.

**Yechim:**
- **Telegram Bot (`aiogram 3`)** orqali 8 ta funksional bo'lim, Reply + Inline tugmalar va validatsiyali FSM buyurtma olish.
- **Telegram Mini App (`FastAPI` + zamonaviy HTML/CSS/JS)** — vizual katalog, jonli qidiruv, valyuta almashtirish va `initData` HMAC-SHA256 xavfsizligi.
- **PostgreSQL (`SQLAlchemy 2.0 async` + `asyncpg` + `Alembic`)** — 7 ta o'zaro bog'langan jadval va server tomonda qat'iy narx hisoblash.
- **Tashqi API integratsiyasi** — `CBU.uz` (jonli USD/EUR kursi) va `Open-Meteo` (ob-havo asosida yetkazish vaqti).

---

## ✅ Yakuniy Loyiha Talablarining Bajarilishi

| # | Talab | Amalga oshirilishi |
|---|-------|-------------------|
| 1 | Kamida 6 ta bo'lim, Reply & Inline tugmalar | 8 ta bo'lim (`Menyu`, `Savat`, `Buyurtmalarim`, `Mini App`, `Valyuta & Yetkazish`, `Profil & Sharh`, `VIP (Stars)`, `Yordam`, + `Admin Panel`) |
| 2 | Ko'p bosqichli FSM (validatsiya + `/cancel`) | `CheckoutFSM`, `FeedbackFSM`, `AdminProductFSM`, `BroadcastFSM` — har bir bosqichda noto'g'ri format (matn o'rniga rasm / rasm o'rniga matn) va `/cancel` qo'llab-quvvatlanadi |
| 3 | PostgreSQL bazasi, ≥3 bog'langan jadval (FK) | 7 ta jadval: `users`, `categories`, `products`, `cart_items`, `orders`, `order_items`, `reviews` (`alembic` migratsiyalari bilan) |
| 4 | Admin panel | `/admin` (himoyalangan `IsAdmin` filtri): statistika, ommaviy xabar, taom qo'shish/o'chirish/toggle, buyurtma statusini yangilash |
| 5 | FastAPI backendli Web App + `initData` tekshiruvi | `app/api/security.py` (`check_init_data` HMAC-SHA256), `/api/cart`, `/api/orders`, `/api/orders/my`, `/api/admin/stats`; narxlar faqat serverda PostgreSQL'dan hisoblanadi |
| 6 | Tashqi API va to'lov integratsiyasi | `CBU.uz` valyuta API, `Open-Meteo` ob-havo API (`try/except` + cache), `Telegram Stars (XTR)` & `Click/Payme` invoice |
| 7 | Serverda 24/7 ishlash (Docker / systemd + HTTPS) | `Dockerfile`, `docker-compose.yml`, `deploy/gastroflow.service`, `deploy/nginx.conf`, Telegram Webhook + Polling |
| 8 | GitHub + README + `.env` siz | `.gitignore` `.env` ni bloklaydi, `.env.example` to'liq berilgan, `pytest` testlari bilan |

---

## 🏗 Loyiha Tuzilmasi

```text
├── app/
│   ├── main.py                 # Yagona kirish nuqtasi: FastAPI + aiogram (Webhook/Polling) + APScheduler
│   ├── config.py               # .env sozlamalarini yuklash (python-dotenv)
│   ├── db/
│   │   ├── models.py           # 7 ta SQLAlchemy 2.0 async model (Foreign Key)
│   │   ├── session.py          # AsyncEngine va async_sessionmaker
│   │   ├── repositories.py     # Barcha CRUD va server-side narx hisoblash mantiqi
│   │   └── seed.py             # Demo uchun 4 kategoriya va 12 ta tayyor taom
│   ├── bot/
│   │   ├── setup.py            # Dispatcher, middleware va routerlarni ulash
│   │   ├── filters/admin.py    # IsAdmin xavfsizlik filtri
│   │   ├── middlewares/db.py   # Har bir update uchun DB sessiya va user registratsiya
│   │   ├── states/forms.py     # FSM holatlari
│   │   ├── keyboards/          # Reply va Inline tugmalar
│   │   └── handlers/           # common, catalog, checkout, orders, external, profile, payments, admin
│   ├── api/
│   │   ├── security.py         # Telegram WebApp initData HMAC-SHA256 tekshiruvi
│   │   ├── schemas.py          # Pydantic v2 sxemalar
│   │   └── routes.py           # /api/health, /api/menu, /api/cart, /api/orders, /api/admin/stats
│   └── services/
│       ├── external_api.py     # CBU.uz & Open-Meteo async klientlari (try/except + TTL kesh)
│       └── scheduler.py        # APScheduler eslatmalari va kunlik admin hisobot
├── webapp/                     # Telegram Mini App (FastAPI /webapp va Netlify uchun tayyor)
├── alembic/                    # PostgreSQL migratsiyalari
├── deploy/                     # systemd unit va Nginx HTTPS konfiguratsiyasi
├── docs/schema.dbml            # dbdiagram.io uchun DB sxema
├── tests/                      # pytest avtomatik testlari
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 🗄 Ma'lumotlar Bazasi Sxemasi

```mermaid
erDiagram
    users ||--o{ cart_items : has
    users ||--o{ orders : places
    users ||--o{ reviews : writes
    categories ||--o{ products : contains
    products ||--o{ cart_items : in_cart
    products ||--o{ order_items : ordered_in
    orders ||--o{ order_items : includes
    orders ||--o{ reviews : reviewed_by
```

---

## 🚀 Ishga Tushirish

### 1. Lokal muhitda ishga tushirish
```bash
git clone https://github.com/furqatov74/gastroflow-telegram-bot.git
cd gastroflow-telegram-bot
cp .env.example .env
# .env fayliga BOT_TOKEN va ADMIN_IDS ni yozing

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Ishga tushirish (FastAPI + Mini App + Bot polling)
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Docker Compose (PostgreSQL + FastAPI + Bot) — 24/7 Production
```bash
cp .env.example .env
docker compose up -d --build
```

### 3. systemd + Nginx (HTTPS bilan)
1. Loyihani `/opt/gastroflow` ga joylang.
2. `deploy/gastroflow.service` ni `/etc/systemd/system/` ga nusxalang va `systemctl enable --now gastroflow` bajaring.
3. `deploy/nginx.conf` orqali Certbot SSL sertifikati bilan HTTPS ni yoqing.

---

## 🧪 Testlarni Ishga Tushirish
```bash
pytest -v
```
