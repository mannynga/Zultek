// Escaner de pases: verde (aceptado), rojo (rechazado), amarillo (revisar).
(function () {
  var raiz = document.getElementById('escaner');
  if (!raiz) return;
  var API = raiz.dataset.api;
  var panel = document.getElementById('resultado');
  var titulo = document.getElementById('res-titulo');
  var detalle = document.getElementById('res-detalle');
  var estadoLector = document.getElementById('lector-estado');
  var ocupado = false, lector = null;
  var CDN = 'https://cdnjs.cloudflare.com/ajax/libs/html5-qrcode/2.3.8/html5-qrcode.min.js';
  var LOCAL = '/static/html5-qrcode.min.js';

  function linea(texto) {
    var p = document.createElement('div'); p.textContent = texto; return p;
  }

  function mostrar(color, texto, lineas, extra) {
    panel.className = 'sp-res sp-res-' + color;
    titulo.textContent = texto;
    detalle.textContent = '';
    (lineas || []).forEach(function (l) { detalle.appendChild(linea(l)); });
    if (extra) detalle.appendChild(extra);
    panel.hidden = false;
  }

  function pausar() { try { if (lector) lector.pause(true); } catch (e) {} }
  function reanudar() { try { if (lector) lector.resume(); } catch (e) {} }

  function validar(texto) {
    if (ocupado) return;
    ocupado = true;
    pausar();
    estadoLector.textContent = 'Validando…';
    fetch(API, {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ codigo: texto })
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { return { r: r, d: d }; });
    }).then(function (x) {
      var d = x.d || {};
      estadoLector.textContent = '';
      if (d.resultado === 'ACEPTADO') {
        var lista = document.createElement('ul');
        (d.productos || []).forEach(function (p) {
          var li = document.createElement('li'); li.textContent = p.cantidad + ' × ' + p.nombre; lista.appendChild(li);
        });
        mostrar('verde', '✔ ACEPTADO', ['Folio: ' + d.folio, 'Validado: ' + d.validado_txt], lista);
        if (navigator.vibrate) navigator.vibrate(200);
      } else if (d.resultado === 'RECHAZADO') {
        var l = [];
        if (d.folio) l.push('Folio: ' + d.folio);
        l.push(d.mensaje || 'Pase no válido.');
        if (d.estado === 'UTILIZADO' && d.validado_txt) l.push('Primer acceso: ' + d.validado_txt);
        mostrar('rojo', '✖ RECHAZADO · ' + (d.estado === 'NO_ENCONTRADO' ? 'NO ENCONTRADO' : d.estado), l);
        if (navigator.vibrate) navigator.vibrate([120, 80, 120]);
      } else {
        var msg = d.error || d.mensaje || 'Respuesta inesperada del servidor.';
        if (x.r.status === 403) msg = 'No tienes permiso. Inicia sesión como administrador.';
        mostrar('amarillo', '⚠ REVISAR', [msg]);
      }
    }).catch(function () {
      estadoLector.textContent = '';
      mostrar('amarillo', '⚠ REVISAR', ['Problema de conexión. Revisa internet e intenta de nuevo.']);
    });
  }

  document.getElementById('btn-siguiente').addEventListener('click', function () {
    panel.hidden = true; ocupado = false; estadoLector.textContent = ''; reanudar();
  });

  document.getElementById('form-manual').addEventListener('submit', function (e) {
    e.preventDefault();
    var campo = document.getElementById('codigo-manual');
    var valor = campo.value.trim();
    if (!valor) return;
    ocupado = false; validar(valor); campo.value = '';
  });

  function cargar(src) {
    return new Promise(function (ok, no) {
      var s = document.createElement('script');
      s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s);
    });
  }

  function iniciar() {
    if (typeof Html5Qrcode === 'undefined') throw new Error('sin libreria');
    lector = new Html5Qrcode('lector');
    return lector.start({ facingMode: 'environment' },
      { fps: 10, qrbox: { width: 240, height: 240 } },
      function (texto) { validar(texto); }, function () {})
      .then(function () { estadoLector.textContent = 'Apunta la cámara al código QR.'; })
      .catch(function () {
        estadoLector.textContent = 'No se pudo usar la cámara. Da permiso al navegador o escribe el folio abajo.';
      });
  }

  cargar(CDN).catch(function () { return cargar(LOCAL); })
    .then(iniciar)
    .catch(function () {
      estadoLector.textContent = 'No se pudo cargar el lector de QR. Escribe el folio abajo.';
    });
})();
