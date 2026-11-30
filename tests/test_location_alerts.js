const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const script = fs.readFileSync("static/location_alerts.js", "utf8");
const prefix = "gtd_location:/gtd/:";

function storage(initial = {}) {
  const data = new Map(Object.entries(initial));
  return {getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, String(value)),
    removeItem: key => data.delete(key)};
}
function element() {
  return {dataset: {}, children: [], textContent: "", disabled: false, hidden: true, attrs: {},
    addEventListener(name, callback) { this[name] = callback; },
    setAttribute(name, value) { this.attrs[name] = value; },
    appendChild(child) { this.children.push(child); },
    replaceChildren(...children) { this.children = children; }};
}
const locations = [
  {id: 5, name: "Casa <segura>", latitude: 42, longitude: -8, radius_m: 200, task_ids: [1, 2], url: "/gtd/tags/5"},
  {id: 6, name: "Cerca", latitude: 42, longitude: -8, radius_m: 200, task_ids: [2, 3], url: "/gtd/tags/6"}
];
const reminder = {reminder_id: 7, scheduled_at: "2026-11-11T12:00:00", title: "Recordatorio",
  channels: ["Telegram", "Navegador: móvil"], updated_at: "11-11-2026 13:00", read: false, url: "/gtd/task/1",
  task_date: "12-11-2026 10:00"};

async function run(options = {}) {
  const ids = ["location-alerts", "notification-center", "notification-toggle", "notification-panel",
    "notification-count", "notification-list", "notification-status", "notification-read-all", "notification-clear",
    "location-device-status", "location-device-enable", "location-device-disable"];
  const elements = Object.fromEntries(ids.map(id => [id, element()]));
  elements["location-alerts"].dataset = {url: "/gtd/api/location-alerts", scope: "/gtd/", launchUrl: "/gtd/pwa-launch"};
  elements["notification-center"].dataset = {historyUrl: "/gtd/api/notifications", readUrl: "/gtd/api/notifications/read",
    clearUrl: "/gtd/api/notifications/clear", csrf: "token"};
  const local = options.local || storage({[prefix + "enabled"]: "1"});
  const session = options.session || storage();
  const calls = {gps: 0, requests: [], errors: [], navigated: null, listeners: {}};
  let releasePosition;
  const state = {locations: options.locations || locations, history: options.history || [reminder], within: options.within ?? true};
  const context = {
    document: {referrer: options.referrer ?? "", getElementById: id => elements[id], createElement: element,
      addEventListener(name, callback) { calls.listeners[name] = callback; }},
    window: {isSecureContext: true, setInterval() {}, location: {href: "https://example.test/gtd/", assign: url => { calls.navigated = url; }}},
    navigator: {geolocation: {getCurrentPosition(success, failure) {
      calls.gps++;
      if (options.deferred) { releasePosition = success; return; }
      if (options.error) failure({message: options.error});
      else success({coords: options.coords || {latitude: 42, longitude: -8, accuracy: 10}});
    }}},
    localStorage: local, sessionStorage: session,
    performance: {getEntriesByType: () => [{type: options.navigation || "navigate"}]},
    fetch: async (url, config) => {
      calls.requests.push({url, config});
      if (options.fetchError) throw new Error("Sin conexión");
      if (url.endsWith("/clear")) {
        if (options.clearError) return {ok: false};
        state.history = state.history.filter(item => !item.read);
        return {ok: true};
      }
      if (url.endsWith("/read")) {
        if (options.readError) return {ok: false};
        const body = JSON.parse(config.body);
        const matches = item => body.alert_id ? item.alert_id === body.alert_id : item.reminder_id === body.reminder_id;
        state.history = state.history.map(item => matches(item) ? {...item, read: true} : item);
        return {ok: true};
      }
      const data = url.endsWith("location-alerts")
        ? {within_hours: state.within, locations: state.locations}
        : {notifications: state.history.map(item => ({...item}))};
      return {ok: true, json: async () => data};
    },
    URL, console: {error: (...args) => calls.errors.push(args)}, Promise, Number, Math, Set, JSON
  };
  vm.runInNewContext(script, context);
  await new Promise(resolve => setImmediate(resolve));
  return {elements, local, session, calls, state, release: coords => releasePosition({coords})};
}

(async () => {
  let r = await run();
  assert.equal(r.calls.gps, 1);
  assert.equal(r.elements["notification-count"].textContent, "4");
  assert.equal(r.elements["notification-count"].hidden, false);
  let list = r.elements["notification-list"].children;
  assert.equal(list[1].children[0].textContent, "@Casa <segura>: 2 tareas nuevas");
  assert.equal(list[4].children[1].textContent, "Tarea: 12-11-2026 10:00 · Aviso: 11-11-2026 13:00 · No leída");
  await list[4].children[0].click({preventDefault() {}});
  assert.equal(r.calls.navigated, "/gtd/task/1");
  assert.equal(r.elements["notification-count"].textContent, "3");
  assert.equal(r.calls.requests.at(-1).config.headers["X-GTD-Notification-CSRF"], "token");
  list[1].children[0].click({preventDefault() {}});
  assert.equal(r.calls.navigated, "/gtd/tags/5");
  assert.deepEqual(JSON.parse(r.local.getItem(prefix + "read_tasks")), [1, 2]);

  r = await run({local: r.local, session: r.session, referrer: "https://example.test/gtd/tasks/1",
    history: [{...reminder, read: true}]});
  assert.equal(r.calls.gps, 0);
  assert.equal(r.elements["notification-count"].textContent, "1");
  r = await run({local: r.local, session: r.session, referrer: "https://example.test/gtd/tasks/1",
    within: false, locations: [{...locations[0], task_ids: [1, 2, 4]}, locations[1]], history: []});
  assert.equal(r.calls.gps, 0);
  assert.equal(r.elements["notification-count"].textContent, "1");
  r.state.locations = [{...locations[0], task_ids: [1, 2, 4]}, locations[1]];
  r = await run({local: r.local, session: r.session, navigation: "reload", locations: r.state.locations, history: []});
  assert.equal(r.elements["notification-count"].textContent, "2");
  await r.elements["notification-read-all"].click();
  assert.equal(r.elements["notification-count"].hidden, true);

  r = await run({coords: {latitude: 42.001, longitude: -8, accuracy: 88.9}, history: []});
  assert.match(r.elements["notification-status"].textContent, /no es suficientemente precisa/);
  assert.equal(r.elements["notification-count"].hidden, true);
  r = await run({within: false, history: []});
  assert.equal(r.calls.gps, 0);
  r = await run({error: "Permiso denegado"});
  assert.match(r.elements["notification-status"].textContent, /Permiso denegado/);
  r = await run({readError: true});
  list = r.elements["notification-list"].children;
  await list[4].children[0].click({preventDefault() {}});
  assert.equal(r.calls.navigated, null);
  assert.match(r.elements["notification-status"].textContent, /No se pudo marcar/);

  r = await run();
  await r.elements["notification-read-all"].click();
  assert.equal(r.elements["notification-count"].hidden, true);
  assert.equal(r.state.history[0].read, true);
  assert.deepEqual(JSON.parse(r.local.getItem(prefix + "read_tasks")).sort(), [1, 2, 3]);

  // Avisos automáticos por etiqueta (EnSeguimiento, Agenda): se marcan como leídos con alert_id
  const alert = {alert_id: 11, title: "👀 EnSeguimiento · Llamar", url: "/gtd/tasks/5/edit", read: false,
    channels: ["App", "Telegram"], updated_at: "25-11-2026 10:00"};
  r = await run({locations: [], history: [reminder, alert]});
  assert.equal(r.elements["notification-count"].textContent, "2");
  list = r.elements["notification-list"].children;
  assert.equal(list[2].children[0].textContent, "👀 EnSeguimiento · Llamar");
  await r.elements["notification-read-all"].click();
  const readBodies = r.calls.requests.filter(req => req.url.endsWith("/read")).map(req => JSON.parse(req.config.body));
  assert.deepEqual(readBodies, [{reminder_id: 7, scheduled_at: "2026-11-11T12:00:00"}, {alert_id: 11}]);
  assert.equal(r.elements["notification-count"].textContent, "0");

  // Borrar notificaciones: solo las leídas; sin fecha de tarea se indica «Sin fecha»
  const readOne = {...reminder, reminder_id: 8, read: true, task_date: null};
  r = await run({locations: [], history: [reminder, readOne]});
  list = r.elements["notification-list"].children;
  assert.equal(list[2].children[1].textContent, "Tarea: sin fecha · Aviso: 11-11-2026 13:00 · Leída");
  assert.equal(r.elements["notification-clear"].disabled, false);
  await r.elements["notification-clear"].click();
  const clearReq = r.calls.requests.find(req => req.url.endsWith("/clear"));
  assert.equal(clearReq.config.method, "POST");
  assert.equal(clearReq.config.headers["X-GTD-Notification-CSRF"], "token");
  list = r.elements["notification-list"].children;
  assert.equal(list.length, 2);
  assert.equal(list[1].children[0].textContent, "Recordatorio");
  assert.equal(r.elements["notification-clear"].disabled, true);
  r = await run({locations: [], history: [readOne], clearError: true});
  await r.elements["notification-clear"].click();
  assert.match(r.elements["notification-status"].textContent, /No se pudieron borrar/);
  assert.equal(r.elements["notification-list"].children.length, 2);

  // Radio para marcar la tarea como realizada desde la campana (POST /tasks/<id>/toggle)
  const pending = {...reminder, task_id: 1, completed: false, toggle_url: "/gtd/tasks/1/toggle"};
  const done = {...alert, task_id: 5, completed: true, toggle_url: "/gtd/tasks/5/toggle"};
  r = await run({locations: [], history: [pending, done]});
  list = r.elements["notification-list"].children;
  const toggleForm = list[1].children[2];
  assert.equal(toggleForm.method, "post");
  assert.equal(toggleForm.action, "/gtd/tasks/1/toggle");
  assert.equal(toggleForm.children[0].className, "radio");
  assert.equal(toggleForm.children[0].type, "submit");
  assert.doesNotMatch(list[1].className, /row-done/);
  assert.match(list[2].className, /row-done/);
  assert.equal(r.elements["notification-count"].textContent, "2");
  // Desmarcar no cambia la lectura
  await r.calls.listeners["gtd:task-toggled"]({detail: {taskId: 5, completed: false}});
  assert.equal(r.calls.requests.filter(req => req.url.endsWith("/read")).length, 0);
  // Completar la marca como realizada y su aviso como leído
  await r.calls.listeners["gtd:task-toggled"]({detail: {taskId: 1, completed: true}});
  list = r.elements["notification-list"].children;
  assert.match(list[1].className, /row-done/);
  const toggledRead = r.calls.requests.filter(req => req.url.endsWith("/read")).map(req => JSON.parse(req.config.body));
  assert.deepEqual(toggledRead, [{reminder_id: 7, scheduled_at: "2026-11-11T12:00:00"}]);
  assert.equal(r.elements["notification-count"].textContent, "1");
  r = await run({locations: [], history: [pending], readError: true});
  await r.calls.listeners["gtd:task-toggled"]({detail: {taskId: 1, completed: true}});
  assert.match(r.elements["notification-status"].textContent, /No se pudo marcar/);

  r = await run({local: storage(), deferred: true, history: []});
  const enabling = r.elements["location-device-enable"].click();
  r.elements["location-device-disable"].click();
  r.release({latitude: 42, longitude: -8, accuracy: 10});
  await enabling;
  assert.equal(r.local.getItem(prefix + "enabled"), null);
  console.log("Campana: ubicación, deduplicación, historial, lectura y permisos OK");
})().catch(error => { console.error(error); process.exitCode = 1; });
