(function () {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) { tg.ready(); tg.expand(); }
  const urlParams = new URLSearchParams(window.location.search);
  const configuredBase = urlParams.get("api") || (window.GASTROFLOW_CONFIG && window.GASTROFLOW_CONFIG.API_BASE) || "";
  const API_BASE = configuredBase.replace(/\/$/, "");
  const DEMO_CATEGORIES = [
    { id: 1, name: "Milliy taomlar", emoji: "🍛" },
    { id: 2, name: "Fast Food & Burger", emoji: "🍔" },
    { id: 3, name: "Ichimliklar", emoji: "🥤" },
    { id: 4, name: "Shirinliklar", emoji: "🍰" },
  ];
  const DEMO_PRODUCTS = [
    { id: 1, category_id: 1, name: "Toshkentcha To'y Oshi", description: "Devzira guruch, yumshoq mol go'shti, sariq sabzi va no'xat bilan.", price: 48000, prep_minutes: 20, image_url: "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=80" },
    { id: 2, category_id: 1, name: "Qo'zi Go'shtli Qozon Kabob", description: "Ko'mada qovurilgan qo'zichoq qovurg'asi va qarsildoq kartoshka.", price: 68000, prep_minutes: 25, image_url: "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80" },
    { id: 3, category_id: 1, name: "Samarqandcha Manti (5 dona)", description: "Qo'lda yoyilgan yupqa xamir, maydalangan go'sht va piyoz bilan.", price: 38000, prep_minutes: 22, image_url: "https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?auto=format&fit=crop&w=800&q=80" },
    { id: 4, category_id: 2, name: "Gastro Smash Double Burger", description: "Ikki qavatli Black Angus kotlet, cheddar va maxsus sous.", price: 54000, prep_minutes: 15, image_url: "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80" },
    { id: 5, category_id: 2, name: "Pepperoni Wood-Fired Pizza", description: "32 sm yupqa italyan xamiri, mozzarella va pepperoni.", price: 76000, prep_minutes: 20, image_url: "https://images.unsplash.com/photo-1628840042765-356cda07504e?auto=format&fit=crop&w=800&q=80" },
    { id: 6, category_id: 2, name: "Tovuqli Sezar Lavash", description: "Gril tovuq filesi, aysberg, parmezan va Sezar sousi.", price: 36000, prep_minutes: 12, image_url: "https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=800&q=80" },
    { id: 7, category_id: 2, name: "Trüfelli Kartoshka Fri", description: "Qarsildoq belgiya kartoshkasi va sarimsoqli sous.", price: 24000, prep_minutes: 10, image_url: "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=800&q=80" },
    { id: 8, category_id: 3, name: "Mango-Marakuyya Limonad", description: "Tabiiy mango pyuresi, marakuyya va yalpiz.", price: 22000, prep_minutes: 5, image_url: "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=800&q=80" },
    { id: 9, category_id: 3, name: "Ice Caramel Latte", description: "Arabika espresso, sovuq sut va karamel siropi.", price: 28000, prep_minutes: 5, image_url: "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=800&q=80" },
    { id: 10, category_id: 3, name: "Mevali Choy (Limon & Zanjabil)", description: "Issiq choy: limon, zanjabil, asal va yalpiz.", price: 20000, prep_minutes: 7, image_url: "https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=800&q=80" },
    { id: 11, category_id: 4, name: "San Sebastian Cheesecake", description: "Yumshoq ispan chizkeyki, belgiya shokoladi bilan.", price: 42000, prep_minutes: 5, image_url: "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?auto=format&fit=crop&w=800&q=80" },
    { id: 12, category_id: 4, name: "Pistali Medovik", description: "Asalli korjlar, qaymoqli krem va xandon pista.", price: 35000, prep_minutes: 5, image_url: "https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80" },
  ];
  const state = {
    categories: [], products: [], activeCategoryId: null, searchQuery: "",
    cart: {}, deliveryType: "delivery", currencyMode: "UZS", usdRate: 12850,
    deliveryFeeUzs: 15000, freeThresholdUzs: 120000, demoMode: false,
    localOrders: JSON.parse(localStorage.getItem("gf_demo_orders") || "[]"),
  };
  const els = {
    userGreeting: document.getElementById("userGreeting"),
    currencyToggle: document.getElementById("currencyToggle"),
    weatherChip: document.getElementById("weatherChip"),
    rateChip: document.getElementById("rateChip"),
    searchInput: document.getElementById("searchInput"),
    categoryBar: document.getElementById("categoryBar"),
    productsGrid: document.getElementById("productsGrid"),
    modeBanner: document.getElementById("modeBanner"),
    cartBar: document.getElementById("cartBar"),
    cartCountBadge: document.getElementById("cartCountBadge"),
    cartBarTotal: document.getElementById("cartBarTotal"),
    openCartBtn: document.getElementById("openCartBtn"),
    checkoutModal: document.getElementById("checkoutModal"),
    closeModalBtn: document.getElementById("closeModalBtn"),
    modalCartItems: document.getElementById("modalCartItems"),
    priceBreakdown: document.getElementById("priceBreakdown"),
    checkoutForm: document.getElementById("checkoutForm"),
    phoneInput: document.getElementById("phoneInput"),
    addressInput: document.getElementById("addressInput"),
    addressFieldWrap: document.getElementById("addressFieldWrap"),
    paymentSelect: document.getElementById("paymentSelect"),
    notesInput: document.getElementById("notesInput"),
    menuView: document.getElementById("menuView"),
    ordersView: document.getElementById("ordersView"),
    ordersList: document.getElementById("ordersList"),
    toast: document.getElementById("toast"),
  };
  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.remove("hidden");
    setTimeout(() => els.toast.classList.add("hidden"), 3000);
  }
  function formatMoney(uzsAmount) {
    if (state.currencyMode === "USD") return "$" + (uzsAmount / state.usdRate).toFixed(2);
    return uzsAmount.toLocaleString("en-US") + " so'm";
  }
  function getInitData() { return tg && tg.initData ? tg.initData : ""; }
  function getHeaders() {
    const headers = { "Content-Type": "application/json" };
    const initData = getInitData();
    if (initData) headers["X-Telegram-Init-Data"] = initData;
    return headers;
  }
  async function loadExternalPreviewWidgets() {
    try {
      const wRes = await fetch("https://api.open-meteo.com/v1/forecast?latitude=41.2995&longitude=69.2401&current_weather=true");
      if (wRes.ok) {
        const w = await wRes.json();
        const t = w.current_weather ? Math.round(w.current_weather.temperature) : 18;
        els.weatherChip.textContent = `🌤 Toshkent (${t}°C) • ~30–45 daq`;
      }
    } catch (_) {}
    try {
      const cRes = await fetch("https://cbu.uz/uz/arkhiv-kursov-valyut/json/");
      if (cRes.ok) {
        const list = await cRes.json();
        const usd = list.find((i) => i.Ccy === "USD");
        if (usd) {
          state.usdRate = parseFloat(usd.Rate);
          els.rateChip.textContent = `💵 1 USD = ${Math.round(state.usdRate).toLocaleString("en-US")} so'm`;
        }
      }
    } catch (_) {}
  }
  async function loadMenu() {
    if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
      els.userGreeting.textContent = `Xush kelibsiz, ${tg.initDataUnsafe.user.first_name}!`;
    }
    try {
      const res = await fetch(`${API_BASE}/api/menu`);
      if (!res.ok) throw new Error("Backend javob bermadi");
      const data = await res.json();
      state.categories = data.categories;
      state.products = data.products;
      state.deliveryFeeUzs = data.delivery_fee_uzs || 15000;
      state.freeThresholdUzs = data.free_delivery_threshold_uzs || 120000;
      if (data.currency && data.currency.usd) {
        state.usdRate = data.currency.usd;
        els.rateChip.textContent = `💵 1 USD = ${Math.round(state.usdRate).toLocaleString("en-US")} so'm`;
      }
      if (data.weather) {
        els.weatherChip.textContent = `${data.weather.condition} (${data.weather.temperature}°C) • ~${data.weather.eta_min}–${data.weather.eta_max} daq`;
      }
      state.demoMode = false;
      els.modeBanner.classList.add("hidden");
    } catch (_) {
      state.categories = DEMO_CATEGORIES;
      state.products = DEMO_PRODUCTS;
      state.demoMode = true;
      els.modeBanner.textContent = "🌐 Netlify Static / Demo rejim: Katalog va jonli valyuta/ob-havo ishlayapti. Real buyurtma uchun ?api=https://backend-url ulang.";
      els.modeBanner.classList.remove("hidden");
      loadExternalPreviewWidgets();
    }
    if (getInitData() && !state.demoMode) {
      try {
        const cartRes = await fetch(`${API_BASE}/api/cart`, { headers: getHeaders() });
        if (cartRes.ok) {
          const cartData = await cartRes.json();
          cartData.items.forEach((it) => { state.cart[it.product_id] = it.quantity; });
        }
      } catch (_) {}
    }
    renderCategories();
    renderProducts();
    renderCartBar();
  }
  function renderCategories() {
    const chips = [
      `<button class="cat-chip ${state.activeCategoryId === null ? "active" : ""}" data-cat="all">✨ Barchasi</button>`,
      ...state.categories.map((c) => `<button class="cat-chip ${state.activeCategoryId === c.id ? "active" : ""}" data-cat="${c.id}">${c.emoji} ${c.name}</button>`),
    ];
    els.categoryBar.innerHTML = chips.join("");
  }
  function renderProducts() {
    const q = state.searchQuery.trim().toLowerCase();
    const filtered = state.products.filter((p) => {
      const catOk = state.activeCategoryId === null || p.category_id === state.activeCategoryId;
      const searchOk = !q || p.name.toLowerCase().includes(q) || (p.description && p.description.toLowerCase().includes(q));
      return catOk && searchOk;
    });
    if (!filtered.length) {
      els.productsGrid.innerHTML = `<p style="color:var(--muted);grid-column:1/-1;text-align:center;padding:28px 0;">Hech qanday taom topilmadi.</p>`;
      return;
    }
    els.productsGrid.innerHTML = filtered.map((p) => {
      const qty = state.cart[p.id] || 0;
      const imgSrc = p.image_url || "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80";
      const actionHtml = qty > 0
        ? `<div class="qty-stepper"><button data-dec="${p.id}">−</button><span>${qty}</span><button data-inc="${p.id}">+</button></div>`
        : `<button class="btn-add" data-inc="${p.id}">+ Qo'shish</button>`;
      return `<article class="product-card"><div class="product-img-wrap"><img src="${imgSrc}" alt="${p.name}" loading="lazy" /><span class="prep-badge">⏱ ${p.prep_minutes || 15} daq</span></div><div class="product-body"><h3 class="product-name">${p.name}</h3><p class="product-desc">${p.description || ""}</p><div class="product-footer"><span class="product-price">${formatMoney(p.price)}</span>${actionHtml}</div></div></article>`;
    }).join("");
  }
  function computeCartTotals() {
    let count = 0, subtotal = 0; const items = [];
    for (const [rawId, qty] of Object.entries(state.cart)) {
      if (qty <= 0) continue;
      const prod = state.products.find((p) => p.id === Number(rawId));
      if (!prod) continue;
      count += qty; subtotal += prod.price * qty;
      items.push({ product: prod, qty, lineTotal: prod.price * qty });
    }
    const deliveryFee = state.deliveryType === "pickup" || subtotal === 0 || subtotal >= state.freeThresholdUzs ? 0 : state.deliveryFeeUzs;
    return { count, subtotal, deliveryFee, total: subtotal + deliveryFee, items };
  }
  function renderCartBar() {
    const { count, total } = computeCartTotals();
    if (count === 0) { els.cartBar.classList.add("hidden"); return; }
    els.cartCountBadge.textContent = String(count);
    els.cartBarTotal.textContent = formatMoney(total);
    els.cartBar.classList.remove("hidden");
  }
  async function changeCartQty(productId, delta) {
    const next = Math.max(0, Math.min(99, (state.cart[productId] || 0) + delta));
    if (next === 0) delete state.cart[productId]; else state.cart[productId] = next;
    renderProducts(); renderCartBar();
    if (!els.checkoutModal.classList.contains("hidden")) renderModalCart();
    if (getInitData() && !state.demoMode) {
      try { await fetch(`${API_BASE}/api/cart`, { method: "POST", headers: getHeaders(), body: JSON.stringify({ product_id: productId, quantity: next }) }); } catch (_) {}
    }
  }
  function renderModalCart() {
    const { items, subtotal, deliveryFee, total } = computeCartTotals();
    if (!items.length) { els.checkoutModal.classList.add("hidden"); return; }
    els.modalCartItems.innerHTML = items.map(({ product, qty, lineTotal }) => `<div class="cart-line"><div><div style="font-weight:700;font-size:0.9rem;">${product.name}</div><div style="color:var(--muted);font-size:0.78rem;">${qty} × ${formatMoney(product.price)}</div></div><div style="display:flex;align-items:center;gap:10px;"><span style="font-weight:700;">${formatMoney(lineTotal)}</span><div class="qty-stepper"><button type="button" data-dec="${product.id}">−</button><span>${qty}</span><button type="button" data-inc="${product.id}">+</button></div></div></div>`).join("");
    els.priceBreakdown.innerHTML = `<div>🍽 Taomlar: <b>${formatMoney(subtotal)}</b></div><div>🚚 Yetkazish: <b>${deliveryFee === 0 ? "BEPUL 🎉" : formatMoney(deliveryFee)}</b></div><div style="font-size:1rem;margin-top:4px;">💰 Jami: <b>${formatMoney(total)}</b></div>`;
  }
  async function loadOrders() {
    if (getInitData() && !state.demoMode) {
      try { const res = await fetch(`${API_BASE}/api/orders/my`, { headers: getHeaders() }); if (res.ok) { renderOrdersList(await res.json()); return; } } catch (_) {}
    }
    renderOrdersList(state.localOrders);
  }
  function renderOrdersList(orders) {
    if (!orders.length) { els.ordersList.innerHTML = `<div class="order-card" style="text-align:center;color:var(--muted);">Hozircha buyurtmalar yo'q.</div>`; return; }
    els.ordersList.innerHTML = orders.map((o) => `<div class="order-card"><div class="order-card-top"><span>Buyurtma #${o.id}</span><span style="color:var(--accent-2);">${o.status_label || "⏳ Kutilmoqda"}</span></div><div class="order-card-items">${(o.items || []).map((i) => `${i.product_name} × ${i.quantity}`).join(", ")}</div><div style="display:flex;justify-content:space-between;font-size:0.86rem;"><span>📍 ${o.address}</span><b>${formatMoney(o.total_amount)}</b></div></div>`).join("");
  }
  els.currencyToggle.addEventListener("click", () => {
    state.currencyMode = state.currencyMode === "UZS" ? "USD" : "UZS";
    els.currencyToggle.textContent = state.currencyMode === "UZS" ? "UZS 🇺🇿" : "USD 🇺🇸";
    renderProducts(); renderCartBar();
    if (!els.checkoutModal.classList.contains("hidden")) renderModalCart();
  });
  els.searchInput.addEventListener("input", (e) => { state.searchQuery = e.target.value; renderProducts(); });
  els.categoryBar.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-cat]"); if (!btn) return;
    const raw = btn.getAttribute("data-cat");
    state.activeCategoryId = raw === "all" ? null : Number(raw);
    renderCategories(); renderProducts();
  });
  document.addEventListener("click", (e) => {
    const inc = e.target.closest("[data-inc]"), dec = e.target.closest("[data-dec]");
    if (inc) changeCartQty(Number(inc.getAttribute("data-inc")), 1);
    if (dec) changeCartQty(Number(dec.getAttribute("data-dec")), -1);
  });
  document.querySelectorAll(".view-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".view-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      if (tab.getAttribute("data-view") === "orders") { els.menuView.classList.add("hidden"); els.ordersView.classList.remove("hidden"); loadOrders(); }
      else { els.ordersView.classList.add("hidden"); els.menuView.classList.remove("hidden"); }
    });
  });
  els.openCartBtn.addEventListener("click", () => { renderModalCart(); els.checkoutModal.classList.remove("hidden"); });
  els.closeModalBtn.addEventListener("click", () => { els.checkoutModal.classList.add("hidden"); });
  document.querySelectorAll("[data-dlv]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-dlv]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.deliveryType = btn.getAttribute("data-dlv");
      if (state.deliveryType === "pickup") { els.addressFieldWrap.classList.add("hidden"); els.addressInput.required = false; }
      else { els.addressFieldWrap.classList.remove("hidden"); els.addressInput.required = true; }
      renderModalCart();
    });
  });
  els.checkoutForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const { items, total } = computeCartTotals(); if (!items.length) return;
    const phone = els.phoneInput.value.trim();
    const address = state.deliveryType === "pickup" ? "Filialdan olib ketish" : els.addressInput.value.trim();
    if (phone.length < 7) { showToast("❗️ To'g'ri telefon raqam kiriting"); return; }
    const payload = { items: items.map((i) => ({ product_id: i.product.id, quantity: i.qty })), delivery_type: state.deliveryType, phone, address, payment_method: els.paymentSelect.value, notes: els.notesInput.value.trim() || null };
    if (getInitData() && !state.demoMode) {
      try {
        const res = await fetch(`${API_BASE}/api/orders`, { method: "POST", headers: getHeaders(), body: JSON.stringify(payload) });
        const data = await res.json();
        if (!res.ok) { showToast("❗️ " + (data.detail || "Buyurtma xatosi")); return; }
        state.cart = {}; els.checkoutModal.classList.add("hidden"); renderProducts(); renderCartBar();
        showToast(`🎉 Buyurtma #${data.id} qabul qilindi!`);
        if (tg && tg.HapticFeedback) tg.HapticFeedback.notificationOccurred("success");
        return;
      } catch (_) { showToast("⚠️ Serverga ulanib bo'lmadi"); return; }
    }
    const demoOrder = { id: Math.floor(1000 + Math.random() * 9000), status_label: "⏳ Demo buyurtma", address, total_amount: total, items: items.map((i) => ({ product_name: i.product.name, quantity: i.qty })) };
    state.localOrders.unshift(demoOrder);
    localStorage.setItem("gf_demo_orders", JSON.stringify(state.localOrders));
    state.cart = {}; els.checkoutModal.classList.add("hidden"); renderProducts(); renderCartBar();
    showToast(`🎉 Demo buyurtma #${demoOrder.id} saqlandi!`);
  });
  loadMenu();
})();
