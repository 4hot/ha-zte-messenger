import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

// Browser-free regression checks for the sidebar conversation scroll.
function harness() {
  let Panel;
  const frames = [];
  class HTMLElementStub {
    attachShadow() {
      this.shadowRoot = { querySelector: () => null };
      return this.shadowRoot;
    }
  }
  runInNewContext(
    readFileSync(new URL("../custom_components/zte_sms_messenger/frontend/zte-sms-messenger.js", import.meta.url), "utf8"),
    {
      HTMLElement: HTMLElementStub,
      customElements: {
        get: () => undefined,
        define: (_tag, component) => { Panel = component; },
      },
      requestAnimationFrame: (fn) => { frames.push(fn); return frames.length; },
      Date,
      Intl,
    },
  );

  const panel = new Panel();
  const header = { innerHTML: "" };
  const box = {
    _height: 0,
    _clientHeight: 610,
    _top: 0,
    get scrollHeight() { return this._height; },
    set scrollHeight(value) { this._height = value; },
    get clientHeight() { return this._clientHeight; },
    get scrollTop() { return this._top; },
    set scrollTop(value) {
      this._top = Math.max(0, Math.min(Number(value), Math.max(0, this._height - this._clientHeight)));
    },
    set innerHTML(markup) {
      // Replacing DOM children resets the scroll position in this mock.
      this._height = 1000 + (markup.match(/class="message-row/g) || []).length * 100;
      this._top = 0;
    },
  };
  const compose = {
    _hidden: true,
    get hidden() { return this._hidden; },
    set hidden(value) {
      this._hidden = value;
      // The compose bar consumes viewport height when it becomes visible.
      box._clientHeight = value ? 610 : 460;
    },
  };
  const draft = { value: "" };
  const elements = {
    "#chat-head": header,
    "#messages": box,
    "#compose": compose,
    "#draft": draft,
  };
  panel.shadowRoot.querySelector = (selector) => elements[selector] || null;
  panel._entryId = "test-router";
  panel._selected = "111111";
  panel._data = { selected: { capabilities: { online: true, send_available: true } } };
  panel._renderCounter = () => {};
  panel.isConnected = true;
  let groups = [{ number: "111111", name: "Test A", messages: [
    { id: "in-1", direction: "in", text: "Hello", date: "2026-11-01T10:00:00+01:00" },
  ] }];
  panel._threads = () => groups;
  return {
    panel,
    box,
    setGroups: (next) => { groups = next; },
    flushFrames: () => {
      for (const fn of frames.splice(0)) fn();
    },
  };
}

test("initial conversation opens at the latest message after compose resize", () => {
  const ui = harness();
  ui.panel._renderChat(false);
  assert.equal(ui.box.scrollTop, ui.box.scrollHeight - ui.box.clientHeight);
  // An extra layout pass after the initial render can increase scroll height.
  ui.box.scrollHeight += 80;
  ui.flushFrames();
  assert.equal(ui.box.scrollTop, ui.box.scrollHeight - ui.box.clientHeight);
});

test("periodic refresh preserves manual reading position", () => {
  const ui = harness();
  ui.panel._renderChat(false);
  ui.flushFrames();
  ui.box.scrollTop = 170;
  ui.panel._renderChat(false);
  assert.equal(ui.box.scrollTop, 170);
  ui.flushFrames();
  assert.equal(ui.box.scrollTop, 170);
});

test("switching conversations opens at the newest SMS even after reading older messages", () => {
  const ui = harness();
  ui.panel._renderChat(false);
  ui.flushFrames();
  ui.box.scrollTop = 120;
  ui.panel._selected = "222222";
  ui.setGroups([{ number: "222222", name: "Test B", messages: [
    { id: "in-2", direction: "in", text: "World", date: "2026-11-02T10:00:00+01:00" },
  ] }]);
  ui.panel._renderChat(false);
  assert.equal(ui.box.scrollTop, ui.box.scrollHeight - ui.box.clientHeight);
  ui.flushFrames();
  assert.equal(ui.box.scrollTop, ui.box.scrollHeight - ui.box.clientHeight);
});

test("refresh follows new messages when already at the bottom", () => {
  const ui = harness();
  ui.panel._renderChat(false);
  ui.flushFrames();
  ui.setGroups([{ number: "111111", name: "Test A", messages: [
    { id: "in-1", direction: "in", text: "Hello", date: "2026-11-01T10:00:00+01:00" },
    { id: "in-2", direction: "in", text: "New", date: "2026-11-01T10:01:00+01:00" },
  ] }]);
  ui.panel._renderChat(false);
  assert.equal(ui.box.scrollTop, ui.box.scrollHeight - ui.box.clientHeight);
});

test("pending scroll does not run after the conversation is cleared", () => {
  const ui = harness();
  ui.panel._renderChat(false);
  ui.panel._selected = null;
  ui.setGroups([]);
  ui.panel._renderChat(false);
  ui.box.scrollTop = 0;
  ui.flushFrames();
  assert.equal(ui.box.scrollTop, 0);
});
