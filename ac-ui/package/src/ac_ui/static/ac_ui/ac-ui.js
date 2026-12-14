/*
 * ac-ui.js: progressive enhancement for ac-ui pages (daisyUI classes).
 * ES module, no dependencies, no network. Every page works without it.
 *
 * Morph-safe by design (HTMX, idiomorph): clicks, keys and swipes go through a
 * few listeners on document, so no element has to survive a swap. State lives
 * in attributes and localStorage, and init(root) is idempotent. With idiomorph
 * present, a morph guard keeps what belongs to the reader (open details and
 * dialogs, checked tabs and toggles, the focused or edited field's value).
 */

const DECK = "[data-ui-deck]";
const ITEM = "[data-ui-deck-item]";
const TYPING = "input, textarea, select, [contenteditable]:not([contenteditable='false'])";
const DECK_KEY = "ac-ui:deck:";
const THEME_KEY = "theme"; /* Django admin's key and values, so /admin/ and the app agree. */
const THEMES = ["auto", "light", "dark"];

const store = {
  get(key) {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch {
      /* private mode or storage full: the choice is simply not remembered */
    }
  },
};

const emit = (target, name, detail) =>
  target.dispatchEvent(new CustomEvent(`ui:${name}`, { bubbles: true, detail }));

const clamp = (n, lo, hi) => Math.min(Math.max(n, lo), hi);

/* Write only on change: an equal write still counts as a DOM mutation. */
const setText = (node, text) => {
  if (node.textContent !== text) node.textContent = text;
};
const setAttr = (node, name, value) => {
  if (node.getAttribute(name) !== value) node.setAttribute(name, value);
};

/* Build an element. Text always goes through text nodes, never markup. */
function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) {
    if (value === false || value == null) continue;
    if (name === "class") node.className = value;
    else node.setAttribute(name, value === true ? "" : value);
  }
  for (const child of children) {
    if (child != null) node.append(typeof child === "string" ? document.createTextNode(child) : child);
  }
  return node;
}

/* ---------------------------------------------------------------- deck */

const itemsOf = (deckEl) => [...deckEl.querySelectorAll(ITEM)].filter((it) => it.closest(DECK) === deckEl);
const keyOf = (deckEl, item) => item.dataset.key || String(itemsOf(deckEl).indexOf(item));
const filterOf = (deckEl) => deckEl.dataset.uiFilterActive || "all";
const matches = (item, filter) => filter === "all" || (item.dataset.tags || "").split(/\s+/).includes(filter);
const visibleOf = (deckEl) => itemsOf(deckEl).filter((it) => matches(it, filterOf(deckEl)));
const deckKey = (deckEl) => DECK_KEY + (deckEl.dataset.uiDeck || "default");

const remembers = (deckEl) => deckEl.dataset.uiRemember !== "off";

function initDeck(deckEl) {
  if (!deckEl.dataset.uiPos && remembers(deckEl)) {
    let saved = {};
    try {
      saved = JSON.parse(store.get(deckKey(deckEl))) || {};
    } catch {
      saved = {};
    }
    if (saved.key != null) deckEl.dataset.uiPos = saved.key;
    if (saved.index != null) deckEl.dataset.uiIndex = saved.index;
    if (saved.filter && !deckEl.dataset.uiFilterActive) deckEl.dataset.uiFilterActive = saved.filter;
  }
  renderDeck(deckEl);
}

function renderDeck(deckEl, { focus = false, before = deckEl.dataset.uiReported } = {}) {
  const all = itemsOf(deckEl);
  const visible = visibleOf(deckEl);
  const keys = visible.map((it) => keyOf(deckEl, it));
  let index = keys.indexOf(deckEl.dataset.uiPos);
  if (index < 0) index = clamp(Number(deckEl.dataset.uiIndex) || 0, 0, Math.max(visible.length - 1, 0));
  const atEnd = deckEl.hasAttribute("data-ui-at-end") && visible.length > 0;
  const current = atEnd ? null : visible[index] || null;

  for (const it of all) it.toggleAttribute("data-ui-current", it === current);
  if (current) {
    deckEl.dataset.uiPos = keys[index];
    deckEl.dataset.uiIndex = String(index);
    if (!current.hasAttribute("tabindex")) current.setAttribute("tabindex", "-1");
  }
  const total = visible.length;
  const shown = current ? index + 1 : 0;

  for (const out of deckEl.querySelectorAll("[data-ui-deck-count]")) {
    const template = out.dataset.uiDeckCount || "{n} of {total}";
    setText(out, template.replace("{n}", shown).replace("{total}", total));
  }
  for (const bar of deckEl.querySelectorAll("[data-ui-deck-progress]")) {
    setAttr(bar, "max", String(Math.max(total, 1)));
    setAttr(bar, "value", String(shown));
    setAttr(bar, "aria-label", `${shown} of ${total}`);
  }
  const endAfterLast = deckEl.hasAttribute("data-ui-end-after-last");
  syncActions(deckEl, current);
  for (const btn of deckEl.querySelectorAll("[data-ui-deck-prev]")) btn.disabled = !atEnd && index <= 0;
  for (const btn of deckEl.querySelectorAll("[data-ui-deck-next]")) btn.disabled = atEnd || (!endAfterLast && index >= total - 1);
  /* The answers need an item; the app's buttons on the end screen do not. */
  for (const btn of deckEl.querySelectorAll("[data-ui-deck-actions] [data-ui-deck-action]:not([data-ui-keep-disabled])")) btn.disabled = !current;
  const finished = all.length === 0 || atEnd;
  for (const empty of deckEl.querySelectorAll("[data-ui-deck-empty]")) empty.hidden = total > 0 || finished;
  for (const end of deckEl.querySelectorAll("[data-ui-deck-end]")) end.hidden = !finished;
  for (const tally of deckEl.querySelectorAll("[data-ui-deck-tally]")) setText(tally, finished ? tallyOf(all) : "");
  if (deckEl.hasAttribute("data-ui-finished") !== finished) deckEl.toggleAttribute("data-ui-finished", finished);
  for (const chip of deckEl.querySelectorAll("[data-ui-filter]")) {
    const name = chip.dataset.uiFilter;
    setAttr(chip, "aria-pressed", String(name === filterOf(deckEl)));
    const count = chip.querySelector("[data-ui-filter-count]");
    if (count) setText(count, String(all.filter((it) => matches(it, name)).length));
  }
  if (!deckEl.hasAttribute("data-ui-ready")) deckEl.setAttribute("data-ui-ready", "");

  /* Items may arrive later (a fragment swap): never overwrite a saved spot with nothing. */
  if (current && remembers(deckEl)) {
    store.set(deckKey(deckEl), JSON.stringify({ key: deckEl.dataset.uiPos, index, filter: filterOf(deckEl) }));
  }
  if (current?.dataset.uiLazy && window.htmx) {
    const url = safeUrl(current.dataset.uiLazy);
    const target = current.querySelector("[data-ui-lazy-target]") || current;
    if (url) window.htmx.ajax("GET", url, { target, swap: "innerHTML" });
    delete current.dataset.uiLazy;
  }
  if (focus && current) {
    current.focus({ preventScroll: true });
    const margin = parseFloat(getComputedStyle(deckEl).scrollMarginTop) || 0;
    if (deckEl.getBoundingClientRect().top < margin) deckEl.scrollIntoView({ block: "start" });
  }
  const reported = current ? keys[index] : finished ? "\u0000end" : "";
  if (reported && before !== reported) {
    deckEl.dataset.uiReported = reported;
    if (current) emit(deckEl, "deck-change", { deck: deck(deckEl), item: current, key: keys[index], index, total });
    else emit(deckEl, "deck-end", { deck: deck(deckEl), tally: tallyOf(all) });
  }
}

/* The docked buttons: the current item's own set when it brings one, else the deck's. */
function syncActions(deckEl, current) {
  const box = deckEl.querySelector("[data-ui-deck-actions]");
  if (!box) return;
  const own = current?.querySelector(":scope > template[data-ui-item-actions]");
  const source = own || deckEl.querySelector("template[data-ui-deck-default-actions]");
  const from = own ? `item:${current.dataset.key || ""}` : "deck";
  if (!source || box.dataset.uiFrom === from) return;
  box.replaceChildren(source.content.cloneNode(true));
  box.dataset.uiFrom = from;
}

/* "3 filed, 1 dropped": the outcomes the app recorded with deck.outcome(), in first-seen order. */
function tallyOf(items) {
  const counts = new Map();
  for (const it of items) if (it.dataset.uiOutcome) counts.set(it.dataset.uiOutcome, (counts.get(it.dataset.uiOutcome) || 0) + 1);
  return [...counts].map(([word, n]) => `${n} ${word}`).join(", ");
}

function moveDeck(deckEl, to) {
  const visible = visibleOf(deckEl);
  if (!visible.length) return false;
  const before = deckEl.dataset.uiReported;
  const from = Number(deckEl.dataset.uiIndex) || 0;
  if (deckEl.hasAttribute("data-ui-at-end")) {
    if (to === "next") return false;
    deckEl.removeAttribute("data-ui-at-end");
    if (to === "prev") {
      renderDeck(deckEl, { focus: true, before });
      return true;
    }
  }
  let index = to === "next" ? from + 1 : to === "prev" ? from - 1 : Number(to);
  if (to === "next" && index >= visible.length && deckEl.hasAttribute("data-ui-end-after-last")) {
    deckEl.setAttribute("data-ui-at-end", "");
    renderDeck(deckEl, { before });
    deckEl.querySelector("[data-ui-deck-end]")?.focus?.();
    return true;
  }
  index = clamp(Number.isFinite(index) ? index : 0, 0, visible.length - 1);
  if (index === from && deckEl.dataset.uiPos === keyOf(deckEl, visible[index])) return false;
  deckEl.dataset.uiIndex = String(index);
  deckEl.dataset.uiPos = keyOf(deckEl, visible[index]);
  renderDeck(deckEl, { focus: true, before });
  return true;
}

/* Phones: dock the action bar to the screen only while the current item fills it. */
function syncDock(deckEl) {
  const item = deckEl.querySelector("[data-ui-current]");
  const deckBox = deckEl.getBoundingClientRect();
  const itemTop = item ? item.getBoundingClientRect().top : deckBox.top;
  const docked = itemTop < innerHeight * 0.55 && deckBox.bottom > innerHeight;
  if (deckEl.hasAttribute("data-ui-docked") !== docked) deckEl.toggleAttribute("data-ui-docked", docked);
}

const syncDocks = () => document.querySelectorAll(DECK).forEach(syncDock);

function setFilter(deckEl, name) {
  deckEl.dataset.uiFilterActive = name;
  const keys = visibleOf(deckEl).map((it) => keyOf(deckEl, it));
  if (!keys.includes(deckEl.dataset.uiPos)) {
    deckEl.dataset.uiIndex = "0";
    delete deckEl.dataset.uiPos;
  }
  renderDeck(deckEl);
  emit(deckEl, "deck-filter", { deck: deck(deckEl), filter: name });
}

/**
 * A controller for one deck, read fresh from the DOM on every call.
 * The deck moves only through these calls or the reader's own input.
 */
export function deck(target) {
  const el = typeof target === "string" ? document.querySelector(`[data-ui-deck="${CSS.escape(target)}"]`) : target?.closest?.(DECK);
  if (!el) return null;
  return {
    el,
    next: () => moveDeck(el, "next"),
    prev: () => moveDeck(el, "prev"),
    go: (index) => moveDeck(el, index),
    goTo(key) {
      const index = visibleOf(el).findIndex((it) => keyOf(el, it) === String(key));
      return index >= 0 && moveDeck(el, index);
    },
    filter: (name) => setFilter(el, name),
    refresh: () => renderDeck(el),
    /** Record what happened to an item ("filed"); the end screen counts these. */
    outcome(key, word) {
      const item = itemsOf(el).find((it) => keyOf(el, it) === String(key));
      if (item) item.dataset.uiOutcome = word;
      renderDeck(el);
    },
    current() {
      const visible = visibleOf(el);
      const index = Number(el.dataset.uiIndex) || 0;
      const item = el.hasAttribute("data-ui-at-end") ? null : visible[index] || null; /* none on the end screen */
      return { item, key: item && keyOf(el, item), index, total: visible.length };
    },
  };
}

function modal(titleId, ...body) {
  const dlg = h("dialog", { class: "modal modal-bottom sm:modal-middle", "aria-labelledby": titleId },
    h("div", { class: "modal-box" }, ...body),
    h("form", { method: "dialog", class: "modal-backdrop" }, h("button", { tabindex: "-1" }, "Close")));
  dlg.addEventListener("close", () => dlg.remove(), { once: true });
  document.body.append(dlg);
  dlg.showModal();
  return dlg;
}

function openJump(deckEl) {
  const visible = visibleOf(deckEl);
  const index = Number(deckEl.dataset.uiIndex) || 0;
  const number = h("input", {
    class: "input", type: "number", inputmode: "numeric", min: 1, max: visible.length,
    value: index + 1, "aria-label": "Item number",
  });
  const list = h("ol", { class: "ac-deck-list" });
  visible.forEach((item, i) => {
    const title = item.dataset.title || item.querySelector("h2, h3")?.textContent.trim() || `Item ${i + 1}`;
    list.append(h("li", {}, h("button", { type: "button", class: "btn btn-ghost", "data-ui-jump-to": i, "aria-current": i === index ? "true" : false },
      h("span", { class: "ac-count" }, String(i + 1)), h("span", {}, title))));
  });
  const dlg = modal("ui-jump-title",
    h("div", { class: "ac-dialog-head" }, h("h2", { id: "ui-jump-title" }, deckEl.dataset.uiJumpTitle || "Go to item"),
      h("form", { method: "dialog" }, h("button", { class: "btn btn-ghost btn-sm", "aria-label": "Close" }, "×"))),
    h("form", { class: "ac-deck-jump", "data-ui-jump-form": true }, number, h("button", { class: "btn", type: "submit" }, "Go")),
    list);
  dlg.dataset.uiJumpDeck = deckEl.dataset.uiDeck || "";
  list.querySelector("[aria-current='true']")?.scrollIntoView({ block: "center" });
}

function jumpDeck(dlg, index) {
  const name = dlg.dataset.uiJumpDeck;
  const deckEl = (name && document.querySelector(`[data-ui-deck="${CSS.escape(name)}"]`)) || document.querySelector(DECK);
  dlg.close();
  if (deckEl) moveDeck(deckEl, index);
}

/* ------------------------------------------------------------- confirm */

/** Ask a yes/no question in a daisyUI modal. Resolves true only on the confirm button. */
export function confirmDialog({ title = "Are you sure?", body = "", confirm = "Confirm", cancel = "Cancel", danger = false } = {}) {
  return new Promise((resolve) => {
    const id = `ui-confirm-${Date.now()}`;
    const dlg = modal(id,
      h("h2", { id, class: "ac-dialog-title" }, title),
      body ? h("p", { class: "ac-muted" }, body) : null,
      h("form", { method: "dialog", class: "modal-action" },
        h("button", { class: "btn", value: "cancel" }, cancel),
        h("button", { class: danger ? "btn btn-error" : "btn btn-primary", value: "ok" }, confirm)));
    dlg.setAttribute("role", "alertdialog");
    dlg.addEventListener("close", () => resolve(dlg.returnValue === "ok"), { once: true });
  });
}

/* --------------------------------------------------------------- toast */

const TOAST_CLASSES = {
  ok: "alert alert-soft alert-success", warn: "alert alert-soft alert-warning",
  danger: "alert alert-soft alert-error", info: "alert alert-soft alert-info", neutral: "alert alert-soft",
};

/**
 * Show a short message. tone: ok | warn | danger | info | neutral. A danger
 * toast stays until dismissed; timeout 0 keeps any toast. With `undo`, the
 * toast carries an Undo button that calls it.
 */
export function toast(message, { tone = "neutral", timeout, undo } = {}) {
  let box = document.querySelector(".ac-toasts");
  if (!box) {
    box = h("div", { class: "toast toast-end toast-bottom ac-toasts", role: "status", "aria-live": "polite" });
    document.body.append(box);
  }
  const node = h("div", { class: TOAST_CLASSES[tone] || TOAST_CLASSES.neutral },
    h("span", {}, String(message)),
    undo ? h("button", { class: "btn btn-sm", type: "button", "data-ui-undo": true }, "Undo") : null,
    h("button", { class: "btn btn-ghost btn-sm", type: "button", "aria-label": "Dismiss", "data-ui-dismiss": true }, "×"));
  if (undo) node.addEventListener("click", (event) => {
    if (!event.target.closest("[data-ui-undo]")) return;
    node.remove();
    undo();
  });
  box.append(node);
  const ms = timeout ?? (tone === "danger" ? 0 : 6000);
  if (ms > 0) setTimeout(() => node.remove(), ms);
  return node;
}

/* --------------------------------------------------------------- theme */

export function getTheme() {
  const saved = store.get(THEME_KEY);
  return THEMES.includes(saved) ? saved : "auto";
}

/** "auto" follows the OS; "light" or "dark" pins it. Stored like Django admin does. */
export function setTheme(mode) {
  const value = THEMES.includes(mode) ? mode : "auto";
  document.documentElement.dataset.theme = value;
  store.set(THEME_KEY, value);
  syncTheme();
  emit(document.documentElement, "theme", { theme: value });
}

/* Django admin's order: from auto, go to the opposite of what the OS shows. */
function nextTheme() {
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  const order = dark ? ["auto", "light", "dark"] : ["auto", "dark", "light"];
  return order[(order.indexOf(getTheme()) + 1) % order.length];
}

const THEME_WORDS = { auto: "Auto", light: "Light", dark: "Dark" };

function syncTheme() {
  const mode = getTheme();
  for (const btn of document.querySelectorAll("[data-ui-theme-toggle]")) {
    setAttr(btn, "data-ui-theme-mode", mode);
    for (const label of btn.querySelectorAll("[data-ui-theme-label]")) setText(label, THEME_WORDS[mode]);
  }
  for (const btn of document.querySelectorAll("[data-ui-theme-set]")) {
    setAttr(btn, "aria-pressed", String(btn.dataset.uiThemeSet === mode));
  }
}

/* ---------------------------------------------------------- form errors */

/**
 * Show server-side validation errors on a form. Accepts { field: ["message"] },
 * Django's form.errors.get_json_data(), or FastAPI's 422 body ({ detail: [...] });
 * "__all__" (or an unknown field) shows as a notice above the form.
 */
export function showErrors(form, errors = {}) {
  clearErrors(form);
  const byField = Array.isArray(errors.detail)
    ? errors.detail.reduce((acc, e) => {
        const name = String((e.loc || []).at(-1) ?? "__all__");
        (acc[name] ||= []).push(e.msg);
        return acc;
      }, {})
    : errors;
  let first = null;
  const general = [];
  for (const [name, list] of Object.entries(byField)) {
    const messages = [].concat(list).map((m) => (typeof m === "string" ? m : m?.message)).filter(Boolean);
    if (!messages.length) continue;
    let control = name === "__all__" ? null : form.elements.namedItem(name);
    if (control instanceof RadioNodeList) control = control[0];
    if (!control) {
      general.push(...messages);
      continue;
    }
    const id = `${control.id || `${form.id || "form"}-${name}`}-error`;
    const out = h("p", { class: "ac-error", id, "data-ui-error": true }, messages.join(" "));
    const field = control.closest(".ac-field");
    (field || control.parentElement).append(out);
    field?.setAttribute("data-ui-invalid", "");
    control.setAttribute("aria-invalid", "true");
    control.setAttribute("data-ui-invalid", "");
    control.setAttribute("aria-describedby", `${control.getAttribute("aria-describedby") || ""} ${id}`.trim());
    first ||= control;
  }
  if (general.length) {
    form.prepend(h("div", { class: "alert alert-soft alert-error ac-notice", role: "alert", "data-ui-error": true },
      h("span", { class: "ac-glyph", "aria-hidden": "true" }, "✕"), h("div", { class: "ac-notice-body" }, general.join(" "))));
  }
  first?.focus();
}

export function clearErrors(form) {
  for (const node of form.querySelectorAll("[data-ui-error]")) node.remove();
  for (const control of form.querySelectorAll("[data-ui-invalid]")) {
    const ids = (control.getAttribute("aria-describedby") || "").split(/\s+/).filter((id) => id && !id.endsWith("-error"));
    if (control.matches("input, select, textarea")) {
      if (ids.length) control.setAttribute("aria-describedby", ids.join(" "));
      else control.removeAttribute("aria-describedby");
      control.removeAttribute("aria-invalid");
    }
    control.removeAttribute("data-ui-invalid");
  }
}

/* ----------------------------------------------------------- templates */

/*
 * The same link check as the server's (registry.safe_url): http, https, mailto, a relative path,
 * "#..." or "?..."; the scheme read without case, whitespace or control characters; never "//host".
 * Returns the link, or null when it must not be used.
 */
const URL_SCHEMES = new Set(["http", "https", "mailto"]);
/* The same class as registry._NOISE: controls, spaces and the byte-order mark. */
const LINK_NOISE = "[\\u0000-\\u0020\\u007f-\\u009f\\u00a0\\u1680\\u2000-\\u200b\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff]";
const NOISE = new RegExp(LINK_NOISE, "g");
const EDGES = new RegExp(`^${LINK_NOISE}+|${LINK_NOISE}+$`, "g");
export function safeUrl(value) {
  const text = String(value ?? "").replace(EDGES, "");
  const probe = text.replace(NOISE, "").toLowerCase().replace(/\\/g, "/");
  if (probe.startsWith("//")) return null;
  const scheme = /^([a-z][a-z0-9+.-]*):/.exec(probe);
  if (scheme && !URL_SCHEMES.has(scheme[1])) return null;
  return text;
}

/*
 * Attributes fill() may set from data: id, title, value, name, alt, aria-* and the project's own
 * data-*, never ac-ui's or htmx's (data-ui-*, data-hx-*), a handler, a style, a link or a source.
 */
const FILL_ATTR = /^(id|title|value|name|alt|aria-[a-z]+|data-(?!(ui|hx)(-|$))[a-z0-9-]+)$/;

/**
 * Fill a server-rendered <template data-ui-template="name"> with data: every
 * [data-ui-field="key"] gets data[key] as text, every [data-ui-href="key"] an
 * href (http, https or relative only). Returns the filled fragment.
 */
export function fill(template, data = {}) {
  const tpl = typeof template === "string" ? document.querySelector(`template[data-ui-template="${CSS.escape(template)}"]`) : template;
  if (!tpl) throw new Error(`no template ${template}`);
  const fragment = tpl.content.cloneNode(true);
  for (const node of fragment.querySelectorAll("[data-ui-if]")) if (!data[node.dataset.uiIf]) node.remove();
  for (const node of fragment.querySelectorAll("[data-ui-unless]")) if (data[node.dataset.uiUnless]) node.remove();
  for (const node of fragment.querySelectorAll("[data-ui-field]")) node.textContent = data[node.dataset.uiField] ?? "";
  for (const node of fragment.querySelectorAll("[data-ui-attr]")) {
    for (const pair of node.dataset.uiAttr.split(",")) {
      const [name, key] = pair.split(":").map((part) => part.trim());
      if (FILL_ATTR.test(name) && key in data) node.setAttribute(name, String(data[key] ?? ""));
    }
  }
  for (const node of fragment.querySelectorAll("[data-ui-href]")) {
    const url = data[node.dataset.uiHref] ? safeUrl(data[node.dataset.uiHref]) : null;
    if (url) node.setAttribute("href", url);
    else node.removeAttribute("href");
  }
  return fragment;
}

/* -------------------------------------------------------- sorting, log */

function cellKey(row, index) {
  const cell = row.children[index];
  const raw = (cell?.dataset.sort ?? cell?.textContent ?? "").trim();
  /* "1,240.50 EUR", "+2.4%" and "−1.1" count as numbers; give data-sort for anything else. */
  if (!/^[+\-−▲▼]?\s*[+\-−]?[\d.,\s]+(%|\s*[a-z]{1,4})?$/i.test(raw)) return raw.toLowerCase();
  return Number(raw.replace(/−/g, "-").replace(/[^\d.-]/g, ""));
}

function sortBy(th) {
  const table = th.closest("table");
  const index = [...th.parentElement.children].indexOf(th);
  const direction = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
  for (const other of th.parentElement.children) other.removeAttribute("aria-sort");
  th.setAttribute("aria-sort", direction);
  for (const body of table.tBodies) {
    const rows = [...body.rows].sort((a, b) => {
      const x = cellKey(a, index);
      const y = cellKey(b, index);
      const order = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), undefined, { numeric: true });
      return direction === "ascending" ? order : -order;
    });
    body.append(...rows);
  }
  emit(table, "sort", { column: index, direction });
}

/* A log follows its end only while the reader is at the end. */
const follows = new Map();
const atEnd = (el) => el.scrollHeight - el.scrollTop - el.clientHeight < 8;

function initLog(log) {
  if (!log.dataset.uiFollow) log.dataset.uiFollow = follows.get(log.id) || "on";
  if (log.dataset.uiFollow === "on" && !atEnd(log)) log.scrollTop = log.scrollHeight;
  syncLog(log);
}

function setFollow(log, on) {
  log.dataset.uiFollow = on ? "on" : "off";
  if (log.id) follows.set(log.id, log.dataset.uiFollow);
  if (on) log.scrollTop = log.scrollHeight;
  syncLog(log);
}

function syncLog(log) {
  if (!log.id) return;
  for (const b of document.querySelectorAll(`[data-ui-log-follow="${CSS.escape(log.id)}"]`)) setAttr(b, "aria-pressed", String(log.dataset.uiFollow === "on"));
  for (const b of document.querySelectorAll(`[data-ui-log-wrap="${CSS.escape(log.id)}"]`)) setAttr(b, "aria-pressed", String(log.hasAttribute("data-ui-wrap")));
}

function onScroll(event) {
  if (event.target === document) return void syncDocks();
  const log = event.target;
  if (!(log instanceof Element) || !log.matches("[data-ui-log]")) return;
  const on = atEnd(log);
  if ((log.dataset.uiFollow === "on") !== on) setFollow(log, on);
}

/* ------------------------------------------------- copy, files, walker */

async function copyFrom(btn) {
  let target = null;
  try {
    target = btn.dataset.uiCopy ? document.querySelector(btn.dataset.uiCopy) : null;
  } catch {
    target = null;
  }
  const text = btn.dataset.uiCopyText ?? target?.innerText ?? "";
  try {
    await navigator.clipboard.writeText(text);
    toast(btn.dataset.uiCopyDone || "Copied", { tone: "ok" });
  } catch {
    if (target) getSelection().selectAllChildren(target);
    toast("Copying is blocked here: the text is selected, copy it with the keyboard", { tone: "info" });
  }
}

function previewFiles(input) {
  const zone = input.closest("[data-ui-dropzone]");
  const out = zone?.querySelector("[data-ui-dropzone-preview]");
  const files = [...input.files];
  if (out) {
    for (const img of out.querySelectorAll("img[src^='blob:']")) URL.revokeObjectURL(img.src);
    out.replaceChildren(...files.map((file) => h("li", {},
      file.type.startsWith("image/") ? h("img", { src: URL.createObjectURL(file), alt: "" }) : null,
      h("span", { class: "ac-file-name", title: file.name }, file.name))));
  }
  emit(zone || input, "files", { files, input });
}

/*
 * A computer's webcam in the page: live view, Snap, then Retake / Use this photo / Cancel.
 * "Use this photo" puts a File in the input and fires change, like choosing a file.
 */
async function openCamera(input) {
  if (!input) return;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
  } catch {
    input.click(); /* no camera or no permission: the file picker */
    return;
  }
  const video = h("video", { autoplay: true, playsinline: true, muted: true, "aria-label": "Camera view" });
  video.srcObject = stream;
  const still = h("canvas", { hidden: true, "aria-label": "The photo" });
  const snap = h("button", { class: "btn btn-primary", type: "button" }, "Snap");
  const retake = h("button", { class: "btn", type: "button", hidden: true }, "Retake");
  const use = h("button", { class: "btn btn-primary", type: "button", hidden: true }, "Use this photo");
  const cancel = h("button", { class: "btn btn-ghost", type: "button" }, "Cancel");
  const dlg = modal("ui-camera-title",
    h("h2", { id: "ui-camera-title", class: "ac-dialog-title" }, "Take a picture"),
    h("div", { class: "ac-camera" }, video, still),
    h("div", { class: "modal-action" }, cancel, retake, snap, use));
  const stop = () => stream.getTracks().forEach((track) => track.stop());
  dlg.addEventListener("close", stop, { once: true });
  const shown = (photo) => {
    video.hidden = photo; still.hidden = !photo;
    snap.hidden = photo; retake.hidden = !photo; use.hidden = !photo;
  };
  snap.addEventListener("click", () => {
    still.width = video.videoWidth || 640;
    still.height = video.videoHeight || 480;
    still.getContext("2d").drawImage(video, 0, 0, still.width, still.height);
    shown(true);
  });
  retake.addEventListener("click", () => shown(false));
  cancel.addEventListener("click", () => dlg.close());
  use.addEventListener("click", () => still.toBlob((blob) => {
    const files = new DataTransfer();
    files.items.add(new File([blob], `photo-${files.items.length + 1}.jpg`, { type: "image/jpeg" }));
    input.files = files.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    dlg.close();
  }, "image/jpeg", 0.9));
}

function syncCameras() {
  const able = matchMedia("(pointer: fine)").matches && Boolean(navigator.mediaDevices?.getUserMedia);
  for (const button of document.querySelectorAll("[data-ui-camera]")) if (button.hidden === able) button.hidden = !able;
}

/* Previous / Next walk the items marked [data-ui-attention]; hidden when none are. */
let walkIndex = -1; /* nothing visited yet */
function syncWalker() {
  const found = document.querySelectorAll("[data-ui-attention]");
  walkIndex = Math.min(walkIndex, found.length - 1);
  for (const walker of document.querySelectorAll("[data-ui-walker]")) {
    if (walker.hidden !== (found.length === 0)) walker.hidden = found.length === 0;
    const text = walkIndex >= 0 ? `${walkIndex + 1} of ${found.length}` : `${found.length} to check`;
    for (const out of walker.querySelectorAll("[data-ui-walker-position]")) setText(out, text);
  }
}

function walk(step) {
  const found = [...document.querySelectorAll("[data-ui-attention]")];
  if (!found.length) return;
  walkIndex = walkIndex < 0 ? (step > 0 ? 0 : found.length - 1) : (walkIndex + step + found.length) % found.length;
  const target = found[walkIndex];
  if (!target.hasAttribute("tabindex") && !target.matches("a, button, input, select, textarea")) target.setAttribute("tabindex", "-1");
  target.focus();
  target.scrollIntoView({ block: "nearest" });
  syncWalker();
}

function syncStatus() {
  for (const el of document.querySelectorAll("[data-ui-offline]")) el.hidden = navigator.onLine;
}

/*
 * Diagrams: a page that loads mermaid (ac-ui does not) gets them themed with the tokens. A diagram is
 * drawn only once it has a width: one in a closed dialog, or swapped into a panel before it opens, is
 * drawn when it shows (a ResizeObserver sees it get a box). Mermaid draws one diagram at a time, so the
 * drawings queue. A diagram is drawn again on a theme change, and pending ones are drawn when mermaid
 * arrives after this module (a deferred script): on DOMContentLoaded, on load, and after every swap.
 * The drawing keeps its natural size, so a narrow panel scrolls it instead of shrinking its text.
 */
let diagramRun = 0;
let diagramQueue = Promise.resolve();
const watchedDiagrams = new WeakSet();
const diagramSizes = typeof ResizeObserver === "function"
  ? new ResizeObserver((entries) => {
    for (const entry of entries) {
      const node = entry.target.querySelector("[data-ui-diagram='mermaid']");
      if (node && entry.contentRect.width > 0) queueDiagram(node);
    }
  })
  : null;

const hasWidth = (node) => node.isConnected && node.getClientRects().length > 0 && (node.parentElement?.clientWidth || 0) > 0;

function drawDiagrams(root = document, { force = false } = {}) {
  for (const node of root.querySelectorAll("[data-ui-diagram='mermaid']")) {
    if (force) delete node.dataset.uiDrawn;
    if (!watchedDiagrams.has(node)) {
      watchedDiagrams.add(node);
      diagramSizes?.observe(node.parentElement || node);
    }
    queueDiagram(node);
  }
}

function queueDiagram(node) {
  if (!window.mermaid || node.dataset.uiDrawn === getTheme() || node.dataset.uiQueued || !hasWidth(node)) return;
  node.dataset.uiQueued = "";
  diagramQueue = diagramQueue
    .then(() => drawDiagram(node))
    .catch(() => {})
    .finally(() => delete node.dataset.uiQueued);
}

function themeMermaid(mermaid) {
  const css = getComputedStyle(document.documentElement);
  const probe = h("span", { hidden: true });
  document.body.append(probe);
  const resolve = (name) => {
    probe.style.color = `var(${name})`;
    return getComputedStyle(probe).color;
  };
  mermaid.initialize({
    startOnLoad: false, theme: "base", securityLevel: "strict", fontFamily: css.getPropertyValue("--ui-font").trim(),
    themeVariables: {
      background: resolve("--ui-surface"), primaryColor: resolve("--ui-surface-2"), primaryTextColor: resolve("--ui-ink"),
      primaryBorderColor: resolve("--ui-line"), lineColor: resolve("--ui-ink-muted"), textColor: resolve("--ui-ink"),
    },
  });
  probe.remove();
}

async function drawDiagram(node) {
  const mermaid = window.mermaid;
  if (!mermaid || !hasWidth(node) || node.dataset.uiDrawn === getTheme()) return;
  const source = (node.dataset.uiSource || "").trim();
  if (!source) return;
  themeMermaid(mermaid);
  diagramRun += 1;
  const { svg } = await mermaid.render(`ui-diagram-${diagramRun}`, source);
  /* mermaid's output, drawn with securityLevel "strict"; the page's own policy is the second guard. */
  const drawing = new DOMParser().parseFromString(svg, "image/svg+xml").documentElement;
  const box = drawing.viewBox?.baseVal;
  if (box?.width) {
    drawing.setAttribute("width", String(Math.ceil(box.width)));
    drawing.setAttribute("height", String(Math.ceil(box.height)));
    drawing.style.removeProperty("max-width");
  }
  node.replaceChildren(drawing);
  node.dataset.uiDrawn = getTheme();
}

/* -------------------------------------------------------- morph guard */

const UI_STATE = ".tab, .drawer-toggle, .modal-toggle, .theme-controller, [data-ui-state]";
const touched = new WeakSet();

/**
 * Keep the reader's state through an idiomorph swap: open details and dialogs,
 * checked UI-state inputs (radio tabs, toggles), the focused field's value, any
 * field the reader edited since the last submit, everything under [data-ui-keep],
 * a deck's place and what the JS writes into it (count, progress, tally). Wraps
 * the existing callbacks instead of replacing them.
 */
/* What the JS keeps on a deck and its items: the reader's place, never the server's (start=) again. */
const DECK_STATE = new Set([
  "data-ui-ready", "data-ui-current", "data-ui-pos", "data-ui-index", "data-ui-filter-active", "data-ui-at-end",
  "data-ui-outcome", "data-ui-reported", "data-ui-docked", "data-ui-finished", "tabindex",
]);

/* What the JS writes into a deck: kept as it is through a swap (never blank) until the JS writes it again. */
const DECK_OUTPUT = "[data-ui-deck-count], [data-ui-deck-progress], [data-ui-deck-tally], [data-ui-filter-count]";

function keepsAttribute(name, node) {
  if (node.closest?.("[data-ui-keep]")) return true;
  if (DECK_STATE.has(name) && node.matches?.("[data-ui-deck], [data-ui-deck-item]")) return true;
  if (name === "open" && (node instanceof HTMLDetailsElement || node instanceof HTMLDialogElement)) return true;
  const field = node instanceof HTMLInputElement || node instanceof HTMLTextAreaElement || node instanceof HTMLSelectElement;
  if (!field) return false;
  if (name === "checked" && node.matches(UI_STATE)) return true;
  if ((name === "value" || name === "checked" || name === "selected") && (node === document.activeElement || touched.has(node))) return true;
  return false;
}

export function installMorphGuard(Idiomorph = window.Idiomorph) {
  if (!Idiomorph?.defaults?.callbacks || Idiomorph.defaults.callbacks.acUiGuard) return false;
  const callbacks = Idiomorph.defaults.callbacks;
  const previous = callbacks.beforeAttributeUpdated;
  callbacks.beforeAttributeUpdated = function (name, node, mutation) {
    if (keepsAttribute(name, node)) return false;
    return previous ? previous.call(this, name, node, mutation) : undefined;
  };
  const previousNode = callbacks.beforeNodeMorphed;
  callbacks.beforeNodeMorphed = function (oldNode, newNode) {
    if (oldNode instanceof Element && oldNode.matches(DECK_OUTPUT)) return false;
    return previousNode ? previousNode.call(this, oldNode, newNode) : undefined;
  };
  callbacks.acUiGuard = true;
  return true;
}

/* -------------------------------------------------------- delegation */

function onClick(event) {
  const t = event.target;
  if (!(t instanceof Element)) return;

  const confirmEl = t.closest("[data-ui-confirm]");
  if (confirmEl) {
    if (confirmEl.dataset.uiConfirmed) {
      delete confirmEl.dataset.uiConfirmed;
    } else {
      event.preventDefault();
      event.stopPropagation();
      confirmDialog({
        title: confirmEl.dataset.uiConfirm,
        body: confirmEl.dataset.uiConfirmBody || "",
        confirm: confirmEl.dataset.uiConfirmOk || confirmEl.textContent.trim() || "Confirm",
        danger: confirmEl.classList.contains("btn-error"),
      }).then((ok) => {
        if (!ok) return;
        confirmEl.dataset.uiConfirmed = "1";
        confirmEl.click();
      });
      return;
    }
  }

  const hit = (sel) => t.closest(sel);
  const deckEl = t.closest(DECK);
  if (deckEl) {
    if (hit("[data-ui-deck-prev]")) return void moveDeck(deckEl, "prev");
    if (hit("[data-ui-deck-next]")) return void moveDeck(deckEl, "next");
    if (hit("[data-ui-deck-jump]")) return void openJump(deckEl);
    const chip = hit("[data-ui-filter]");
    if (chip) return void setFilter(deckEl, chip.dataset.uiFilter);
    const action = hit("[data-ui-deck-action]");
    if (action) {
      const { item, key, index, total } = deck(deckEl).current();
      return void emit(deckEl, "deck-action", { action: action.dataset.uiDeckAction, deck: deck(deckEl), item, key, index, total });
    }
  }

  if (deckEl && hit("[data-ui-deck-back]")) return void moveDeck(deckEl, "prev");
  const place = hit("[data-ui-place]");
  if (place) {
    for (const link of place.closest("ul").querySelectorAll("a")) {
      const on = link === place;
      link.classList.toggle("menu-active", on);
      if (on) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
  }
  const camera = hit("[data-ui-camera]");
  if (camera) return void openCamera(document.getElementById(camera.dataset.uiCamera));
  const jumpTo = hit("[data-ui-jump-to]");
  if (jumpTo) return void jumpDeck(jumpTo.closest("dialog"), Number(jumpTo.dataset.uiJumpTo));
  const opener = hit("[data-ui-open]");
  if (opener) return void document.getElementById(opener.dataset.uiOpen)?.showModal();
  const dismiss = hit("[data-ui-dismiss]");
  if (dismiss) return void dismiss.closest(".alert")?.remove();
  if (hit("[data-ui-theme-toggle]")) return void setTheme(nextTheme());
  const themeSet = hit("[data-ui-theme-set]");
  if (themeSet) return void setTheme(themeSet.dataset.uiThemeSet);
  const sorter = hit("table[data-ui-sort] th .ac-sort");
  if (sorter) return void sortBy(sorter.closest("th"));
  const copy = hit("[data-ui-copy], [data-ui-copy-text]");
  if (copy) return void copyFrom(copy);
  const step = hit("[data-ui-walker-step]");
  if (step) return void walk(Number(step.dataset.uiWalkerStep) || 1);
  const follow = hit("[data-ui-log-follow]");
  if (follow) {
    const log = document.getElementById(follow.dataset.uiLogFollow);
    return void (log && setFollow(log, log.dataset.uiFollow !== "on"));
  }
  const wrap = hit("[data-ui-log-wrap]");
  if (wrap) {
    const log = document.getElementById(wrap.dataset.uiLogWrap);
    log?.toggleAttribute("data-ui-wrap");
    return void (log && syncLog(log));
  }
}

function onKey(event) {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
  const t = event.target instanceof Element ? event.target : document.body;
  /* A clickable card answers Enter and Space like a button. */
  if ((event.key === "Enter" || event.key === " ") && t.matches("[data-ui-card]")) {
    event.preventDefault();
    t.click();
    return;
  }
  if (event.key === "Enter" && !event.shiftKey && t.matches("textarea[data-ui-enter-submits]")) {
    event.preventDefault();
    t.form?.requestSubmit();
    return;
  }
  if (t.closest(TYPING) || t.closest("[data-ui-nokeys]") || document.querySelector("dialog[open]")) return;
  const deckEl = t.closest(DECK) || document.querySelector(`${DECK}:not([data-ui-keys="off"])`);
  if (!deckEl || deckEl.dataset.uiKeys === "off" || !deckEl.offsetParent) return;
  const exit = event.key === "Escape" && deckEl.dataset.uiEscape ? safeUrl(deckEl.dataset.uiEscape) : null;
  if (exit) {
    event.preventDefault();
    emit(deckEl, "deck-escape", { deck: deck(deckEl) });
    window.location.assign(exit);
    return;
  }
  const dir = { ArrowRight: "next", j: "next", ArrowLeft: "prev", k: "prev" }[event.key];
  if (dir) {
    event.preventDefault();
    moveDeck(deckEl, dir);
    return;
  }
  const answer = event.key.length === 1 && deckEl.querySelector(`[data-ui-deck-actions] [data-ui-key="${CSS.escape(event.key.toLowerCase())}"]`);
  if (answer && !answer.disabled) {
    event.preventDefault();
    answer.click();
  }
}

let swipe = null;

function onTouchStart(event) {
  const t = event.target instanceof Element ? event.target : null;
  const deckEl = t?.closest(DECK);
  if (!deckEl || event.touches.length !== 1 || t.closest(`${TYPING}, [data-ui-noswipe]`)) {
    swipe = null;
    return;
  }
  const p = event.touches[0];
  swipe = { deckEl, x: p.clientX, y: p.clientY, at: Date.now() };
}

function onTouchEnd(event) {
  if (!swipe) return;
  const p = event.changedTouches[0];
  const dx = p.clientX - swipe.x;
  const dy = p.clientY - swipe.y;
  const { deckEl, at } = swipe;
  swipe = null;
  if (Date.now() - at > 800 || Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
  moveDeck(deckEl, dx < 0 ? "next" : "prev");
}

function onSubmit(event) {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  if (form.hasAttribute("data-ui-jump-form")) {
    event.preventDefault();
    const n = Number(form.querySelector("input")?.value);
    if (Number.isFinite(n)) jumpDeck(form.closest("dialog"), n - 1);
    return;
  }
  for (const control of form.elements) touched.delete(control);
}

function onEdit(event) {
  const t = event.target;
  if (t instanceof HTMLInputElement || t instanceof HTMLTextAreaElement || t instanceof HTMLSelectElement) touched.add(t);
  const fold = t instanceof Element ? t.closest("[data-ui-fold]") : null;
  if (fold) syncFolds((sel) => [fold].filter((el) => el.matches(sel)));
  if (event.type === "change" && t instanceof HTMLInputElement && t.type === "file" && t.closest("[data-ui-dropzone]")) previewFiles(t);
}

function onDrag(event) {
  const zone = event.target instanceof Element ? event.target.closest("[data-ui-dropzone]") : null;
  if (zone) zone.toggleAttribute("data-ui-dragover", event.type === "dragenter" || event.type === "dragover");
}

/* A click on a link, button or field inside a clickable card is that control's, not the card's request. */
const INTERACTIVE = "a, button, input, select, textarea, label, summary, [data-ui-stop]";
function onBeforeRequest(event) {
  const card = event.detail?.elt;
  const origin = event.detail?.requestConfig?.triggeringEvent?.target;
  if (!(card instanceof Element) || !card.matches("[data-ui-card]") || !(origin instanceof Element)) return;
  const control = origin.closest(INTERACTIVE);
  if (control && control !== card && card.contains(control)) event.preventDefault();
}

/* Closing a panel empties what was swapped into it, so the next open shows no stale content. */
function onDialogClose(event) {
  const dlg = event.target;
  if (!(dlg instanceof HTMLDialogElement) || !dlg.hasAttribute("data-ui-panel")) return;
  for (const target of dlg.querySelectorAll("[data-ui-panel-target]")) target.replaceChildren();
}

/* An HTMX swap into a side panel or dialog opens it. */
function onAfterSwap(event) {
  const target = event.detail?.target;
  const dlg = target?.closest?.("dialog[data-ui-panel]");
  if (dlg && !dlg.open && target.textContent.trim()) dlg.showModal();
}

/*
 * A dialog that is open but not modal (its open attribute kept through a morph, or written by the
 * server) sits in the page under the sticky header; reopened as a modal it covers everything.
 */
function promoteDialogs(find) {
  for (const dlg of find("dialog.modal[open]")) {
    if (dlg.matches(":modal")) continue;
    dlg.close();
    dlg.showModal();
  }
}

/* A folded filter bar says what it filters by: the chosen values, after its label. */
function syncFolds(find) {
  for (const fold of find("[data-ui-fold]")) {
    const out = fold.querySelector("[data-ui-fold-current]");
    if (!out) continue;
    const chosen = [...fold.querySelectorAll("input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select")]
      .map((field) => (field instanceof HTMLSelectElement ? (field.value ? field.selectedOptions[0]?.textContent : "") : field.value).trim())
      .concat([...fold.querySelectorAll("input:checked")].map((field) => field.closest("label")?.textContent.trim() || field.value))
      .filter(Boolean);
    setText(out, chosen.length ? `: ${chosen.join(", ")}` : "");
  }
}

/* ---------------------------------------------------------------- init */

const WIDE = "(min-width: 40rem)";

/**
 * Enhance everything under root (an element or the document). Safe to call
 * any number of times, on any fragment, after any swap.
 */
export function init(root = document) {
  const scope = root?.querySelectorAll ? root : document;
  const find = (sel) => [...(scope.matches?.(sel) ? [scope] : []), ...scope.querySelectorAll(sel)];
  find(DECK).forEach(initDeck);
  find(DECK).forEach(syncDock);
  find("[data-ui-log]").forEach(initLog);
  if (matchMedia(WIDE).matches) for (const fold of find("details[data-ui-fold]:not([open])")) fold.open = true;
  for (const note of find("[data-ui-toast]")) {
    toast(note.textContent.trim(), { tone: note.dataset.uiToast });
    note.remove();
  }
  installMorphGuard();
  syncTheme();
  syncWalker();
  syncStatus();
  syncCameras();
  syncFolds(find);
  promoteDialogs(find);
  drawDiagrams(scope);
  document.dispatchEvent(new CustomEvent("ui:init", { detail: { root: scope } }));
}

let pending = false;
function schedule(records) {
  const relevant = records.some((r) =>
    r.type === "attributes"
      ? r.target.isConnected && !r.target.hasAttribute("data-ui-ready")
      : [...r.addedNodes, ...r.removedNodes].some((n) => n.nodeType === Node.ELEMENT_NODE && !n.closest?.(".ac-toasts, dialog")));
  if (pending || !relevant) return;
  pending = true;
  requestAnimationFrame(() => {
    pending = false;
    init(document);
  });
}

function start() {
  if (window.acUi?.started) return;
  document.addEventListener("click", onClick, true);
  document.addEventListener("keydown", onKey);
  document.addEventListener("touchstart", onTouchStart, { passive: true });
  document.addEventListener("touchend", onTouchEnd, { passive: true });
  document.addEventListener("submit", onSubmit);
  document.addEventListener("input", onEdit);
  document.addEventListener("change", onEdit);
  document.addEventListener("scroll", onScroll, { capture: true, passive: true });
  document.addEventListener("ui:theme", () => drawDiagrams(document, { force: true }));
  /* mermaid may arrive after this module (a deferred script): draw what waits once it is there. */
  for (const type of ["DOMContentLoaded", "load"]) window.addEventListener(type, () => drawDiagrams(document));
  for (const type of ["online", "offline"]) window.addEventListener(type, syncStatus);
  window.addEventListener("resize", syncDocks, { passive: true });
  for (const type of ["dragenter", "dragover", "dragleave", "drop"]) document.addEventListener(type, onDrag);
  document.addEventListener("htmx:afterSwap", onAfterSwap);
  document.addEventListener("htmx:beforeRequest", onBeforeRequest);
  document.addEventListener("close", onDialogClose, true);
  for (const type of ["htmx:load", "htmx:afterSettle"]) {
    document.addEventListener(type, (event) => init(event.detail?.elt || event.target));
  }
  /* A morph that strips data-ui-ready, or adds nodes, triggers a re-init. */
  new MutationObserver(schedule).observe(document.documentElement, {
    subtree: true, childList: true, attributes: true, attributeFilter: ["data-ui-ready"],
  });
  window.acUi.started = true;
  init(document);
}

const api = { init, deck, toast, confirmDialog, setTheme, getTheme, showErrors, clearErrors, fill, safeUrl, installMorphGuard };
window.acUi = Object.assign(window.acUi || {}, api);

/* Apply a remembered theme now, for pages without the no-flash line in <head>. */
if (getTheme() !== "auto") document.documentElement.dataset.theme = getTheme();

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, { once: true });
else start();

export default api;
