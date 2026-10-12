(() => {
  const RATE = 290;
  const WA_LINK = "https://api.whatsapp.com/message/2VIIH7DT7TERK1?autoload=1&app_absent=0";
  const cartKey = "yunizo-cart";
  const favKey = "yunizo-favs";
  const moneyKey = "yunizo-currency";

  const money = () => localStorage.getItem(moneyKey) || "PKR";
  const read = (key) => {
    try {
      return JSON.parse(localStorage.getItem(key) || "[]");
    } catch {
      return [];
    }
  };
  const write = (key, value) => localStorage.setItem(key, JSON.stringify(value));

  const format = (amount) => {
    const value = Number(amount) || 0;
    if (money() === "USD") return "USD " + (value / RATE).toFixed(2);
    return "PKR " + value.toLocaleString("en-US");
  };

  const text = (node) => (node ? node.textContent.replace(/\s+/g, " ").trim() : "");

  let catalog = [];

  function toast(message) {
    const node = document.createElement("div");
    node.className = "yunizo-toast";
    node.textContent = message;
    document.body.appendChild(node);
    setTimeout(() => node.remove(), 1600);
  }

  function closePanels() {
    document.querySelectorAll(".yunizo-overlay, .yunizo-panel").forEach((node) => node.remove());
  }

  function panel(className, inner) {
    closePanels();
    const overlay = document.createElement("div");
    overlay.className = "yunizo-overlay";
    overlay.addEventListener("click", closePanels);
    const box = document.createElement("div");
    box.className = "yunizo-panel " + className;
    box.innerHTML = inner;
    document.body.append(overlay, box);
    return box;
  }

  function productFromCard(article) {
    const name = text(article.querySelector("h3"));
    const category = text(article.querySelector(".category-badge"));
    const href = article.querySelector("a[href*='/tools/']")?.getAttribute("href") || location.pathname;
    const image = article.querySelector("img")?.getAttribute("src") || "";
    const amount = (article.innerText.match(/PKR\s*([\d,]+)/) || [])[1];
    return {
      name,
      category,
      href,
      image,
      price: amount ? Number(amount.replace(/,/g, "")) : 0,
      plan: name,
    };
  }

  function currentProduct() {
    const heading = document.querySelector("h1");
    if (!heading) return null;
    const known = catalog.find((item) => item.name === text(heading));
    if (known) return { ...known, plan: known.plans?.[0]?.name || known.name, price: known.plans?.[0]?.price || known.price };
    const image = document.querySelector("main img")?.getAttribute("src") || "";
    const amount = (document.body.innerText.match(/PKR\s*([\d,]+)/) || [])[1];
    return {
      name: text(heading),
      href: location.pathname,
      image,
      price: amount ? Number(amount.replace(/,/g, "")) : 0,
      plan: text(heading),
      category: text(document.querySelector(".category-badge")),
    };
  }

  function cartCount() {
    const count = read(cartKey).reduce((sum, item) => sum + item.qty, 0);
    document.querySelectorAll('button[aria-label="View shopping cart"] span, nav[aria-label="Mobile Navigation Bar"] button span').forEach((node) => {
      if (/^\d+$/.test(text(node))) node.textContent = String(count);
    });
    const cartButtons = document.querySelectorAll('button[aria-label="View shopping cart"] .font-mono, button[title="View Shopping Cart"] .font-mono');
    cartButtons.forEach((node) => {
      node.textContent = String(count);
    });
  }

  function addToCart(item) {
    const items = read(cartKey);
    const id = item.href + "|" + item.plan;
    const found = items.find((entry) => entry.id === id);
    if (found) found.qty += 1;
    else items.push({ ...item, id, qty: 1 });
    write(cartKey, items);
    cartCount();
    toast("Added to cart");
  }

  function openCart() {
    const items = read(cartKey);
    const lines = items.length
      ? items
          .map(
            (item, index) => `<div class="yunizo-line">
              <img src="${item.image || "/logo.png?v=2"}" alt="">
              <div style="flex:1;min-width:0">
                <strong>${item.name}</strong>
                <div style="font-size:12px;color:#64748b">${item.plan || ""} · ${format(item.price)} × ${item.qty}</div>
              </div>
              <button data-remove="${index}" type="button">Remove</button>
            </div>`
          )
          .join("")
      : "<p>Your cart is empty. Add a tool, then order it on WhatsApp.</p>";
    const total = items.reduce((sum, item) => sum + item.price * item.qty, 0);
    const order = encodeURIComponent(
      "Assalam o Alaikum Linux Corporation, I want to order:\n" +
        items.map((item) => `- ${item.name} (${item.plan}) x${item.qty} = ${format(item.price * item.qty)}`).join("\n") +
        `\nTotal: ${format(total)}`
    );
    const box = panel(
      "yunizo-cart",
      `<div style="display:flex;justify-content:space-between;align-items:center;padding:16px;border-bottom:1px solid #e2e8f0">
        <strong>Cart</strong><button type="button" data-close>Close</button>
      </div>
      <div style="padding:16px;overflow:auto;flex:1">${lines}</div>
      <div style="padding:16px;border-top:1px solid #e2e8f0">
        <div style="margin-bottom:10px">Total: <strong>${format(total)}</strong></div>
        <a class="btn-whatsapp" style="display:flex;justify-content:center;padding:12px;border-radius:12px" href="https://api.whatsapp.com/message/2VIIH7DT7TERK1?autoload=1&app_absent=0&text=${order}" target="_blank" rel="noopener">Order on WhatsApp</a>
      </div>`
    );
    box.querySelector("[data-close]").addEventListener("click", closePanels);
    box.querySelectorAll("[data-remove]").forEach((button) => {
      button.addEventListener("click", () => {
        const next = read(cartKey);
        next.splice(Number(button.getAttribute("data-remove")), 1);
        write(cartKey, next);
        cartCount();
        openCart();
      });
    });
  }

  function openMenu() {
    const links = [
      ["Home", "/index.html"],
      ["All Tools", "/tools.html"],
      ["Categories", "/categories.html"],
      ["About Linux Corporation", "/about.html"],
      ["Contact Support", "/contact.html"],
      ["Favorites", "/favorites.html"],
      ["Login", "/login.html"],
      ["Privacy", "/privacy.html"],
      ["Terms", "/terms.html"],
      ["Replacement Policy", "/refund.html"],
    ];
    const box = panel(
      "yunizo-menu",
      `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px"><strong>Linux Corporation</strong><button type="button" data-close>Close</button></div>` +
        links.map(([label, href]) => `<a href="${href}" style="display:block;padding:12px 0;border-bottom:1px solid #f1f5f9;font-weight:700">${label}</a>`).join("")
    );
    box.querySelector("[data-close]").addEventListener("click", closePanels);
  }

  function openSearch() {
    const box = panel(
      "yunizo-search",
      `<input id="yunizo-search" placeholder="Search tools..." autofocus>
       <div id="yunizo-results" style="margin-top:8px;max-height:50vh;overflow:auto"></div>`
    );
    const input = box.querySelector("#yunizo-search");
    const results = box.querySelector("#yunizo-results");
    const render = () => {
      const query = input.value.trim().toLowerCase();
      const hits = catalog.filter((item) => !query || (item.name + " " + item.category + " " + item.blurb).toLowerCase().includes(query));
      results.innerHTML = hits
        .map(
          (item) => `<a class="yunizo-hit" href="${item.href}">
            <img src="${item.image || "/logo.png?v=2"}" alt="">
            <span><strong>${item.name}</strong><br><span style="color:#64748b;font-size:12px">${item.category} · ${format(item.price)}</span></span>
          </a>`
        )
        .join("") || "<p>No tools match that search.</p>";
    };
    input.addEventListener("input", render);
    render();
    input.focus();
  }

  function paintMoney() {
    document.querySelectorAll("[data-pkr]").forEach((node) => {
      node.textContent = format(node.getAttribute("data-pkr"));
    });
    document.querySelectorAll('button[aria-label^="Select currency"]').forEach((button) => {
      button.setAttribute("aria-label", "Select currency (Current: " + money() + ")");
      const label = button.querySelector("span");
      if (label) label.textContent = money();
    });
  }

  function markPrices(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const raw = node.textContent;
      if (!node.parentElement || node.parentElement.closest("script, style")) return;
      if (!/^[\s]*PKR\s*[\d,]+[\s]*$/.test(raw)) return;
      const amount = raw.match(/PKR\s*([\d,]+)/);
      if (!amount) return;
      const span = document.createElement("span");
      span.setAttribute("data-pkr", amount[1].replace(/,/g, ""));
      span.textContent = format(amount[1].replace(/,/g, ""));
      node.parentNode.replaceChild(span, node);
    });
  }

  function toggleCurrency() {
    localStorage.setItem(moneyKey, money() === "PKR" ? "USD" : "PKR");
    paintMoney();
  }

  function favs() {
    return read(favKey);
  }

  function isFav(name) {
    return favs().some((item) => item.name === name);
  }

  function toggleFav(item) {
    const items = favs();
    const index = items.findIndex((entry) => entry.name === item.name);
    if (index >= 0) items.splice(index, 1);
    else items.push(item);
    write(favKey, items);
    paintHearts();
    toast(index >= 0 ? "Removed from favorites" : "Saved to favorites");
  }

  function paintHearts() {
    document.querySelectorAll("button[title='Save to favorites'], button[title='Add to Wishlist'], button[aria-label='Toggle favorite']").forEach((button) => {
      const card = button.closest("article");
      const name = card ? text(card.querySelector("h3")) : text(document.querySelector("h1"));
      const icon = button.querySelector("svg");
      if (isFav(name)) icon?.classList.add("heart-on");
      else icon?.classList.remove("heart-on");
    });
  }

  function renderFavorites() {
    if (!location.pathname.includes("favorites")) return;
    const main = document.querySelector("main");
    if (!main) return;
    const items = favs();
    let mount = document.getElementById("yunizo-fav-list");
    if (!mount) {
      mount = document.createElement("div");
      mount.id = "yunizo-fav-list";
      mount.style.marginTop = "24px";
      main.appendChild(mount);
    }
    if (!items.length) {
      mount.innerHTML = "<p>No saved tools yet. Tap the heart on a product to keep it here.</p>";
      return;
    }
    mount.innerHTML =
      `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">` +
      items
        .map(
          (item) => `<a href="${item.href}" class="yunizo-line" style="border:1px solid #e2e8f0;border-radius:16px;padding:12px">
            <img src="${item.image || "/logo.png?v=2"}" alt="">
            <span><strong>${item.name}</strong><br>${item.category || ""} · ${format(item.price || 0)}</span>
          </a>`
        )
        .join("") +
      `</div>`;
  }

  function setupFilters() {
    const pills = [...document.querySelectorAll("button")].filter((button) => button.className.includes("rounded-full") && button.className.includes("filter-pill"));
    const cards = [...document.querySelectorAll("main article.product-card")];
    if (!pills.length || !cards.length) return;
    const parent = cards[0].parentElement;
    const original = cards.filter((card) => card.parentElement === parent);
    const select = document.querySelector("main select");
    const featured = [...document.querySelectorAll("main button")].find((button) => text(button) === "Featured");

    const apply = (category) => {
      let list = original.slice();
      if (category && category !== "All") list = list.filter((card) => text(card.querySelector(".category-badge")) === category);
      if (featured?.className.includes("filter-pill-active")) {
        list = list.filter((card) => card.innerText.includes("BESTSELLER") || card.querySelector(".discount-badge"));
      }
      const mode = select?.value || "default";
      const priceOf = (card) => Number((card.innerText.match(/PKR\s*([\d,]+)/) || [, "0"])[1].replace(/,/g, ""));
      if (mode === "price_asc") list.sort((a, b) => priceOf(a) - priceOf(b));
      if (mode === "price_desc") list.sort((a, b) => priceOf(b) - priceOf(a));
      if (mode === "popular") list.sort((a, b) => Number(b.innerText.includes("BESTSELLER")) - Number(a.innerText.includes("BESTSELLER")));
      original.forEach((card) => card.remove());
      list.forEach((card) => parent.appendChild(card));
      const showing = [...document.querySelectorAll("main *")].find((node) => node.children.length === 0 && /^Showing\b/.test(text(node)));
      if (showing) showing.innerHTML = `Showing <strong>${list.length}</strong> tools`;
    };

    pills.forEach((pill) => {
      pill.addEventListener("click", () => {
        pills.forEach((item) => {
          item.classList.remove("filter-pill-active");
          item.classList.add("filter-pill-inactive");
        });
        pill.classList.add("filter-pill-active");
        pill.classList.remove("filter-pill-inactive");
        const category = text(pill).replace(/\(\s*\d+\s*\)/, "").trim();
        apply(category);
      });
    });
    select?.addEventListener("change", () => {
      const active = pills.find((pill) => pill.className.includes("filter-pill-active"));
      apply(text(active).replace(/\(\s*\d+\s*\)/, "").trim());
    });
    featured?.addEventListener("click", () => {
      featured.classList.toggle("filter-pill-active");
      featured.classList.toggle("filter-pill-inactive");
      const active = pills.find((pill) => pill.className.includes("filter-pill-active"));
      apply(text(active).replace(/\(\s*\d+\s*\)/, "").trim());
    });

    const params = new URLSearchParams(location.search);
    if (params.get("sort") === "newest" && select) {
      select.value = "default";
    }
    const search = params.get("search");
    if (search) {
      original.forEach((card) => {
        const visible = card.innerText.toLowerCase().includes(search.toLowerCase());
        card.style.display = visible ? "" : "none";
      });
    }
  }

  function setupPlans() {
    const label = [...document.querySelectorAll("span")].find((node) => text(node) === "Select Plan:");
    if (!label) return;
    const grid = label.closest("div")?.parentElement?.querySelector(".grid");
    if (!grid) return;
    const buttons = [...grid.querySelectorAll(":scope > button")];
    const priceNode = document.querySelector("h1")?.parentElement?.parentElement?.querySelector(".text-2xl, .text-3xl");
    const whatsapp = document.querySelector("a.btn-whatsapp");
    const product = currentProduct();

    const selectPlan = (button) => {
      buttons.forEach((item) => {
        item.className = item.className
          .replace("bg-blue-50/80", "bg-slate-50")
          .replace("border-blue-600", "border-slate-200")
          .replace("ring-2 ring-blue-600/20", "");
        const name = item.querySelector("span");
        if (name) name.className = name.className.replace("text-blue-700", "text-slate-900");
      });
      button.className = button.className.replace("bg-slate-50", "bg-blue-50/80").replace("border-slate-200", "border-blue-600");
      if (!button.className.includes("ring-2")) button.className += " ring-2 ring-blue-600/20";
      const name = button.querySelector("span");
      if (name) name.className = name.className.replace("text-slate-900", "text-blue-700");
      const amount = (button.innerText.match(/PKR\s*([\d,]+)/) || [])[1];
      const planName = text(button.querySelector("span"));
      if (priceNode && amount) {
        priceNode.setAttribute("data-pkr", amount.replace(/,/g, ""));
        priceNode.textContent = format(amount.replace(/,/g, ""));
      }
      if (product && amount) {
        product.plan = planName;
        product.price = Number(amount.replace(/,/g, ""));
      }
      if (whatsapp && product) {
        const message = encodeURIComponent(`Assalam o Alaikum Linux Corporation, I want ${product.name} — ${planName} for ${format(product.price)}.`);
        whatsapp.href = `https://api.whatsapp.com/message/2VIIH7DT7TERK1?autoload=1&app_absent=0&text=${message}`;
      }
    };

    buttons.forEach((button) => button.addEventListener("click", () => selectPlan(button)));
    if (buttons[0]) selectPlan(buttons[0]);

    document.querySelectorAll("button.btn-secondary").forEach((button) => {
      if (!/cart/i.test(button.textContent)) return;
      button.addEventListener("click", () => {
        if (product) addToCart(product);
      });
    });
  }

  function bind() {
    document.querySelectorAll('button[aria-label="Toggle menu"]').forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        openMenu();
      });
    });
    document.querySelectorAll('button[aria-label="Search tools"]').forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        openSearch();
      });
    });
    document.querySelectorAll('button[aria-label="View shopping cart"], button[title="View Shopping Cart"]').forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        openCart();
      });
    });
    document.querySelectorAll('button[aria-label^="Select currency"]').forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        toggleCurrency();
      });
    });
    document.querySelectorAll("button[title='Add to Cart'], button[aria-label^='Add ']").forEach((button) => {
      button.addEventListener("click", (event) => {
        const card = button.closest("article");
        if (!card) return;
        event.preventDefault();
        addToCart(productFromCard(card));
      });
    });
    document.querySelectorAll("button[title='Save to favorites'], button[title='Add to Wishlist'], button[aria-label='Toggle favorite']").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        const card = button.closest("article");
        const item = card ? productFromCard(card) : currentProduct();
        if (item?.name) toggleFav(item);
      });
    });
    document.querySelectorAll("form").forEach((form) => {
      form.addEventListener("submit", (event) => {
        const promo = form.querySelector('input[placeholder="Enter Promo Code"]');
        if (promo) {
          event.preventDefault();
          toast(promo.value.trim() ? "Promo codes are confirmed on WhatsApp" : "Enter a promo code");
          return;
        }
        if (form.closest("main") && location.pathname.includes("login")) {
          event.preventDefault();
          toast("Login is confirmed with support on WhatsApp");
        }
      });
    });
    document.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        openSearch();
      }
      if (event.key === "Escape") closePanels();
    });
  }

  async function start() {
    try {
      const response = await fetch("/catalog.json");
      catalog = await response.json();
    } catch {
      catalog = [];
    }
    markPrices(document.body);
    paintMoney();
    cartCount();
    paintHearts();
    renderFavorites();
    setupFilters();
    setupPlans();
    bind();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
