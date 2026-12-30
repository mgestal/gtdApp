// Arrastrar y soltar: etiquetas sobre tareas, quitar etiquetas y mover tareas/proyectos/carpetas
// a la barra lateral (con Ctrl o Alt, la tarea se duplica en el destino). URLs en window.GTD_CONFIG.urls (base.html). Expone window.gtdDnd para tests.
(function () {
  const CONFIG = window.GTD_CONFIG || {};
  const URLS = CONFIG.urls || {};

  // Arrastrar una etiqueta de la barra lateral sobre una tarea para añadírsela
  (function initTagDropOnTasks(){
    const addTagUrlBase = URLS.task_add_tag;
    const taskIdOf = (el) => {
      const row = el && el.closest ? el.closest('tr, .kanban-card, .project-kanban-task') : null;
      if (!row || row.closest('aside')) return null;
      let id = Number(row.getAttribute('data-task-id'));
      if (!Number.isFinite(id) || !id) {
        const a = row.querySelector('a[href*="/tasks/"][href*="/edit"]');
        const m = a && a.getAttribute('href').match(/\/tasks\/(\d+)\/edit/);
        id = m ? Number(m[1]) : null;
      }
      return id ? { row, id } : null;
    };
    const clear = () => document.querySelectorAll('.tag-drop-active').forEach(e => e.classList.remove('tag-drop-active'));

    document.addEventListener('dragover', (ev) => {
      if (!window.gtdDraggedTagId) return;
      const t = taskIdOf(ev.target);
      if (!t) return;
      ev.preventDefault();
      ev.dataTransfer.dropEffect = 'copy';
      clear();
      t.row.classList.add('tag-drop-active');
    });
    document.addEventListener('dragleave', (ev) => {
      if (!ev.relatedTarget) clear();
    });
    document.addEventListener('drop', async (ev) => {
      const tagId = window.gtdDraggedTagId;
      if (!tagId) return;
      const t = taskIdOf(ev.target);
      clear();
      if (!t) return;
      ev.preventDefault();
      try {
        const res = await fetch(addTagUrlBase.replace('/0/', '/' + t.id + '/'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          body: JSON.stringify({ tag_id: tagId }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok) throw new Error(data.error || 'No se pudo añadir la etiqueta');
        window.gtdLive.addTag(t.id, data.tag);
        window.gtdLive.setCounts(data.counts);
      } catch (e) {
        alert(e.message || 'No se pudo añadir la etiqueta');
      }
    });
  })();

  (function initTagRemoveButtons(){
    const removeUrlBase = URLS.task_remove_tag;
    function attachTagRemove(a) {
      const row = a.closest('tr, .kanban-card, .project-kanban-task');
      if (!row) return;
      let taskId = Number(row.getAttribute('data-task-id'));
      if (!taskId) {
        const e = row.querySelector('a[href*="/tasks/"][href*="/edit"]');
        const m = e && e.getAttribute('href').match(/\/tasks\/(\d+)\/edit/);
        taskId = m ? Number(m[1]) : 0;
      }
      const tm = a.getAttribute('href').match(/\/tags\/(\d+)(?:[/?#]|$)/);
      if (!taskId || !tm) return;
      const btn = document.createElement('span');
      btn.className = 'tag-remove-btn';
      btn.textContent = '×';
      btn.title = 'Quitar etiqueta de la tarea';
      btn.addEventListener('click', async (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        try {
          const res = await fetch(removeUrlBase.replace('/0/', '/' + taskId + '/'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ tag_id: Number(tm[1]) }),
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok || !data.ok) throw new Error(data.error || 'No se pudo quitar la etiqueta');
          window.location.reload();
        } catch (e) {
          alert(e.message || 'No se pudo quitar la etiqueta');
        }
      });
      a.appendChild(btn);
    }
    document.querySelectorAll('main a.taglink[href*="/tags/"]').forEach(attachTagRemove);
    window.gtdAttachTagRemove = attachTagRemove;
  })();

  (function initSidebarDnd(){
    const taskMoveUrlBase = URLS.task_move;
    const taskDuplicateUrlBase = URLS.task_duplicate;
    // Arrastrar una tarea con Ctrl o Alt (o ambas) la duplica en el destino en vez de moverla.
    const wantsCopy = (ev, payload) => !!(payload && payload.kind === 'task' && ev && (ev.ctrlKey || ev.altKey));
    const projectMoveUrlBase = URLS.project_move;
    const folderMoveUrlBase = URLS.folder_move;
    let dragPayload = null;

    function clearDropHighlights() {
      document.querySelectorAll('.dnd-drop-active').forEach((el) => el.classList.remove('dnd-drop-active'));
    }

    function targetAccepts(dropType, payload, targetId) {
      if (!payload) return false;
      if (payload.kind === 'task') {
        return (dropType === 'folder' || dropType === 'project') && Number.isFinite(targetId);
      }
      if (payload.kind === 'project') {
        return dropType === 'folder' && Number.isFinite(targetId);
      }
      if (payload.kind === 'folder') {
        return dropType === 'folder' && Number.isFinite(targetId) && targetId !== payload.id;
      }
      return false;
    }

    async function postJson(url, body) {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(body),
      });
      let data = {};
      try { data = await res.json(); } catch (_) {}
      if (!res.ok || !data.ok) {
        throw new Error((data && data.error) ? data.error : 'No se pudo completar la operación');
      }
      return data;
    }

    function payloadFromTransfer(ev) {
      const raw = ev && ev.dataTransfer ? (ev.dataTransfer.getData('text/plain') || '') : '';
      const txt = String(raw || '').trim();
      if (!txt) return null;
      if (txt.startsWith('task:')) {
        const id = Number(txt.slice(5));
        if (Number.isFinite(id)) return { kind: 'task', id };
      }
      if (txt.startsWith('sidebar-project:')) {
        const id = Number(txt.slice('sidebar-project:'.length));
        if (Number.isFinite(id)) return { kind: 'project', id };
      }
      if (txt.startsWith('sidebar-folder:')) {
        const id = Number(txt.slice('sidebar-folder:'.length));
        if (Number.isFinite(id)) return { kind: 'folder', id };
      }
      return null;
    }

    window.gtdDnd = { payloadFromTransfer, targetAccepts };

    document.querySelectorAll('.js-draggable-task').forEach((el) => {
      el.addEventListener('dragstart', (ev) => {
        const id = Number(el.getAttribute('data-task-id'));
        if (!Number.isFinite(id)) return;
        dragPayload = { kind: 'task', id };
        ev.dataTransfer.effectAllowed = 'copyMove';
        ev.dataTransfer.setData('text/plain', `task:${id}`);
        el.classList.add('dnd-dragging');
      });

      el.addEventListener('dragend', () => {
        el.classList.remove('dnd-dragging');
        clearDropHighlights();
        dragPayload = null;
      });
    });

    document.querySelectorAll('.js-draggable-sidebar-project').forEach((el) => {
      el.addEventListener('dragstart', (ev) => {
        const id = Number(el.getAttribute('data-project-id'));
        dragPayload = { kind: 'project', id };
        ev.dataTransfer.effectAllowed = 'move';
        ev.dataTransfer.setData('text/plain', `sidebar-project:${id}`);
        el.classList.add('dnd-dragging');
      });

      el.addEventListener('dragend', () => {
        el.classList.remove('dnd-dragging');
        clearDropHighlights();
        dragPayload = null;
      });
    });

    document.querySelectorAll('.js-draggable-sidebar-folder').forEach((el) => {
      el.addEventListener('dragstart', (ev) => {
        const id = Number(el.getAttribute('data-folder-id'));
        dragPayload = { kind: 'folder', id };
        ev.dataTransfer.effectAllowed = 'move';
        ev.dataTransfer.setData('text/plain', `sidebar-folder:${id}`);
        el.classList.add('dnd-dragging');
      });

      el.addEventListener('dragend', () => {
        el.classList.remove('dnd-dragging');
        clearDropHighlights();
        dragPayload = null;
      });
    });

    // Al mantener el arrastre sobre una carpeta colapsada con hijos, se expande
    const EXPAND_DELAY_MS = 600;
    let hoverFolderEl = null;
    let hoverFolderSince = 0;
    function maybeExpandFolder(el){
      if (hoverFolderEl !== el) {
        hoverFolderEl = el;
        hoverFolderSince = Date.now();
        return;
      }
      if (Date.now() - hoverFolderSince < EXPAND_DELAY_MS) return;
      const toggle = el.querySelector('.tree-toggle-icon');
      const node = el.closest('.tree-node');
      const body = node ? node.querySelector(':scope > .tree-children') : null;
      if (toggle && body && body.style.display === 'none') toggle.click();
    }
    document.addEventListener('dragend', () => { hoverFolderEl = null; });
    document.addEventListener('drop', () => { hoverFolderEl = null; });

    document.querySelectorAll('.js-drop-target').forEach((el) => {
      el.addEventListener('dragover', (ev) => {
        if (!dragPayload) {
          dragPayload = payloadFromTransfer(ev);
        }
        const dropType = (el.getAttribute('data-drop-type') || '').toLowerCase();
        const targetId = Number(el.getAttribute('data-target-id'));
        if (dropType === 'folder' && el.classList.contains('tree-head')) maybeExpandFolder(el);
        if (!targetAccepts(dropType, dragPayload, targetId)) return;
        ev.preventDefault();
        ev.dataTransfer.dropEffect = wantsCopy(ev, dragPayload) ? 'copy' : 'move';
        el.classList.add('dnd-drop-active');
      });

      el.addEventListener('dragleave', (ev) => {
        el.classList.remove('dnd-drop-active');
        if (hoverFolderEl === el && !el.contains(ev.relatedTarget)) hoverFolderEl = null;
      });

      el.addEventListener('drop', async (ev) => {
        if (!dragPayload) {
          dragPayload = payloadFromTransfer(ev);
        }
        const dropType = (el.getAttribute('data-drop-type') || '').toLowerCase();
        const targetId = Number(el.getAttribute('data-target-id'));
        if (!targetAccepts(dropType, dragPayload, targetId)) return;

        ev.preventDefault();
        ev.stopPropagation();
        el.classList.remove('dnd-drop-active');

        const live = window.gtdLive;
        const payload = dragPayload;
        try {
          if (wantsCopy(ev, payload)) {
            const data = await postJson(taskDuplicateUrlBase.replace('/0/', `/${payload.id}/`), {
              target_type: dropType,
              target_id: targetId,
            });
            live.setCounts(data.counts);
            if (data.warning) window.alert(data.warning);
            // La copia solo se ve sin recargar si cae fuera de esta vista.
            if (live.taskStillFits(dropType, targetId)) live.reload();
          } else if (payload.kind === 'task') {
            const data = await postJson(taskMoveUrlBase.replace('/0/', `/${payload.id}/`), {
              target_type: dropType,
              target_id: targetId,
            });
            if (!live.taskStillFits(dropType, targetId)) live.removeTask(payload.id);
            live.setCounts(data.counts);
            if (data.warning) window.alert(data.warning);
          } else if (payload.kind === 'project') {
            await postJson(projectMoveUrlBase.replace('/0/', `/${payload.id}/`), {
              folder_id: targetId,
            });
            if (!live.projectStillFits(targetId)) {
              document.querySelectorAll(
                `main [data-project-id="${payload.id}"], main [data-drop-type="project"][data-target-id="${payload.id}"]`
              ).forEach((row) => row.remove());
            }
            if (!live.moveProjectInTree(payload.id, targetId)) live.reload();
          } else if (payload.kind === 'folder') {
            await postJson(folderMoveUrlBase.replace('/0/', `/${payload.id}/`), {
              parent_id: targetId,
            });
            if (!live.moveFolderInTree(payload.id, targetId)) live.reload();
          }
        } catch (err) {
          window.alert(err && err.message ? err.message : (wantsCopy(ev, payload) ? 'Error al duplicar' : 'Error al mover'));
        }
      });
    });
  })();
})();
