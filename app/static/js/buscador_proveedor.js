// static/js/buscador_proveedor.js
(() => {
  const MIN = 2;
  const dlg = document.getElementById('dlg-proveedor');
  if (!dlg) return;

  const q = dlg.querySelector('#dlg-prov-q');
  const btnBuscar = dlg.querySelector('#dlg-prov-buscar');
  const msg = dlg.querySelector('#dlg-prov-msg');
  const filas = dlg.querySelector('#dlg-prov-filas');

  let alSeleccionar = null;
  let controlador = null;

  const mensaje = (t) => { msg.textContent = t || ''; };
  const detalle = (d, porDefecto) => (typeof d.detail === 'string' ? d.detail : porDefecto);

  /* ============ PARTE 1: componente (no conoce ningún campo) ============ */

  const elegir = (p) => {
    dlg.close();
    if (alSeleccionar) alSeleccionar(p);
  };

  const pintar = (items) => {
    const trs = items.map((p) => {
      const tr = document.createElement('tr');
      tr.tabIndex = 0;
      const c1 = document.createElement('td'); c1.textContent = p.codigo;   // textContent: sin HTML
      const c2 = document.createElement('td'); c2.textContent = p.nombre;
      tr.append(c1, c2);
      tr.addEventListener('click', () => elegir(p));
      tr.addEventListener('keydown', (e) => { if (e.key === 'Enter') elegir(p); });
      return tr;
    });
    filas.replaceChildren(...trs);
  };

  const buscar = async () => {
    const texto = q.value.trim();
    if (!texto) { filas.replaceChildren(); mensaje('Escriba un código o nombre para buscar.'); return; }
    if (texto.length < MIN) { mensaje(`Ingrese al menos ${MIN} caracteres.`); return; }

    if (controlador) controlador.abort();
    controlador = new AbortController();
    mensaje('Buscando...');

    try {
      const r = await fetch('/proveedores/buscar?q=' + encodeURIComponent(texto),
        { signal: controlador.signal });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) {
        filas.replaceChildren();
        mensaje(detalle(d, 'No fue posible realizar la consulta.'));
        return;
      }
      pintar(d.items);
      if (!d.items.length) mensaje('No se encontraron proveedores.');
      else if (d.hay_mas) mensaje('Hay más resultados. Refine la búsqueda para verlos todos.');
      else mensaje(`${d.items.length} proveedor(es) encontrado(s).`);
    } catch (e) {
      if (e.name !== 'AbortError') {
        filas.replaceChildren();
        mensaje('No fue posible realizar la consulta.');
      }
    }
  };

  btnBuscar.addEventListener('click', buscar);
  q.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); buscar(); } });
  dlg.querySelector('[data-cerrar]').addEventListener('click', () => dlg.close());

  // API pública: cada pantalla decide qué hacer con el resultado
  window.abrirBuscadorProveedor = ({ onSeleccionar, textoInicial = '' } = {}) => {
    alSeleccionar = onSeleccionar;
    q.value = textoInicial;
    filas.replaceChildren();
    mensaje('');
    dlg.showModal();
    q.focus();
    if (textoInicial.trim().length >= MIN) buscar();
  };

  /* ============ PARTE 2: conexión con las pantallas (por data-*) ============ */

  const $ = (sel) => (sel ? document.querySelector(sel) : null);
  const aviso = (campo, texto) => {
    const m = $(campo.dataset.msg);
    if (m) m.textContent = texto || '';
  };

  // Lupas: <button data-proveedor-lupa data-codigo="#id" data-nombre="#id">
  document.querySelectorAll('[data-proveedor-lupa]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const campoCodigo = $(btn.dataset.codigo);
      const campoNombre = $(btn.dataset.nombre);   // opcional (el filtro no lo usa)
      window.abrirBuscadorProveedor({
        textoInicial: campoCodigo ? campoCodigo.value.trim() : '',
        onSeleccionar: (p) => {
          if (campoCodigo) {
            campoCodigo.value = p.codigo;
            campoCodigo.setCustomValidity('');
            aviso(campoCodigo, '');
          }
          if (campoNombre) campoNombre.value = p.nombre;
        },
      });
    });
  });

  // Campo de código con validación: <input data-proveedor-codigo data-nombre="#id" data-msg="#id">
  document.querySelectorAll('[data-proveedor-codigo]').forEach((campo) => {
    const nombre = $(campo.dataset.nombre);
    let ctrl = null;

    // Si la pantalla ya viene con código y nombre, está validado; si no, queda pendiente
    campo.setCustomValidity(campo.value.trim() && nombre && !nombre.value ? 'Valide el proveedor.' : '');

    // Cambió el código: se borra el nombre anterior y se invalida hasta validar de nuevo
    campo.addEventListener('input', () => {
      if (nombre) nombre.value = '';
      aviso(campo, '');
      campo.setCustomValidity(campo.value.trim() ? 'Valide el proveedor.' : '');
    });

    const validar = async () => {
      const codigo = campo.value.trim();
      if (!codigo) return;                         // vacío: no consulta
      if (nombre && nombre.value) return;          // ya validado

      if (ctrl) ctrl.abort();
      ctrl = new AbortController();
      try {
        const r = await fetch(
          '/proveedores/' + encodeURIComponent(codigo),
          { signal: ctrl.signal }
        );
        const d = await r.json().catch(() => ({}));
        if (campo.value.trim() !== codigo) return; // cambió mientras consultaba: se ignora
        if (r.ok) {
          if (nombre) nombre.value = d.nombre;
          campo.setCustomValidity('');
          aviso(campo, '');
        } else {
          aviso(campo, detalle(d, 'No fue posible validar la identificación.'));
        }
      } catch (e) {
        if (e.name !== 'AbortError') aviso(campo, 'No fue posible validar la identificación.');
      }
    };

    campo.addEventListener('blur', validar);                      // al salir del campo
    campo.addEventListener('keydown', (e) => {                    // o con Enter
      if (e.key === 'Enter') { e.preventDefault(); validar(); }   // sin enviar el formulario
    });
  });
  const campoFiltro = document.querySelector('#campo');
  const lupaProveedor = document.querySelector('#lupa-prov');

  function actualizarLupaProveedor() {
    if (!campoFiltro || !lupaProveedor) return;

    const esProveedor = campoFiltro.value === 'proveedor';

    lupaProveedor.hidden = !esProveedor;
    lupaProveedor.disabled = !esProveedor;
  }

  if (campoFiltro) {
    campoFiltro.addEventListener('change', actualizarLupaProveedor);
    actualizarLupaProveedor();
  }
})();