const TITLES = {
  dashboard: ["Desk", "Morning book"],
  clients: ["Clients", "Shops and buyers"],
  pipeline: ["Pipeline", "Open quotes"],
  deals: ["Deals", "Every conversation"],
  sales: ["Sales", "Orders on the book"],
  catalog: ["Catalog", "The toy line"],
};

const TYPE_LABEL = {
  boutique: "Boutique",
  retailer: "Toy shop",
  daycare: "Daycare",
  online: "Online",
  department: "Department store",
};

const NEXT = {
  lead: "qualified",
  qualified: "proposal",
  proposal: "negotiation",
  negotiation: "won",
};

const state = { view: "dashboard", heat: "" };

const viewEl = document.getElementById("view");
const modalEl = document.getElementById("modal");
const toastEl = document.getElementById("toast");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

function money(value) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value || 0);
}

function moneyExact(value) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value || 0);
}

function day(value) {
  if (!value) return "No date";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return esc(value);
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function badge(temp) {
  return `<span class="badge ${esc(temp)}">${esc(temp)}</span>`;
}

async function readErr(res) {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((item) => item.msg).join(" ");
  } catch (_err) {
    /* body was not JSON */
  }
  return res.statusText || "Request failed";
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    method: options.method || "GET",
    headers: options.body ? { "Content-Type": "application/json" } : undefined,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) throw new Error(await readErr(res));
  if (res.status === 204) return null;
  return res.json();
}

function toast(message) {
  toastEl.textContent = message;
  toastEl.classList.remove("hidden");
  clearTimeout(toastEl._timer);
  toastEl._timer = setTimeout(() => toastEl.classList.add("hidden"), 2800);
}

function closeModal() {
  modalEl.classList.add("hidden");
  modalEl.innerHTML = "";
  modalEl.setAttribute("aria-hidden", "true");
}

function openModal(html) {
  modalEl.innerHTML = `<div class="sheet">${html}</div>`;
  modalEl.classList.remove("hidden");
  modalEl.setAttribute("aria-hidden", "false");
  const first = modalEl.querySelector("input, select, textarea");
  if (first) first.focus();
}

function options(pairs, selected) {
  return pairs.map(([value, label]) => {
    const on = String(value) === String(selected) ? " selected" : "";
    return `<option value="${esc(value)}"${on}>${esc(label)}</option>`;
  }).join("");
}

document.getElementById("nav").addEventListener("click", (event) => {
  const button = event.target.closest("[data-nav]");
  if (!button) return;
  state.heat = "";
  state.clientQuery = "";
  show(button.dataset.nav);
});

viewEl.addEventListener("click", onViewClick);
document.getElementById("top-actions").addEventListener("click", onViewClick);
viewEl.addEventListener("change", onViewChange);
modalEl.addEventListener("click", onModalClick);
modalEl.addEventListener("change", onModalChange);
modalEl.addEventListener("submit", onSubmit);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeModal();
});

async function show(view) {
  state.view = view;
  document.querySelectorAll("[data-nav]").forEach((button) => {
    button.classList.toggle("active", button.dataset.nav === view);
  });
  const [eyebrow, title] = TITLES[view];
  document.getElementById("eyebrow").textContent = eyebrow;
  document.getElementById("title").textContent = title;
  document.getElementById("top-actions").innerHTML = topActions(view);
  viewEl.innerHTML = `<p class="empty">Loading the book…</p>`;
  try {
    if (view === "dashboard") await renderDashboard();
    if (view === "clients") await renderClients();
    if (view === "pipeline") await renderPipeline();
    if (view === "deals") await renderDeals();
    if (view === "sales") await renderSales();
    if (view === "catalog") await renderCatalog();
  } catch (err) {
    viewEl.innerHTML = `<p class="empty">${esc(err.message)}</p>`;
  }
}

function topActions(view) {
  const map = {
    clients: ["new-client", "Add client"],
    deals: ["new-deal", "Open deal"],
    sales: ["new-sale", "Book order"],
    catalog: ["new-product", "Add toy"],
  };
  if (!map[view]) return "";
  const [act, label] = map[view];
  return `<button type="button" class="btn crate" data-act="${act}">${label}</button>`;
}

async function renderDashboard() {
  const data = await api("/api/dashboard");
  const hot = data.hot_leads.map((deal) => `
    <article class="row-item">
      <div>
        <strong>${esc(deal.title)}</strong>
        <div class="meta">${esc(deal.client_company)} · close ${day(deal.expected_close)}</div>
      </div>
      <div class="actions">${badge(deal.temperature)}<strong>${money(deal.value)}</strong></div>
    </article>
  `).join("") || `<p class="empty">No hot deals in the open pipeline.</p>`;

  const recent = data.recent_sales.map((sale) => `
    <article class="row-item">
      <div>
        <strong>${esc(sale.order_number)}</strong>
        <div class="meta">${esc(sale.client_company)} · ${esc(sale.status)}</div>
      </div>
      <strong>${moneyExact(sale.total)}</strong>
    </article>
  `).join("");

  const low = data.low_stock.length
    ? data.low_stock.map((toy) => `<div class="low"><div><strong>${esc(toy.name)}</strong><div class="meta">${esc(toy.sku)} · ${toy.stock} on hand</div></div><span>Reorder before the floor runs dry</span></div>`).join("")
    : "";

  viewEl.innerHTML = `
    <div class="stats">
      <article class="stat"><span>Open pipeline</span><strong>${money(data.pipeline.open_value)}</strong><em>${data.pipeline.stages.filter((s) => !["won", "lost"].includes(s.stage)).reduce((sum, s) => sum + s.count, 0)} open deals</em></article>
      <article class="stat"><span>Hot leads</span><strong>${data.pipeline.by_temperature.find((row) => row.temperature === "hot").count}</strong><em>${money(data.pipeline.by_temperature.find((row) => row.temperature === "hot").value)} still talking</em></article>
      <article class="stat"><span>Booked sales</span><strong>${money(data.sales.revenue)}</strong><em>${data.sales.open_orders} orders still moving</em></article>
      <article class="stat"><span>Client heat</span><strong>${data.clients.hot} hot</strong><em>${data.clients.warm} warm · ${data.clients.cold} cold</em></article>
    </div>
    ${low}
    <div class="split">
      <section class="panel"><h2>Hot leads</h2><div class="row-list">${hot}</div></section>
      <section class="panel"><h2>Recent orders</h2><div class="row-list">${recent}</div></section>
    </div>
  `;
}

async function renderClients() {
  const params = new URLSearchParams();
  if (state.heat) params.set("temperature", state.heat);
  const q = state.clientQuery || "";
  if (q) params.set("q", q);
  const clients = await api(`/api/clients?${params.toString()}`);
  const rows = clients.map((client) => `
    <tr class="clickable" data-act="open-client" data-id="${client.id}">
      <td><strong>${esc(client.company)}</strong><div class="meta">${esc(client.city)}</div></td>
      <td>${esc(client.name)}<div class="meta">${esc(client.email)}</div></td>
      <td>${esc(TYPE_LABEL[client.client_type] || client.client_type)}</td>
      <td>${badge(client.temperature)}</td>
      <td class="actions">
        <button type="button" class="btn-ghost small" data-act="edit-client" data-id="${client.id}">Edit</button>
        <button type="button" class="btn-ghost small" data-act="delete-client" data-id="${client.id}">Delete</button>
      </td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="empty">No shops match.</td></tr>`;

  viewEl.innerHTML = `
    <div class="toolbar">
      <div class="chips">
        ${["", "hot", "warm", "cold"].map((heat) => `<button type="button" class="chip small ${state.heat === heat ? "active" : ""}" data-act="filter-heat" data-heat="${heat}">${heat || "All"}</button>`).join("")}
      </div>
      <input class="search" data-act="client-search" placeholder="Search shop, buyer, city" value="${esc(q)}">
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>Shop</th><th>Buyer</th><th>Type</th><th>Heat</th><th></th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
  `;
}

async function renderPipeline() {
  const params = state.heat ? `?temperature=${state.heat}` : "";
  const board = await api(`/api/pipeline${params}`);
  const columns = board.stages.map((bucket) => {
    const cards = bucket.deals.map((deal) => `
      <article class="deal-card">
        <div class="actions">${badge(deal.temperature)}<span class="meta">${money(deal.value)}</span></div>
        <h3>${esc(deal.title)}</h3>
        <div class="meta">${esc(deal.client_company)} · ${day(deal.expected_close)}</div>
        <div class="card-actions">
          ${NEXT[deal.stage] ? `<button type="button" class="btn small" data-act="advance-deal" data-id="${deal.id}" data-stage="${NEXT[deal.stage]}">Advance</button>` : ""}
          ${deal.stage !== "lost" && deal.stage !== "won" ? `<button type="button" class="btn-ghost small" data-act="lose-deal" data-id="${deal.id}">Lost</button>` : ""}
          ${deal.stage === "lost" ? `<button type="button" class="btn-ghost small" data-act="advance-deal" data-id="${deal.id}" data-stage="lead">Reopen</button>` : ""}
          <select class="tiny" data-act="deal-temp" data-id="${deal.id}">
            ${options([["hot", "Hot"], ["warm", "Warm"], ["cold", "Cold"]], deal.temperature)}
          </select>
        </div>
      </article>
    `).join("") || `<p class="empty">Empty</p>`;
    return `<section class="column"><header><h3>${esc(bucket.label)}</h3><span class="count">${bucket.count} · ${money(bucket.value)}</span></header>${cards}</section>`;
  }).join("");

  viewEl.innerHTML = `
    <div class="toolbar">
      <div class="chips">
        ${["", "hot", "warm", "cold"].map((heat) => `<button type="button" class="chip small ${state.heat === heat ? "active" : ""}" data-act="filter-heat" data-heat="${heat}">${heat || "All heat"}</button>`).join("")}
      </div>
      <strong>${money(board.open_value)} open</strong>
    </div>
    <div class="board">${columns}</div>
  `;
}

async function renderDeals() {
  const deals = await api("/api/deals");
  const rows = deals.map((deal) => `
    <tr>
      <td><strong>${esc(deal.title)}</strong><div class="meta">${esc(deal.client_company)}</div></td>
      <td><span class="badge stage">${esc(deal.stage)}</span></td>
      <td>${badge(deal.temperature)}</td>
      <td>${money(deal.value)}</td>
      <td>${day(deal.expected_close)}</td>
      <td class="actions">
        <button type="button" class="btn-ghost small" data-act="edit-deal" data-id="${deal.id}">Edit</button>
        <button type="button" class="btn-ghost small" data-act="delete-deal" data-id="${deal.id}">Delete</button>
      </td>
    </tr>
  `).join("");
  viewEl.innerHTML = `<div class="table-wrap"><table>
    <thead><tr><th>Deal</th><th>Stage</th><th>Heat</th><th>Value</th><th>Close</th><th></th></tr></thead>
    <tbody>${rows}</tbody>
  </table></div>`;
}

async function renderSales() {
  const sales = await api("/api/sales");
  const rows = sales.map((sale) => `
    <tr>
      <td><strong>${esc(sale.order_number)}</strong><div class="meta">${day(sale.order_date)}</div></td>
      <td>${esc(sale.client_company)}</td>
      <td>${moneyExact(sale.total)}<div class="meta">${sale.items.map((item) => `${esc(item.sku)} × ${item.quantity}`).join(", ")}</div></td>
      <td>
        <select class="tiny" data-act="sale-status" data-id="${sale.id}">
          ${options([["pending", "Pending"], ["packed", "Packed"], ["shipped", "Shipped"], ["delivered", "Delivered"], ["cancelled", "Cancelled"]], sale.status)}
        </select>
      </td>
      <td><button type="button" class="btn-ghost small" data-act="delete-sale" data-id="${sale.id}">Delete</button></td>
    </tr>
  `).join("");
  viewEl.innerHTML = `<div class="table-wrap"><table>
    <thead><tr><th>Order</th><th>Shop</th><th>Total</th><th>Status</th><th></th></tr></thead>
    <tbody>${rows}</tbody>
  </table></div>`;
}

async function renderCatalog() {
  const toys = await api("/api/products");
  const rows = toys.map((toy) => `
    <tr>
      <td>${esc(toy.sku)}</td>
      <td><strong>${esc(toy.name)}</strong><div class="meta">${esc(toy.description)}</div></td>
      <td>${esc(toy.category)}</td>
      <td>${esc(toy.age_range)}</td>
      <td>${moneyExact(toy.unit_price)}</td>
      <td>${toy.stock}</td>
      <td><button type="button" class="btn-ghost small" data-act="edit-product" data-id="${toy.id}">Edit</button></td>
    </tr>
  `).join("");
  viewEl.innerHTML = `<div class="table-wrap"><table>
    <thead><tr><th>SKU</th><th>Toy</th><th>Category</th><th>Age</th><th>Price</th><th>Stock</th><th></th></tr></thead>
    <tbody>${rows}</tbody>
  </table></div>`;
}

async function onViewClick(event) {
  const button = event.target.closest("[data-act]");
  if (!button) return;
  const act = button.dataset.act;
  const id = button.dataset.id;
  try {
    if (act === "filter-heat") {
      state.heat = button.dataset.heat;
      await show(state.view);
      return;
    }
    if (act === "new-client") return clientForm();
    if (act === "edit-client") return clientForm(await api(`/api/clients/${id}`));
    if (act === "open-client") return openClient(id);
    if (act === "delete-client") return remove(`/api/clients/${id}`, "Client removed.");
    if (act === "new-deal") return dealForm();
    if (act === "edit-deal") return dealForm(await api(`/api/deals/${id}`));
    if (act === "delete-deal") return remove(`/api/deals/${id}`, "Deal removed.");
    if (act === "advance-deal") {
      await api(`/api/deals/${id}`, { method: "PATCH", body: { stage: button.dataset.stage } });
      toast(button.dataset.stage === "won" ? "Deal won. Book the order in Sales." : "Deal moved.");
      await show(state.view);
      return;
    }
    if (act === "lose-deal") {
      await api(`/api/deals/${id}`, { method: "PATCH", body: { stage: "lost", temperature: "cold" } });
      toast("Marked lost and cooled off.");
      await show(state.view);
      return;
    }
    if (act === "new-sale") return saleForm();
    if (act === "delete-sale") return remove(`/api/sales/${id}`, "Order removed. Stock put back.");
    if (act === "new-product") return productForm();
    if (act === "edit-product") return productForm(await api(`/api/products/${id}`));
  } catch (err) {
    toast(err.message);
  }
}

async function onViewChange(event) {
  const target = event.target;
  try {
    if (target.dataset.act === "client-search") {
      state.clientQuery = target.value.trim();
      await renderClients();
      return;
    }
    if (target.dataset.act === "deal-temp") {
      await api(`/api/deals/${target.dataset.id}`, { method: "PATCH", body: { temperature: target.value } });
      toast("Lead heat updated.");
      await show("pipeline");
    }
    if (target.dataset.act === "sale-status") {
      await api(`/api/sales/${target.dataset.id}`, { method: "PATCH", body: { status: target.value } });
      toast(target.value === "cancelled" ? "Order cancelled. Stock returned." : "Order status updated.");
      await renderSales();
    }
  } catch (err) {
    toast(err.message);
    await show(state.view);
  }
}

function onModalClick(event) {
  if (event.target === modalEl || event.target.closest("[data-act='close-modal']")) {
    closeModal();
    return;
  }
  const button = event.target.closest("[data-act]");
  if (!button) return;
  if (button.dataset.act === "add-line") addLine();
  if (button.dataset.act === "remove-line") {
    const lines = modalEl.querySelectorAll(".line");
    if (lines.length === 1) return;
    button.closest(".line").remove();
  }
}

function onModalChange(event) {
  if (event.target.name === "client_id" && event.target.form?.dataset.form === "sale") {
    fillDealSelect(event.target.value);
  }
}

async function onSubmit(event) {
  event.preventDefault();
  const form = event.target;
  try {
    if (form.dataset.form === "client") await saveClient(form);
    if (form.dataset.form === "deal") await saveDeal(form);
    if (form.dataset.form === "sale") await saveSale(form);
    if (form.dataset.form === "product") await saveProduct(form);
    closeModal();
    await show(state.view);
  } catch (err) {
    toast(err.message);
  }
}

async function remove(path, message) {
  if (!confirm("Remove this record?")) return;
  await api(path, { method: "DELETE" });
  toast(message);
  await show(state.view);
}

function clientForm(client) {
  const row = client || {};
  openModal(`
    <h2>${client ? "Edit client" : "New client"}</h2>
    <p class="lede">A shop, daycare, or buyer who carries the line.</p>
    <form class="form" data-form="client" data-id="${row.id || ""}">
      <div class="two">
        <label class="field"><span>Shop</span><input name="company" required value="${esc(row.company)}"></label>
        <label class="field"><span>Buyer</span><input name="name" required value="${esc(row.name)}"></label>
      </div>
      <div class="two">
        <label class="field"><span>Email</span><input name="email" type="email" required value="${esc(row.email)}"></label>
        <label class="field"><span>Phone</span><input name="phone" required value="${esc(row.phone)}"></label>
      </div>
      <div class="two">
        <label class="field"><span>City</span><input name="city" required value="${esc(row.city)}"></label>
        <label class="field"><span>Type</span><select name="client_type">${options(Object.entries(TYPE_LABEL), row.client_type || "boutique")}</select></label>
      </div>
      <label class="field"><span>Lead heat</span><select name="temperature">${options([["hot", "Hot — buying this season"], ["warm", "Warm — in conversation"], ["cold", "Cold — gone quiet"]], row.temperature || "warm")}</select></label>
      <label class="field"><span>Notes</span><textarea name="notes">${esc(row.notes)}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn-ghost" data-act="close-modal">Cancel</button>
        <button class="btn crate" type="submit">Save client</button>
      </div>
    </form>
  `);
}

async function saveClient(form) {
  const body = formData(form);
  const id = form.dataset.id;
  await api(id ? `/api/clients/${id}` : "/api/clients", { method: id ? "PATCH" : "POST", body });
  toast(id ? "Client updated." : "Client added.");
}

async function openClient(id) {
  const client = await api(`/api/clients/${id}`);
  const deals = client.deals.map((deal) => `<div class="row-item"><div><strong>${esc(deal.title)}</strong><div class="meta">${esc(deal.stage)}</div></div><div class="actions">${badge(deal.temperature)}<span>${money(deal.value)}</span></div></div>`).join("") || `<p class="empty">No deals yet.</p>`;
  const sales = client.sales.map((sale) => `<div class="row-item"><div><strong>${esc(sale.order_number)}</strong><div class="meta">${esc(sale.status)} · ${day(sale.order_date)}</div></div><strong>${moneyExact(sale.total)}</strong></div>`).join("") || `<p class="empty">No orders yet.</p>`;
  openModal(`
    <h2>${esc(client.company)}</h2>
    <p class="lede">${esc(client.name)} · ${esc(client.city)} · ${esc(TYPE_LABEL[client.client_type] || client.client_type)} ${badge(client.temperature)}</p>
    <p>${esc(client.notes || "No notes.")}</p>
    <div class="detail-block"><h3>Deals</h3>${deals}</div>
    <div class="detail-block"><h3>Orders</h3>${sales}</div>
    <div class="form-actions"><button type="button" class="btn" data-act="close-modal">Close</button></div>
  `);
}

async function dealForm(deal) {
  const clients = await api("/api/clients");
  const row = deal || {};
  openModal(`
    <h2>${deal ? "Edit deal" : "Open a deal"}</h2>
    <p class="lede">A quote, a seasonal fill-in, or a program still in conversation.</p>
    <form class="form" data-form="deal" data-id="${row.id || ""}">
      <label class="field"><span>Shop</span><select name="client_id">${clients.map((client) => `<option value="${client.id}" ${client.id === row.client_id ? "selected" : ""}>${esc(client.company)}</option>`).join("")}</select></label>
      <label class="field"><span>Title</span><input name="title" required value="${esc(row.title)}" placeholder="Holiday plush wall"></label>
      <div class="two">
        <label class="field"><span>Stage</span><select name="stage">${options([["lead", "Inquiry"], ["qualified", "Qualified"], ["proposal", "Quote sent"], ["negotiation", "Negotiation"], ["won", "Won"], ["lost", "Lost"]], row.stage || "lead")}</select></label>
        <label class="field"><span>Heat</span><select name="temperature">${options([["hot", "Hot"], ["warm", "Warm"], ["cold", "Cold"]], row.temperature || "warm")}</select></label>
      </div>
      <div class="two">
        <label class="field"><span>Value</span><input name="value" type="number" min="0" step="1" required value="${row.value ?? ""}"></label>
        <label class="field"><span>Expected close</span><input name="expected_close" type="date" value="${row.expected_close || ""}"></label>
      </div>
      <label class="field"><span>Notes</span><textarea name="notes">${esc(row.notes)}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn-ghost" data-act="close-modal">Cancel</button>
        <button class="btn crate" type="submit">Save deal</button>
      </div>
    </form>
  `);
}

async function saveDeal(form) {
  const body = formData(form);
  body.client_id = Number(body.client_id);
  body.value = Number(body.value);
  if (!body.expected_close) delete body.expected_close;
  const id = form.dataset.id;
  await api(id ? `/api/deals/${id}` : "/api/deals", { method: id ? "PATCH" : "POST", body });
  toast(id ? "Deal updated." : "Deal opened.");
}

async function saleForm() {
  const [clients, products] = await Promise.all([api("/api/clients"), api("/api/products")]);
  state.saleProducts = products;
  state.saleClients = clients;
  openModal(`
    <h2>Book an order</h2>
    <p class="lede">Stock comes off the shelf. Linking a deal marks that deal won.</p>
    <form class="form" data-form="sale">
      <label class="field"><span>Shop</span><select name="client_id">${clients.map((client) => `<option value="${client.id}">${esc(client.company)}</option>`).join("")}</select></label>
      <label class="field"><span>Linked deal</span><select name="deal_id" id="deal-select"></select></label>
      <div id="lines"></div>
      <button type="button" class="btn-ghost" data-act="add-line">Add another toy</button>
      <label class="field"><span>Notes</span><textarea name="notes"></textarea></label>
      <div class="form-actions">
        <button type="button" class="btn-ghost" data-act="close-modal">Cancel</button>
        <button class="btn crate" type="submit">Book order</button>
      </div>
    </form>
  `);
  addLine();
  fillDealSelect(String(clients[0].id));
}

function productOptions() {
  return state.saleProducts.map((toy) => `<option value="${toy.id}">${esc(toy.name)} · ${toy.stock} left</option>`).join("");
}

function addLine() {
  const wrap = modalEl.querySelector("#lines");
  if (!wrap) return;
  const row = document.createElement("div");
  row.className = "line";
  row.innerHTML = `<select name="product_id">${productOptions()}</select><input name="quantity" type="number" min="1" value="1"><button type="button" class="btn-ghost small" data-act="remove-line">Remove</button>`;
  wrap.appendChild(row);
}

async function fillDealSelect(clientId) {
  const deals = await api(`/api/deals?client_id=${clientId}`);
  const select = modalEl.querySelector("#deal-select");
  if (!select) return;
  const open = deals.filter((deal) => deal.stage !== "lost");
  select.innerHTML = `<option value="">No linked deal</option>` + open.map((deal) => `<option value="${deal.id}">${esc(deal.title)} · ${esc(deal.stage)}</option>`).join("");
}

async function saveSale(form) {
  const clientId = Number(new FormData(form).get("client_id"));
  const dealRaw = new FormData(form).get("deal_id");
  const notes = new FormData(form).get("notes") || "";
  const items = [...form.querySelectorAll(".line")].map((line) => ({
    product_id: Number(line.querySelector("[name=product_id]").value),
    quantity: Number(line.querySelector("[name=quantity]").value),
  }));
  await api("/api/sales", {
    method: "POST",
    body: {
      client_id: clientId,
      deal_id: dealRaw ? Number(dealRaw) : null,
      notes,
      items,
    },
  });
  toast("Order booked.");
}

function productForm(toy) {
  const row = toy || {};
  openModal(`
    <h2>${toy ? "Edit toy" : "Add a toy"}</h2>
    <p class="lede">Wholesale price and what is on the shelf today.</p>
    <form class="form" data-form="product" data-id="${row.id || ""}">
      <div class="two">
        <label class="field"><span>SKU</span><input name="sku" required value="${esc(row.sku)}"></label>
        <label class="field"><span>Name</span><input name="name" required value="${esc(row.name)}"></label>
      </div>
      <div class="two">
        <label class="field"><span>Category</span><select name="category">${options([["plush", "Plush"], ["wooden", "Wooden"], ["stem", "STEM"], ["outdoor", "Outdoor"], ["dolls", "Dolls"], ["vehicles", "Vehicles"], ["games", "Games"]], row.category || "plush")}</select></label>
        <label class="field"><span>Age</span><select name="age_range">${options([["0-2", "0-2"], ["3-5", "3-5"], ["6-8", "6-8"], ["9-12", "9-12"], ["all", "All ages"]], row.age_range || "3-5")}</select></label>
      </div>
      <div class="two">
        <label class="field"><span>Wholesale price</span><input name="unit_price" type="number" min="0.01" step="0.01" required value="${row.unit_price ?? ""}"></label>
        <label class="field"><span>Stock</span><input name="stock" type="number" min="0" step="1" required value="${row.stock ?? 0}"></label>
      </div>
      <label class="field"><span>Description</span><textarea name="description">${esc(row.description)}</textarea></label>
      <div class="form-actions">
        <button type="button" class="btn-ghost" data-act="close-modal">Cancel</button>
        <button class="btn crate" type="submit">Save toy</button>
      </div>
    </form>
  `);
}

async function saveProduct(form) {
  const body = formData(form);
  body.unit_price = Number(body.unit_price);
  body.stock = Number(body.stock);
  const id = form.dataset.id;
  await api(id ? `/api/products/${id}` : "/api/products", { method: id ? "PATCH" : "POST", body });
  toast(id ? "Toy updated." : "Toy added.");
}

function formData(form) {
  const data = {};
  new FormData(form).forEach((value, key) => {
    data[key] = typeof value === "string" ? value.trim() : value;
  });
  return data;
}

show("dashboard");
