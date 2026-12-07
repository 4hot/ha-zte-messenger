import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

const src = readFileSync(
  new URL("../custom_components/zte_sms_messenger/frontend/zte-sms-messenger.js", import.meta.url),
  "utf8",
);
const css = src.split("<style>")[1].split("</style>")[0];

function harness() {
  let Panel;
  const bindings = {};
  class HTMLElementStub {
    attachShadow() {
      this.shadowRoot = { querySelector: () => null };
      return this.shadowRoot;
    }
  }
  runInNewContext(src + "\nexports.icons = SMS_ICONS; exports.delivery = deliveryVisual;", {
    HTMLElement: HTMLElementStub,
    customElements: {
      get: () => undefined,
      define: (_name, component) => { Panel = component; },
    },
    requestAnimationFrame: () => 0,
    exports: bindings,
    Date,
    Intl,
  });
  const panel = new Panel();
  const box = { innerHTML: "", scrollTop: 0, scrollHeight: 1000, clientHeight: 500 };
  const dom = {
    "#chat-head": { innerHTML: "" },
    "#messages": box,
    "#compose": { hidden: true },
    "#draft": { value: "" },
    "#threads": { innerHTML: "" },
  };
  panel.shadowRoot.querySelector = (selector) => dom[selector] || null;
  panel._entryId = "test-router";
  panel._selected = "+48123456789";
  panel._renderCounter = () => {};
  return { panel, box, dom, bindings };
}

test("all seven bundled Streamline Freehand icons are used offline", () => {
  const { bindings } = harness();
  assert.deepEqual(
    Object.keys(bindings.icons).sort().join(","),
    ["pending", "warning", "success", "delete", "send", "incoming", "mailbox"].sort().join(","),
  );
  for (const [name, markup] of Object.entries(bindings.icons)) {
    assert.ok(markup.includes('viewBox="0 0 24 24"'), name);
    assert.ok(markup.includes('fill="currentColor"'), name);
    assert.ok(markup.includes('fill="#0c6fff"'), name);
    assert.ok(!markup.includes("<img") && !markup.includes("<script") && !markup.includes("href="), name);
  }
  const interpolation = String.fromCharCode(36) + "{";
  assert.ok(src.includes(interpolation + "SMS_ICONS.mailbox}</div><strong>SMS Messenger"));
  assert.ok(src.includes('aria-label="Отправить SMS">' + interpolation + "SMS_ICONS.send}"));
  assert.ok(src.includes(interpolation + "SMS_ICONS.incoming}<span>" + interpolation + "group.unread}"));
  assert.ok(src.includes('aria-label="Удалить SMS">' + interpolation + "SMS_ICONS.delete}"));
  assert.match(src, /CC BY 4\.0/);
});


test("delete button hover stays transparent without a dark background", () => {
  const base = css.match(/\.msg-delete\{([^}]+)\}/)?.[1];
  const hover = css.match(/\.msg-delete:hover\{([^}]+)\}/)?.[1];
  assert.ok(base?.includes("background:transparent"), "Default button must be transparent");
  assert.ok(hover?.includes("background:transparent"), "Hover must be transparent");
  assert.ok(!hover?.includes("var(--sms-bg)"), "Hover must not paint message background");
  assert.match(
    css,
    /\.msg-delete:focus-visible\{outline:2px solid var\(--sms-accent\);outline-offset:1px\}/,
  );
});

test("heading icon uses exact envelope-paper-document SVG instead of mailbox-post-1", () => {
  const { bindings } = harness();
  const icon = bindings.icons.mailbox;
  assert.ok(icon.includes('sms-icon-mailbox'));
  assert.ok(icon.includes('d="m20.37.632l-5.297'), "Expected envelope-paper-document vector");
  assert.ok(!icon.includes('d="M15.66 12.02'), "Old mailbox-post-1 vector remains");
  assert.ok(icon.includes('fill="currentColor"'));
  assert.ok(icon.includes('fill="#0c6fff"'));
});

test("only a ZTE sent-box record confirms sending", () => {
  const delivery = harness().bindings.delivery;
  assert.equal(delivery({ direction: "in", status: "received_unread_router" }), null);
  assert.equal(delivery({ direction: "out", status: "sending" }).kind, "pending");
  assert.equal(delivery({ direction: "out", status: "sent_to_modem" }).kind, "pending");
  assert.equal(delivery({ direction: "out", status: "sent_router" }).kind, "pending");
  assert.equal(
    delivery({ direction: "out", status: "sent_router", router_key: "zte:1:101:date" }).kind,
    "success",
  );
  for (const status of ["unknown", "unconfirmed_router", "failed_router", "draft_router"]) {
    assert.equal(delivery({ direction: "out", status }).kind, "warning", status);
  }
  assert.match(
    delivery({ direction: "out", status: "sent_router", router_key: "zte:1:101:date" }).title,
    /не отчёт о доставке/,
  );
});

test("outbound statuses appear between time and delete, never over SMS", () => {
  const { panel, box } = harness();
  const states = [
    { status: "sending", expected: "pending" },
    { status: "sent_to_modem", expected: "pending" },
    { status: "unconfirmed_router", expected: "warning" },
    { status: "failed_router", expected: "warning" },
    { status: "sent_router", router_key: "zte:1:111", expected: "success" },
    { status: "unknown", expected: "warning" },
    { status: "received_unread_router", direction: "in", expected: null },
  ];
  panel._threads = () => [{
    number: panel._selected,
    name: "Synthetic",
    messages: states.map((state, index) => ({
      id: "test-" + index,
      direction: state.direction ?? "out",
      status: state.status,
      router_key: state.router_key ?? null,
      text: index === 0 ? "Test" : (index === 6 ? "Новое SMS" : "Message " + index),
      date: "2026-12-01T10:00:00+01:00",
    })),
  }];
  panel._renderChat(true);
  assert.doesNotMatch(css, /position:absolute;top:3px;right:4px/);
  const rows = [...box.innerHTML.matchAll(/<div class="message-row [^"]+">([\s\S]*?)(?=<div class="message-row |$)/g)];
  assert.equal(rows.length, states.length);
  for (const [i, match] of rows.entries()) {
    const row = match[1];
    const meta = row.indexOf('class="msg-meta"');
    const deletion = row.indexOf('data-action="delete-message"');
    assert.ok(meta > row.indexOf('class="msg-text"'), String(i));
    assert.ok(deletion > meta, String(i));
    assert.ok(row.includes('data-record-id="test-' + i + '"'));
    const status = row.indexOf('class="sms-delivery ');
    if (states[i].expected) {
      assert.ok(status > meta && status < deletion, String(i));
      assert.ok(row.includes('class="sms-delivery ' + states[i].expected + '"'), String(i));
    } else {
      assert.equal(status, -1, "Incoming messages have no outgoing status");
    }
    assert.ok(row.includes('sms-icon-delete'), String(i));
  }
  assert.ok(!box.innerHTML.includes("✓ На роутере"));
  assert.ok(!box.innerHTML.includes("Результат неизвестен"));
  assert.ok(box.innerHTML.includes("Новое SMS"));
});

test("unread contact has incoming icon and badge, read contact does not", () => {
  const { panel, dom } = harness();
  panel._data = { selected: {
    messages: [
      { id: "incoming-1", number: "+48123456789", text: "Unread", direction: "in", read: false, date: "2026-12-01T10:00:00+01:00" },
      { id: "incoming-2", number: "+48222222222", text: "Read", direction: "in", read: true, date: "2026-12-01T11:00:00+01:00" },
    ],
    contacts: {},
  }};
  panel._renderThreads();
  const html = dom["#threads"].innerHTML;
  assert.equal((html.match(/sms-icon-incoming/g) || []).length, 1);
  assert.equal((html.match(/class="unread"/g) || []).length, 1);
  assert.ok(html.includes('1 непрочитанных SMS'));
});
