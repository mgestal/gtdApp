// Tests de static/sidebar.js (node tests/test_sidebar.js).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const script = fs.readFileSync("static/sidebar.js", "utf8");

function tab(name) {
  const classes = new Set();
  return { dataset: { sideTab: name }, attrs: {},
    classList: { toggle: (c, on) => (on ? classes.add(c) : classes.delete(c)), contains: c => classes.has(c) },
    setAttribute(k, v) { this.attrs[k] = v; }, addEventListener() {} };
}

function load({ config = {}, ids = {}, selectors = {}, stored = {} } = {}) {
  const context = {
    GTD_CONFIG: Object.assign({ urls: {}, onFilterPage: false, onTagPage: false }, config),
    innerWidth: 1200,
    localStorage: { getItem: k => (k in stored ? stored[k] : null), setItem: (k, v) => { stored[k] = v; } },
    document: {
      getElementById: id => ids[id] || null,
      querySelectorAll: sel => selectors[sel] || [],
      body: { classList: { toggle() {}, remove() {}, contains: () => false } },
    },
    addEventListener() {},
  };
  context.window = context;
  vm.runInNewContext(script, context);
  return { context, stored };
}

// toggleTreeNode es global (lo usan los onclick) y guarda el estado.
{
  const body = { style: { display: "none" } }, icon = { textContent: "▸" };
  const { context, stored } = load({ ids: { "node-1": body, "icon-1": icon } });
  context.toggleTreeNode("node-1", "icon-1", "gtd_tree_1");
  assert.equal(body.style.display, "block");
  assert.equal(icon.textContent, "▾");
  assert.equal(stored.gtd_tree_1, "1");
  for (const name of ["collapseAllTree", "expandAllTree", "setAllTagFolders"]) {
    assert.equal(typeof context[name], "function", name);
  }
}

// Pestañas: en una página de filtro se abre «filters» aunque se guardara otra.
{
  const tabs = ["tree", "filters", "tags"].map(tab);
  const panels = ["tree", "filters", "tags"].map(name => ({ dataset: { sidePanel: name }, hidden: false }));
  load({ config: { onFilterPage: true }, stored: { gtd_sidebar_tab: "tags" },
    selectors: { "[data-side-tab]": tabs, "[data-side-panel]": panels } });
  assert.deepEqual(panels.map(p => p.hidden), [true, false, true]);
  assert.equal(tabs[1].attrs["aria-selected"], "true");
}

// Sin página especial, se respeta la pestaña guardada.
{
  const tabs = ["tree", "filters", "tags"].map(tab);
  const panels = ["tree", "filters", "tags"].map(name => ({ dataset: { sidePanel: name }, hidden: false }));
  load({ stored: { gtd_sidebar_tab: "tags" }, selectors: { "[data-side-tab]": tabs, "[data-side-panel]": panels } });
  assert.deepEqual(panels.map(p => p.hidden), [true, true, false]);
}

console.log("test_sidebar.js OK");
