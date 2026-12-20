// Tests de static/drag_drop.js (node tests/test_drag_drop.js).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const script = fs.readFileSync("static/drag_drop.js", "utf8");
const URLS = {
  task_add_tag: "/api/tasks/0/add_tag", task_remove_tag: "/api/tasks/0/remove_tag",
  task_move: "/api/tasks/0/move", project_move: "/api/projects/0/move", folder_move: "/api/folders/0/move",
};

function el(attrs = {}, props = {}) {
  const handlers = {};
  const classes = new Set();
  return Object.assign({
    attrs, handlers,
    getAttribute: name => (name in attrs ? attrs[name] : null),
    addEventListener: (type, fn) => { handlers[type] = fn; },
    classList: { add: c => classes.add(c), remove: c => classes.delete(c), contains: c => classes.has(c) },
    contains: () => false,
  }, props);
}

function load(selectors = {}) {
  const fetches = [];
  const live = { removed: [], counts: null,
    taskStillFits: () => false, removeTask(id) { this.removed.push(id); }, setCounts(c) { this.counts = c; } };
  const context = {
    GTD_CONFIG: { urls: URLS },
    gtdLive: live,
    Date, Number, String, JSON,
    alert: msg => { throw new Error("alert: " + msg); },
    fetch: async (url, options) => {
      fetches.push({ url, body: JSON.parse(options.body) });
      return { ok: true, json: async () => ({ ok: true, counts: { inbox: 1 } }) };
    },
    document: {
      querySelectorAll: sel => selectors[sel] || [],
      addEventListener() {},
    },
  };
  context.window = context;
  vm.runInNewContext(script, context);
  return { dnd: context.window.gtdDnd, fetches, live };
}

const transfer = text => ({ dataTransfer: { getData: () => text } });

(async () => {
  // Lectura del arrastre desde dataTransfer.
  const { dnd } = load();
  assert.deepEqual({ ...dnd.payloadFromTransfer(transfer("task:12")) }, { kind: "task", id: 12 });
  assert.deepEqual({ ...dnd.payloadFromTransfer(transfer("sidebar-project:3")) }, { kind: "project", id: 3 });
  assert.deepEqual({ ...dnd.payloadFromTransfer(transfer("sidebar-folder:4")) }, { kind: "folder", id: 4 });
  assert.equal(dnd.payloadFromTransfer(transfer("sidebar-item")), null);
  assert.equal(dnd.payloadFromTransfer(transfer("")), null);

  // Qué destinos aceptan cada tipo.
  const task = { kind: "task", id: 1 }, project = { kind: "project", id: 2 }, folder = { kind: "folder", id: 5 };
  assert.equal(dnd.targetAccepts("folder", task, 9), true);
  assert.equal(dnd.targetAccepts("project", task, 9), true);
  assert.equal(dnd.targetAccepts("folder", task, NaN), false);
  assert.equal(dnd.targetAccepts("folder", project, 9), true);
  assert.equal(dnd.targetAccepts("project", project, 9), false);
  assert.equal(dnd.targetAccepts("folder", folder, 9), true);
  assert.equal(dnd.targetAccepts("folder", folder, 5), false);
  assert.equal(dnd.targetAccepts("folder", null, 9), false);

  // Soltar una tarea en una carpeta: POST a la URL configurada y la fila sale de la vista.
  const target = el({ "data-drop-type": "folder", "data-target-id": "9" });
  const { fetches, live } = load({ ".js-drop-target": [target] });
  const ev = { ...transfer("task:7"), preventDefault() {}, stopPropagation() {} };
  await target.handlers.drop(ev);
  assert.deepEqual(fetches, [{ url: "/api/tasks/7/move", body: { target_type: "folder", target_id: 9 } }]);
  assert.deepEqual(live.removed, [7]);
  assert.deepEqual({ ...live.counts }, { inbox: 1 });

  console.log("test_drag_drop.js OK");
})().catch(err => { console.error(err); process.exit(1); });
