// Tests de static/shortcuts.js (node tests/test_shortcuts.js).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const script = fs.readFileSync("static/shortcuts.js", "utf8");
const URLS = {
  projects: "/p", next_actions: "/n", folders: "/c", filters: "/f", home: "/i",
  inbox_process: "/e", tags: "/t", today: "/h", proximo: "/x", week: "/w", kanban: "/k",
};

function load({ dialog = null, search = null } = {}) {
  let handler = null;
  const context = {
    GTD_CONFIG: { urls: URLS },
    location: { href: "/start" },
    document: {
      addEventListener: (type, fn) => { if (type === "keydown") handler = fn; },
      getElementById: id => (id === "addTaskModal" ? dialog : null),
      querySelector: sel => (sel === ".sidebar-search-input" ? search : null),
    },
  };
  context.window = context;
  vm.runInNewContext(script, context);
  const press = (key, opts = {}) => {
    const ev = { key, target: { tagName: opts.tag || "DIV", isContentEditable: !!opts.editable },
      ctrlKey: !!opts.ctrl, metaKey: !!opts.meta, altKey: !!opts.alt, prevented: false,
      preventDefault() { this.prevented = true; } };
    handler(ev);
    return ev;
  };
  return { context, press };
}

// Cada tecla navega a su vista (mayúsculas incluidas).
for (const [key, url] of Object.entries({ p: "/p", n: "/n", c: "/c", f: "/f", i: "/i", e: "/e",
  t: "/t", h: "/h", x: "/x", w: "/w", k: "/k", P: "/p" })) {
  const { context, press } = load();
  press(key);
  assert.equal(context.location.href, url, key);
}

// Sin efecto en campos de texto, con modificadores o con teclas sin atajo.
for (const opts of [{ tag: "INPUT" }, { tag: "TEXTAREA" }, { editable: true }, { ctrl: true }, { meta: true }, { alt: true }]) {
  const { context, press } = load();
  press("p", opts);
  assert.equal(context.location.href, "/start", JSON.stringify(opts));
}
{
  const { context, press } = load();
  press("z");
  assert.equal(context.location.href, "/start");
}

// "+" abre el diálogo de nueva tarea.
{
  let opened = 0;
  const { press } = load({ dialog: { showModal: () => { opened += 1; } } });
  const ev = press("+");
  assert.equal(opened, 1);
  assert.equal(ev.prevented, true);
}

// "q" pone el foco en la búsqueda lateral.
{
  const calls = [];
  const { context, press } = load({ search: { focus: () => calls.push("focus"), select: () => calls.push("select") } });
  press("q");
  assert.deepEqual(calls, ["focus", "select"]);
  assert.equal(context.location.href, "/start");
}

console.log("test_shortcuts.js OK");
