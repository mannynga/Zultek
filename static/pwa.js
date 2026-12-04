// PWA: registra el service worker y ofrece "Instalar app" cuando el navegador lo permite.
(function () {
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {});
    });
  }
  var boton = document.getElementById('btn-instalar');
  var evento = null;
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault(); evento = e;
    if (boton) boton.hidden = false;
  });
  if (boton) {
    boton.addEventListener('click', function () {
      if (!evento) return;
      evento.prompt();
      evento.userChoice.finally(function () { evento = null; boton.hidden = true; });
    });
  }
  window.addEventListener('appinstalled', function () { if (boton) boton.hidden = true; });
})();
