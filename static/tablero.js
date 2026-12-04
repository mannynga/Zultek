// Tablero: pide los numeros a la API (MongoDB) y los pinta. Se actualiza solo.
(function () {
  var raiz = document.getElementById('tablero');
  if (!raiz) return;
  var API = raiz.dataset.api;
  var aviso = document.getElementById('tablero-aviso');
  function $(id) { return document.getElementById(id); }

  function barra(estado, etiqueta, n, maximo) {
    var fila = document.createElement('div'); fila.className = 'sp-barra'; fila.dataset.estado = estado;
    var t = document.createElement('span'); t.textContent = etiqueta;
    var pista = document.createElement('div'); pista.className = 'sp-barra-pista';
    var rell = document.createElement('div'); rell.className = 'sp-barra-relleno';
    rell.style.width = (maximo ? Math.round(n * 100 / maximo) : 0) + '%';
    pista.appendChild(rell);
    var b = document.createElement('b'); b.textContent = n;
    fila.appendChild(t); fila.appendChild(pista); fila.appendChild(b);
    return fila;
  }

  function pintar(d) {
    $('n-total').textContent = d.total;
    $('n-activas').textContent = d.activas;
    $('n-utilizadas').textContent = d.utilizadas;
    $('n-nousables').textContent = d.vencidas + d.canceladas;
    $('n-detalle').textContent = d.vencidas + ' vencidas · ' + d.canceladas + ' canceladas';

    var maximo = Math.max(d.activas, d.utilizadas, d.vencidas, d.canceladas, 1);
    var g = $('grafica'); g.textContent = '';
    g.appendChild(barra('ACTIVO', 'Activas', d.activas, maximo));
    g.appendChild(barra('UTILIZADO', 'Utilizadas', d.utilizadas, maximo));
    g.appendChild(barra('VENCIDO', 'Vencidas', d.vencidas, maximo));
    g.appendChild(barra('CANCELADO', 'Canceladas', d.canceladas, maximo));

    $('mas-solicitado').textContent = d.mas_solicitado
      ? d.mas_solicitado.nombre + ' (' + d.mas_solicitado.unidades + ' unidades)'
      : 'Todavía no hay pedidos.';

    var cuerpo = $('tabla-ultimas'); cuerpo.textContent = '';
    if (!d.ultimas.length) {
      var f = document.createElement('tr'), c = document.createElement('td');
      c.colSpan = 3; c.className = 'text-secondary'; c.textContent = 'Todavía no hay validaciones.';
      f.appendChild(c); cuerpo.appendChild(f);
    }
    d.ultimas.forEach(function (u) {
      var tr = document.createElement('tr');
      var a = document.createElement('td'); a.textContent = u.folio;
      var b = document.createElement('td');
      var s = document.createElement('span'); s.className = 'sp-estado'; s.dataset.estado = u.estado; s.textContent = u.estado;
      b.appendChild(s);
      var h = document.createElement('td'); h.textContent = u.hora;
      tr.appendChild(a); tr.appendChild(b); tr.appendChild(h); cuerpo.appendChild(tr);
    });
    $('actualizado').textContent = d.actualizado_en;
  }

  function cargar() {
    return fetch(API, { cache: 'no-store', credentials: 'same-origin' })
      .then(function (r) {
        if (r.status === 403) throw new Error('permiso');
        if (!r.ok) throw new Error('error');
        return r.json();
      })
      .then(function (d) { aviso.textContent = ''; pintar(d); })
      .catch(function (e) {
        aviso.textContent = e.message === 'permiso'
          ? 'No tienes permiso. Inicia sesión como administrador.'
          : 'No se pudieron cargar los datos. Revisa tu conexión.';
      });
  }

  $('btn-actualizar').addEventListener('click', cargar);
  setInterval(function () { if (!document.hidden) cargar(); }, 10000);
  cargar();
})();
