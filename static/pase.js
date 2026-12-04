// Pase digital: estado en vivo, cuenta regresiva y compartir.
(function () {
  var raiz = document.getElementById('pase');
  if (!raiz) return;
  var API = raiz.dataset.api, ENLACE = raiz.dataset.enlace, FOLIO = raiz.dataset.folio;
  var elEstado = document.getElementById('pase-estado');
  var elMotivo = document.getElementById('pase-motivo');
  var elCuenta = document.getElementById('pase-cuenta');
  var elUso = document.getElementById('pase-uso');
  var elUsoTxt = document.getElementById('pase-uso-txt');
  var elAviso = document.getElementById('pase-aviso');
  var segundos = parseInt(raiz.dataset.segundos, 10) || 0;
  var estado = raiz.dataset.estado;
  var temporizador = null, sondeo = null;

  function aviso(texto) { elAviso.textContent = texto || ''; }

  function formato(s) {
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    if (h >= 24) return Math.floor(h / 24) + ' d ' + (h % 24) + ' h';
    if (h > 0) return h + ' h ' + m + ' min';
    return m + ':' + (r < 10 ? '0' : '') + r + ' min';
  }

  function pintarCuenta() {
    if (estado !== 'ACTIVO' || segundos <= 0) { elCuenta.hidden = true; return; }
    elCuenta.hidden = false;
    elCuenta.textContent = 'Vence en ' + formato(segundos);
  }

  function aplicar(d) {
    estado = d.estado;
    raiz.dataset.estado = d.estado;
    elEstado.textContent = d.estado;
    elEstado.dataset.estado = d.estado;
    elMotivo.textContent = d.motivo;
    segundos = d.segundos_restantes || 0;
    if (d.utilizado_txt) { elUso.hidden = false; elUsoTxt.textContent = d.utilizado_txt; }
    pintarCuenta();
  }

  function consultar(manual) {
    return fetch(API, { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (d) { aplicar(d); if (manual) aviso('Estado actualizado.'); else aviso(''); })
      .catch(function () { aviso(manual ? 'Sin conexión: no se pudo actualizar.' : ''); });
  }

  // Cuenta regresiva local (solo informa; el servidor decide).
  temporizador = setInterval(function () {
    if (estado !== 'ACTIVO') return;
    if (segundos > 0) { segundos -= 1; pintarCuenta(); if (segundos === 0) consultar(false); }
  }, 1000);

  // El pase cambia solo cuando lo escanean (se revisa cada 5 s mientras esté ACTIVO).
  sondeo = setInterval(function () {
    if (estado !== 'ACTIVO' || document.hidden) return;
    consultar(false);
  }, 5000);

  document.getElementById('btn-actualizar').addEventListener('click', function () { consultar(true); });

  // Compartir: menú nativo del celular; si no existe, copia el enlace.
  document.getElementById('btn-compartir').addEventListener('click', function () {
    var datos = { title: 'Pase Zultek ' + FOLIO, text: 'Mi pase de compra Zultek (folio ' + FOLIO + ')', url: ENLACE };
    if (navigator.share) {
      navigator.share(datos).catch(function () {});
    } else if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(ENLACE).then(function () { aviso('Enlace copiado.'); },
        function () { aviso('Copia este enlace: ' + ENLACE); });
    } else {
      aviso('Copia este enlace: ' + ENLACE);
    }
  });

  pintarCuenta();
})();
