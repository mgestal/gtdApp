// Registro del service worker y aviso de instalación de la PWA.
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register((window.GTD_CONFIG || {}).urls.service_worker).catch(function (err) {
      console.warn("No se pudo registrar el service worker:", err);
    });
  });
}

window.__gtdInstallPromptAvailable = false;
window.addEventListener("beforeinstallprompt", function () {
  window.__gtdInstallPromptAvailable = true;
});
