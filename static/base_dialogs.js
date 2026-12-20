// Diálogos comunes: nueva tarea y confirmación de cierre de sesión.
(function () {
  const dlg = document.getElementById('addTaskModal');
  const openBtns = document.querySelectorAll('#openAddTask, .js-open-add-task');
  const closeBtn = document.getElementById('closeAddTask');
  const cancelBtn = document.getElementById('cancelAddTask');

  const preset = document.getElementById('recPreset');
  const rule = document.getElementById('recRule');

  if (preset && rule) preset.addEventListener('change', () => { rule.value = preset.value; });

  function openModal() { if (dlg && dlg.showModal) dlg.showModal(); }
  function closeModal() { if (dlg && dlg.close) dlg.close(); }

  openBtns.forEach((openBtn) => openBtn.addEventListener('click', openModal));
  if (closeBtn) closeBtn.addEventListener('click', closeModal);
  if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

  if (dlg) {
    dlg.addEventListener('click', (e) => {
      const rect = dlg.getBoundingClientRect();
      const inDialog = rect.top <= e.clientY && e.clientY <= rect.top + rect.height
                    && rect.left <= e.clientX && e.clientX <= rect.left + rect.width;
      if (!inDialog) closeModal();
    });
  }

  // Logout confirmation modal
  const logoutBtn = document.getElementById('logoutBtn');
  const logoutConfirmModal = document.getElementById('logoutConfirmModal');
  const confirmLogoutBtn = document.getElementById('confirmLogout');
  const cancelLogoutBtn = document.getElementById('cancelLogout');
  const closeLogoutConfirmBtn = document.getElementById('closeLogoutConfirm');
  const logoutForm = document.getElementById('logoutForm');

  if (logoutBtn) {
    logoutBtn.addEventListener('click', () => {
      if (logoutConfirmModal && logoutConfirmModal.showModal) {
        logoutConfirmModal.showModal();
      }
    });
  }

  if (confirmLogoutBtn) {
    confirmLogoutBtn.addEventListener('click', () => {
      if (logoutForm) logoutForm.submit();
    });
  }

  if (cancelLogoutBtn) {
    cancelLogoutBtn.addEventListener('click', () => {
      if (logoutConfirmModal && logoutConfirmModal.close) {
        logoutConfirmModal.close();
      }
    });
  }

  if (closeLogoutConfirmBtn) {
    closeLogoutConfirmBtn.addEventListener('click', () => {
      if (logoutConfirmModal && logoutConfirmModal.close) {
        logoutConfirmModal.close();
      }
    });
  }

  if (logoutConfirmModal) {
    logoutConfirmModal.addEventListener('click', (e) => {
      const rect = logoutConfirmModal.getBoundingClientRect();
      const inDialog = rect.top <= e.clientY && e.clientY <= rect.top + rect.height
                    && rect.left <= e.clientX && e.clientX <= rect.left + rect.width;
      if (!inDialog) logoutConfirmModal.close();
    });
  }
})();
