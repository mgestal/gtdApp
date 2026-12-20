// Barra lateral: árbol de carpetas, pestañas, orden de filtros/etiquetas, tipos de etiqueta,
// apertura/cierre (móvil y escritorio) y visibilidad de tareas en etiquetas.
// toggleTreeNode, collapseAllTree, expandAllTree y setAllTagFolders son globales: los usan los onclick.
// Datos: window.GTD_CONFIG (base.html).
var CONFIG = window.GTD_CONFIG || {};

function toggleTreeNode(nodeId, iconId, storageKey){
  const body = document.getElementById(nodeId);
  const icon = document.getElementById(iconId);
  if (!body) return;

  const isHidden = (body.style.display === 'none');
  body.style.display = isHidden ? 'block' : 'none';
  if (icon) icon.textContent = isHidden ? '▾' : '▸';

  try{
    localStorage.setItem(storageKey, isHidden ? '1' : '0');
  } catch(e){}
}

function setAllTagFolders(open){
  document.querySelectorAll('.side-tag-folder').forEach(d => { d.open = open; });
}

function collapseAllTree(){
  const nodes = document.querySelectorAll('.tree-node[data-tree-folder]');
  for (const n of nodes){
    const folderId = n.getAttribute('data-tree-folder');
    const body = document.getElementById('node-' + folderId);
    const icon = document.getElementById('icon-' + folderId);
    if (body) body.style.display = 'none';
    if (icon) icon.textContent = '▸';
    try{
      localStorage.setItem('gtd_tree_' + folderId, '0');
    } catch(e){}
  }
}

function expandAllTree(){
  const nodes = document.querySelectorAll('.tree-node[data-tree-folder]');
  for (const n of nodes){
    const folderId = n.getAttribute('data-tree-folder');
    const body = document.getElementById('node-' + folderId);
    const icon = document.getElementById('icon-' + folderId);
    if (body) body.style.display = 'block';
    if (icon) icon.textContent = '▾';
    try{
      localStorage.setItem('gtd_tree_' + folderId, '1');
    } catch(e){}
  }
}

(function initSidebarTabs(){
  const KEY = 'gtd_sidebar_tab';
  const tabs = document.querySelectorAll('[data-side-tab]');
  const panels = document.querySelectorAll('[data-side-panel]');
  if (!tabs.length) return;
  function show(name){
    tabs.forEach(t => {
      const on = t.dataset.sideTab === name;
      t.classList.toggle('side-tab-active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    panels.forEach(p => { p.hidden = p.dataset.sidePanel !== name; });
  }
  const onFilterPage = !!CONFIG.onFilterPage;
  const onTagPage = !!CONFIG.onTagPage;
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  show(onFilterPage ? 'filters' : (onTagPage ? 'tags' : (['tree', 'filters', 'tags'].includes(saved) ? saved : 'tree')));
  tabs.forEach(t => t.addEventListener('click', () => {
    show(t.dataset.sideTab);
    try { localStorage.setItem(KEY, t.dataset.sideTab); } catch (e) {}
  }));

  async function postJson(url, body){
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error(data.error || 'No se pudo guardar el cambio');
  }

  document.querySelectorAll('.side-sortable-list').forEach(list => {
    let dragged = null;
    list.querySelectorAll('.side-sort-item').forEach(item => {
      const handle = item.querySelector('.side-sort-handle');
      handle.addEventListener('dragstart', ev => {
        dragged = item;
        item.classList.add('side-filter-dragging');
        ev.dataTransfer.effectAllowed = 'move';
        ev.dataTransfer.setData('text/plain', 'sidebar-item');
      });
      handle.addEventListener('dragend', () => {
        item.classList.remove('side-filter-dragging');
        dragged = null;
      });
      item.addEventListener('dragover', ev => {
        if (!dragged || dragged === item) return;
        ev.preventDefault();
      });
      item.addEventListener('drop', async ev => {
        if (!dragged || dragged === item) return;
        ev.preventDefault();
        const rect = item.getBoundingClientRect();
        list.insertBefore(dragged, ev.clientY > rect.top + rect.height / 2 ? item.nextSibling : item);
        const order = [...list.querySelectorAll('.side-sort-item')].map(el => Number(el.dataset.filterId));
        try {
          await postJson(list.dataset.orderUrl, { order });
        } catch (e) {
          alert(e.message || 'No se pudo guardar el orden');
          window.location.reload();
        }
      });
    });
  });

  // Etiquetas agrupadas por tipo: arrastrar a otra carpeta cambia el tipo
  const tagRoot = document.getElementById('sideTagList');
  if (tagRoot) {
    let dragged = null;
    const folderOf = el => el.closest('.side-tag-folder');
    const updateCounts = () => {
      tagRoot.querySelectorAll('.side-tag-folder').forEach(f => {
        f.querySelector('.side-tag-folder-count').textContent = f.querySelectorAll('.side-tag-item').length;
      });
    };
    async function finishDrop(sourceFolder, targetFolder){
      const tagId = Number(dragged.dataset.tagId);
      const order = [...tagRoot.querySelectorAll('.side-tag-item')].map(el => Number(el.dataset.tagId));
      updateCounts();
      try {
        if (sourceFolder !== targetFolder) {
          await postJson(tagRoot.dataset.typeUrl.replace(/\/0\/type$/, '/' + tagId + '/type'), { type: targetFolder.dataset.tagType });
        }
        await postJson(tagRoot.dataset.orderUrl, { order });
      } catch (e) {
        alert(e.message || 'No se pudo guardar el cambio');
        window.location.reload();
      }
    }
    tagRoot.querySelectorAll('.side-tag-item').forEach(item => {
      const handle = item.querySelector('.side-tag-handle');
      handle.addEventListener('dragstart', ev => {
        dragged = item;
        item.classList.add('side-filter-dragging');
        ev.dataTransfer.effectAllowed = 'copyMove';
        ev.dataTransfer.setData('text/plain', 'sidebar-tag:' + item.dataset.tagId);
        window.gtdDraggedTagId = Number(item.dataset.tagId);
      });
      handle.addEventListener('dragend', () => {
        window.gtdDraggedTagId = null;
        item.classList.remove('side-filter-dragging');
        tagRoot.querySelectorAll('.side-tag-folder-drop').forEach(f => f.classList.remove('side-tag-folder-drop'));
        dragged = null;
      });
      item.addEventListener('dragover', ev => {
        if (!dragged || dragged === item) return;
        ev.preventDefault();
      });
      item.addEventListener('drop', ev => {
        if (!dragged || dragged === item) return;
        ev.preventDefault();
        ev.stopPropagation();
        const sourceFolder = folderOf(dragged);
        const targetFolder = folderOf(item);
        const rect = item.getBoundingClientRect();
        item.parentNode.insertBefore(dragged, ev.clientY > rect.top + rect.height / 2 ? item.nextSibling : item);
        finishDrop(sourceFolder, targetFolder);
      });
    });
    tagRoot.querySelectorAll('.side-tag-folder').forEach(folder => {
      const head = folder.querySelector('.side-tag-folder-head');
      head.addEventListener('dragover', ev => {
        if (!dragged) return;
        ev.preventDefault();
        folder.classList.add('side-tag-folder-drop');
      });
      head.addEventListener('dragleave', () => folder.classList.remove('side-tag-folder-drop'));
      head.addEventListener('drop', ev => {
        if (!dragged) return;
        ev.preventDefault();
        folder.classList.remove('side-tag-folder-drop');
        const sourceFolder = folderOf(dragged);
        if (sourceFolder === folder) return;
        folder.querySelector('.side-tag-folder-items').appendChild(dragged);
        folder.open = true;
        finishDrop(sourceFolder, folder);
      });
    });
  }
})();

(function persistTagFolders(){
  const PREFIX = 'gtd_tagfolder_';
  const folders = document.querySelectorAll('.side-tag-folder[data-folder-key]');
  folders.forEach(d => {
    const key = PREFIX + d.dataset.folderKey;
    let saved = null;
    try { saved = localStorage.getItem(key); } catch (e) {}
    if (!d.open && saved === '1') d.open = true;
    else if (d.open && saved === '0' && !d.querySelector('.side-filter-item-active')) d.open = false;
    d.addEventListener('toggle', () => {
      try { localStorage.setItem(key, d.open ? '1' : '0'); } catch (e) {}
    });
  });
})();

(function restoreTreeState(){
  const nodes = document.querySelectorAll('.tree-node[data-tree-folder]');
  for (const n of nodes){
    const folderId = n.getAttribute('data-tree-folder');
    const defaultOpen = n.getAttribute('data-default-open') === '1';
    const nodeId = 'node-' + folderId;
    const iconId = 'icon-' + folderId;
    const key = 'gtd_tree_' + folderId;

    const body = document.getElementById(nodeId);
    const icon = document.getElementById(iconId);
    if (!body) continue;

    let open = defaultOpen;
    const saved = localStorage.getItem(key);

    if (!defaultOpen) {
      if (saved === '0') open = false;
      if (saved === '1') open = true;
    }

    body.style.display = open ? 'block' : 'none';
    if (icon) icon.textContent = open ? '▾' : '▸';
  }
})();

(function initSidebarToggle() {
  const btn = document.getElementById("sidebarToggleBtn");
  const backdrop = document.getElementById("sidebarBackdrop");
  const collapsedTab = document.getElementById("sidebarCollapsedTab");
  const DESKTOP_KEY = "gtd_sidebar_collapsed";

  if (!btn || !backdrop) return;

  function isMobile() {
    return window.innerWidth <= 640;
  }

  function syncBackdrop() {
    if (isMobile()) {
      const open = document.body.classList.contains("sidebar-open");
      backdrop.hidden = !open;
      backdrop.classList.toggle("is-visible", open);
    } else {
      backdrop.hidden = true;
      backdrop.classList.remove("is-visible");
    }
  }

  function applyDesktopState() {
    const collapsed = localStorage.getItem(DESKTOP_KEY) === "1";
    document.body.classList.toggle("sidebar-collapsed", collapsed);
    document.body.classList.remove("sidebar-open");
    syncBackdrop();
  }

  function toggleSidebar() {
    if (isMobile()) {
      document.body.classList.toggle("sidebar-open");
      document.body.classList.remove("sidebar-collapsed");
      syncBackdrop();
      return;
    }

    const collapsed = document.body.classList.toggle("sidebar-collapsed");
    localStorage.setItem(DESKTOP_KEY, collapsed ? "1" : "0");
    syncBackdrop();
  }

  function openDesktopSidebar() {
    document.body.classList.remove("sidebar-collapsed");
    localStorage.setItem(DESKTOP_KEY, "0");
    syncBackdrop();
  }

  btn.addEventListener("click", toggleSidebar);

  if (collapsedTab) {
    collapsedTab.addEventListener("click", function () {
      if (!isMobile()) {
        openDesktopSidebar();
      }
    });
  }

  backdrop.addEventListener("click", function () {
    if (isMobile()) {
      document.body.classList.remove("sidebar-open");
      syncBackdrop();
    }
  });

  window.addEventListener("resize", function () {
    if (isMobile()) {
      document.body.classList.remove("sidebar-collapsed");
      document.body.classList.remove("sidebar-open");
      syncBackdrop();
    } else {
      document.body.classList.remove("sidebar-open");
      applyDesktopState();
    }
  });

  if (isMobile()) {
    document.body.classList.remove("sidebar-collapsed");
    document.body.classList.remove("sidebar-open");
    syncBackdrop();
  } else {
    applyDesktopState();
  }
})();

(function initTagTaskVisibility() {
  const URLS = CONFIG.urls || {};
  document.querySelectorAll(".js-tag-task-visibility").forEach(function (checkbox) {
    checkbox.addEventListener("change", async function () {
      const options = { completed: false, archived: false };
      document.querySelectorAll(".js-tag-task-visibility").forEach(function (input) {
        options[input.dataset.option] = input.checked;
      });
      try {
        const response = await fetch(URLS.sidebar_tags_task_visibility, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(options)
        });
        if (!response.ok) throw new Error("No se pudieron guardar las opciones");
        window.location.reload();
      } catch (error) {
        checkbox.checked = !checkbox.checked;
        alert(error.message);
      }
    });
  });
})();
