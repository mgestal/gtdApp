// Tests de static/drag_drop.js (node tests/test_drag_drop.js).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const script = fs.readFileSync("static/drag_drop.js", "utf8");
const URLS = {
  task_add_tag: "/api/tasks/0/add_tag", task_remove_tag: "/api/tasks/0/remove_tag",
  task_move: "/api/tasks/0/move", project_move: "/api/projects/0/move", folder_move: "/api/folders/0/move",
  task_duplicate: "/api/tasks/0/duplicate",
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

function load(selectors = {}, { response = { ok: true, counts: { inbox: 1 } }, fits = false } = {}) {
  const fetches = [];
  const alerts = [];
  const live = { removed: [], counts: null, reloads: 0,
    taskStillFits: () => fits, removeTask(id) { this.removed.push(id); }, setCounts(c) { this.counts = c; },
    reload() { this.reloads += 1; } };
  const context = {
    GTD_CONFIG: { urls: URLS },
    gtdLive: live,
    Date, Number, String, JSON,
    alert: msg => { alerts.push(msg); },
    fetch: async (url, options) => {
      fetches.push({ url, body: JSON.parse(options.body) });
      return { ok: true, json: async () => response };
    },
    document: {
      querySelectorAll: sel => selectors[sel] || [],
      addEventListener() {},
    },
  };
  context.window = context;
  vm.runInNewContext(script, context);
  return { dnd: context.window.gtdDnd, fetches, live, alerts };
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

  // Arrastrar con Ctrl o Alt: duplica en el destino; la original se queda en la vista.
  for (const mod of [{ ctrlKey: true }, { altKey: true }, { ctrlKey: true, altKey: true }]) {
    const copyTarget = el({ "data-drop-type": "project", "data-target-id": "4" });
    const env = load({ ".js-drop-target": [copyTarget] }, { response: { ok: true, task_id: 50, counts: { inbox: 2 } } });
    await copyTarget.handlers.drop({ ...transfer("task:7"), ...mod, preventDefault() {}, stopPropagation() {} });
    assert.deepEqual(env.fetches, [{ url: "/api/tasks/7/duplicate", body: { target_type: "project", target_id: 4 } }]);
    assert.deepEqual(env.live.removed, []);
    assert.deepEqual({ ...env.live.counts }, { inbox: 2 });
    assert.equal(env.live.reloads, 0);
  }

  // Si la copia cae en la vista actual, se recarga para mostrarla.
  {
    const sameTarget = el({ "data-drop-type": "folder", "data-target-id": "9" });
    const env = load({ ".js-drop-target": [sameTarget] }, { response: { ok: true, task_id: 50, counts: {} }, fits: true });
    await sameTarget.handlers.drop({ ...transfer("task:7"), ctrlKey: true, preventDefault() {}, stopPropagation() {} });
    assert.equal(env.live.reloads, 1);
  }

  // dropEffect: copy con Ctrl/Alt, move sin modificador.
  {
    const t = el({ "data-drop-type": "folder", "data-target-id": "9" });
    load({ ".js-drop-target": [t] });
    const over = mods => { const ev = { ...transfer("task:7"), ...mods, preventDefault() {}, dataTransfer: { getData: () => "task:7" } }; t.handlers.dragover(ev); return ev.dataTransfer.dropEffect; };
    assert.equal(over({ ctrlKey: true }), "copy");
    assert.equal(over({ altKey: true }), "copy");
    assert.equal(over({}), "move");
  }

  // Mover a un proyecto con fecha límite superada: aviso sin deshacer el movimiento.
  {
    const t = el({ "data-drop-type": "project", "data-target-id": "4" });
    const env = load({ ".js-drop-target": [t] }, { response: { ok: true, counts: {}, warning: "Fecha posterior" } });
    await t.handlers.drop({ ...transfer("task:7"), preventDefault() {}, stopPropagation() {} });
    assert.equal(env.fetches[0].url, "/api/tasks/7/move");
    assert.deepEqual(env.alerts, ["Fecha posterior"]);
  }

  console.log("test_drag_drop.js OK");
})().catch(err => { console.error(err); process.exit(1); });
