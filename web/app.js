// Estado de la aplicación, navegación y acciones.

const App = {
  proyecto: null,
  archivos: {},
  nombre: "",
  vista: "inicio",
  estado: { archivo: null, hallazgo: null, pestana: "que", vistaArreglo: false,
            archivoMapa: null, funcion: null, camino: null, velocidad: 1,
            archivoPrueba: null, funcionPrueba: null },
  ciudad: null,

  iniciar() {
    Vistas.inicio(); Vistas.ayuda();
    this.conectarInicio();
    $$("#menu button").forEach(b => b.onclick = () => this.ir(b.dataset.vista));
    this.marcarMenu();
    const estado = $("#estado-motor");
    Motor.iniciar().then(() => { estado.className = "motor listo"; estado.lastElementChild.textContent = "Motor listo (Python en el navegador)"; })
      .catch(e => { estado.className = "motor error"; estado.lastElementChild.textContent = "El motor no cargó: revisa la conexión"; console.error(e); });
    Presentacion.preparar();
    document.addEventListener("click", e => this.clic(e));
    window.addEventListener("resize", () => this.ciudad && this.vista === "mapa" && this.ciudad.ajustar());
  },

  marcarMenu() {
    $$("#menu button").forEach(b => {
      b.classList.toggle("activo", b.dataset.vista === this.vista);
      b.classList.toggle("bloqueado", !!b.dataset.necesita && !this.proyecto);
    });
    $("#proyecto-actual span").textContent = this.proyecto ? this.nombre : "Sin proyecto";
  },

  ir(vista) {
    if (this.ciudad && vista !== "mapa") this.ciudad.detener();
    this.vista = vista;
    $$(".vista").forEach(v => v.classList.toggle("activa", v.id === "vista-" + vista));
    this.marcarMenu();
    this.pintar();
    $("main").scrollTop = 0;
    // En el celular el menú es una fila que se desliza: deja visible el botón activo.
    const menu = $("#menu"), b = $("#menu button.activo");
    if (b && menu.scrollWidth > menu.clientWidth) menu.scrollLeft += b.getBoundingClientRect().left - menu.getBoundingClientRect().left - (menu.clientWidth - b.offsetWidth) / 2;
  },

  pintar() {
    const p = this.proyecto;
    if (this.vista === "salud") Vistas.salud(p);
    if (this.vista === "errores") Vistas.errores(p, this.estado);
    if (this.vista === "mapa") this.pintarMapa();
    if (this.vista === "pruebas") this.pintarPruebas();
    if (this.vista === "laboratorio") Laboratorio.mostrar();
  },

  // ------------------------------------------------------------------ cargar
  conectarInicio() {
    $("#btn-ejemplo").onclick = () => this.cargar(() => Fuentes.ejemplo());
    $("#btn-carpeta").onclick = () => $("#in-carpeta").click();
    $("#btn-archivos").onclick = () => $("#in-archivos").click();
    $("#in-carpeta").onchange = e => this.cargar(() => Fuentes.desdeArchivos([...e.target.files]));
    $("#in-archivos").onchange = e => this.cargar(() => Fuentes.desdeArchivos([...e.target.files]));
    $("#btn-github").onclick = () => this.cargar(() => Fuentes.github($("#in-github").value,
      (n, t) => cortina(`Descargando de GitHub… ${n} de ${t}`)));
    $("#in-github").onkeydown = e => { if (e.key === "Enter") $("#btn-github").click(); };
    const zona = $("#soltar");
    ["dragenter", "dragover"].forEach(t => zona.addEventListener(t, e => { e.preventDefault(); zona.classList.add("encima"); }));
    ["dragleave", "drop"].forEach(t => zona.addEventListener(t, () => zona.classList.remove("encima")));
    zona.addEventListener("drop", e => { e.preventDefault(); const items = e.dataTransfer.items; this.cargar(() => Fuentes.desdeArrastre(items)); });
  },

  async cargar(obtener) {
    try {
      cortina("Leyendo archivos…");
      await pintar();
      const { nombre, archivos } = await obtener();
      if (!Object.keys(archivos).length) throw new Error("No se encontraron archivos .py ni .java");
      cortina(Motor.api ? "Revisando " + plural(Object.keys(archivos).length, "archivo", "archivos") + "…" : "Preparando el motor de Python (solo la primera vez)…");
      await Motor.listo;
      cortina("Revisando " + plural(Object.keys(archivos).length, "archivo", "archivos") + "…");
      await pintar();
      this.archivos = archivos; this.nombre = nombre;
      await this.analizar();
      cortina(false);
      aviso(`${nombre}: ${plural(this.proyecto.archivos.length, "archivo revisado", "archivos revisados")}`);
      this.ir("salud");
    } catch (e) {
      cortina(false);
      aviso(e.message || String(e), "mal");
      console.error(e);
    }
  },

  async analizar() {
    this.proyecto = await Motor.analizar(this.archivos, this.nombre);
    const p = this.proyecto;
    const primero = [...p.archivos].sort((a, b) => (a.salud ?? 101) - (b.salud ?? 101))[0];
    if (!p.archivos.some(a => a.nombre === this.estado.archivo)) this.estado.archivo = primero ? primero.nombre : null;
    const conFunciones = p.archivos.find(a => a.nombre === this.estado.archivoMapa && a.funciones.some(f => f.nombre === this.estado.funcion));
    if (!conFunciones) {
      const conCerrados = p.archivos.flatMap(a => a.funciones.map(f => [a, f])).find(([, f]) => f.caminos.some(c => c.cerrado))
        || p.archivos.flatMap(a => a.funciones.map(f => [a, f]))[0];
      if (conCerrados) { this.estado.archivoMapa = conCerrados[0].nombre; this.estado.funcion = conCerrados[1].nombre; }
    }
    this.marcarMenu();
  },

  archivoActual() { return this.proyecto.archivos.find(a => a.nombre === this.estado.archivo); },

  // ------------------------------------------------------------------ clics (delegados)
  clic(e) {
    const t = e.target.closest("[data-archivo], [data-hallazgo], [data-pestana], [data-camino], [data-vel], [data-prueba], button[id]");
    if (!t) return;
    if (t.dataset.archivo && t.closest("#vista-salud")) { this.estado.archivo = t.dataset.archivo; this.estado.hallazgo = null; this.ir("errores"); return; }
    if (t.dataset.archivo && t.closest("#vista-errores")) { this.estado.archivo = t.dataset.archivo; this.estado.hallazgo = null; this.estado.vistaArreglo = false; this.pintar(); return; }
    if (t.dataset.hallazgo !== undefined && t.closest("#vista-errores")) { this.elegirHallazgo(+t.dataset.hallazgo); return; }
    if (t.dataset.pestana) { this.pestana(t.dataset.pestana); return; }
    if (t.dataset.camino !== undefined) { this.jugarCamino(+t.dataset.camino); return; }
    if (t.dataset.vel) { this.estado.velocidad = +t.dataset.vel; if (this.ciudad) this.ciudad.velocidad = this.estado.velocidad; $$("#velocidades [data-vel]").forEach(b => b.classList.toggle("activo", b === t)); return; }
    if (t.dataset.prueba) { const [a, f] = t.dataset.prueba.split("::"); this.estado.archivoPrueba = a; this.estado.funcionPrueba = f; this.pintarPruebas(); return; }
    const acciones = {
      "btn-ir-errores": () => this.ir("errores"),
      "btn-mas-compleja": () => this.verMapa(this.proyecto.mas_compleja.archivo, this.proyecto.mas_compleja.nombre),
      "btn-descargar-archivo": () => descargar(this.estado.archivo.split("/").pop(), this.archivoActual().codigo),
      "zoom-mas": () => this.ciudad.zoom(1.2), "zoom-menos": () => this.ciudad.zoom(1 / 1.2), "zoom-ajustar": () => this.ciudad.ajustar(true),
      "btn-saltar": () => this.ciudad.saltar(),
      "btn-detener": () => { this.ciudad.detener(); this.narrarReposo(); },
      "btn-todos": () => this.todosLosCaminos(),
      "btn-reporte": async () => descargar("reporte_" + this.nombre.replace(/\W+/g, "_") + ".md", await Motor.reporte()),
      "btn-reporte-copiar": async () => copiar(await Motor.reporte()),
      "btn-prueba-copiar": () => copiar(this.pruebaActual.codigo),
      "btn-prueba-descargar": () => descargar(this.nombreArchivoPrueba(), this.pruebaActual.codigo),
    };
    if (acciones[t.id]) acciones[t.id]();
  },

  // ------------------------------------------------------------------ errores
  elegirHallazgo(id) {
    this.estado.hallazgo = id; this.estado.vistaArreglo = false;
    if (!["que", "porque", "arreglar"].includes(this.estado.pestana)) this.estado.pestana = "que";
    const a = this.archivoActual();
    Vistas.pintarCodigo(a, this.estado);
    Vistas.detalleErrores(a, this.estado);
  },

  pestana(nombre) {
    this.estado.pestana = nombre;
    if (nombre !== "arreglar") this.estado.vistaArreglo = false;
    const a = this.archivoActual();
    const h = a.hallazgos.find(x => x.id === this.estado.hallazgo);
    if (!h) return;
    Vistas.pintarCodigo(a, this.estado);
    Vistas.detalleHallazgo(a, h, this.estado);
  },

  verArreglo() { this.estado.vistaArreglo = !this.estado.vistaArreglo; this.pestana("arreglar"); },

  async aplicarArreglo(id) {
    const a = this.archivoActual();
    const h = a.hallazgos.find(x => x.id === id);
    if (!h || !h.arreglo) return;
    const antes = a.salud;
    this.archivos[a.nombre] = h.arreglo.codigo;
    cortina("Comprobando el arreglo…"); await pintar();
    await this.analizar();
    cortina(false);
    const despues = this.archivoActual().salud;
    this.estado.hallazgo = null; this.estado.vistaArreglo = false; this.estado.pestana = "que";
    this.pintar();
    aviso(`Arreglo aplicado. Salud de ${a.nombre.split("/").pop()}: ${antes} → ${despues}`);
  },

  // ------------------------------------------------------------------ mapa
  verMapa(archivo, funcion, linea) {
    this.estado.archivoMapa = archivo; this.estado.funcion = funcion; this.estado.camino = null;
    this.ir("mapa");
    if (linea) {
      const f = this.funcionMapa();
      const i = f.caminos.findIndex(c => c.cerrado && c.aristas.some(id => f.aristas[id].cerrada && f.vertices.find(v => v.id === f.aristas[id].origen).linea === linea));
      if (i >= 0) setTimeout(() => this.jugarCamino(i), 400);
    }
  },

  funcionMapa() {
    const a = this.proyecto.archivos.find(x => x.nombre === this.estado.archivoMapa);
    return a && a.funciones.find(f => f.nombre === this.estado.funcion);
  },

  pintarMapa() {
    Vistas.mapa(this.proyecto, this.estado);
    if (!this.proyecto) return;
    const f = this.funcionMapa();
    if (!f) { $("#narracion").innerHTML = `<span class="tenue">Este proyecto no tiene funciones para dibujar.</span>`; return; }
    $("#sel-funcion").onchange = e => { const [a, n] = e.target.value.split("::"); this.estado.archivoMapa = a; this.estado.funcion = n; this.estado.camino = null; this.pintarMapa(); };
    const cerrados = f.caminos.filter(c => c.cerrado).length;
    $("#chips-funcion").innerHTML = `<span class="chip">complejidad ${f.complejidad}</span><span class="chip">${plural(f.caminos.length, "camino", "caminos")}</span>${cerrados ? `<span class="chip mal">${cerrados} imposible${cerrados > 1 ? "s" : ""}</span>` : `<span class="chip bien">todo alcanzable</span>`}`;
    this.ciudad = new Ciudad($("#lienzo"), {
      alNarrar: ev => this.narrarEvento(ev, f),
      alElegirVertice: v => this.explicarVertice(v, f),
      alElegirBarrera: a => { const i = f.caminos.findIndex(c => c.cerrado && c.aristas.includes(a.id)); if (i >= 0) this.jugarCamino(i); },
    });
    this.ciudad.velocidad = this.estado.velocidad;
    this.ciudad.dibujar(f);
    Vistas.caminos(f, this.estado.camino);
    Vistas.codigoMapa(this.archivoMapa(), f, null);
    this.narrarReposo();
  },

  archivoMapa() { return this.proyecto.archivos.find(x => x.nombre === this.estado.archivoMapa); },

  narrarReposo() {
    const f = this.funcionMapa();
    const cerrados = f.caminos.filter(c => c.cerrado).length;
    Vistas.narrar("map-2", `${esc(f.nombre)}() tiene ${plural(f.caminos.length, "camino", "caminos")}`,
      cerrados ? `${plural(cerrados, "es imposible", "son imposibles")}: busca las barreras rojas. Elige un camino a la derecha para recorrerlo.` : "Todos se pueden recorrer. Elige uno a la derecha o lanza todas las rutas.",
      cerrados ? "rojo" : "verde");
  },

  jugarCamino(i) {
    const f = this.funcionMapa();
    this.estado.camino = i;
    Vistas.caminos(f, i);
    this.ciudad.recorrer(f.caminos[i]);
  },

  async todosLosCaminos() {
    const f = this.funcionMapa();
    this.estado.camino = null; Vistas.caminos(f, null);
    const vivos = f.caminos.filter(c => !c.cerrado).length;
    Vistas.narrar("users", `${plural(Math.min(vivos, 6), "personaje recorre", "personajes recorren")} la función a la vez`, "Cada color es un camino posible.", "azul");
    const n = await this.ciudad.todos(f.caminos);
    if (this.vista === "mapa" && this.funcionMapa() === f)
      Vistas.narrar("chart-dots", `${plural(n, "camino recorrido", "caminos recorridos")}`,
        `${f.caminos.length - vivos ? plural(f.caminos.length - vivos, "camino es imposible", "caminos son imposibles") + " y nadie pudo pasar. " : ""}Bastan ${plural(vivos, "prueba", "pruebas")} para cubrir todos los caminos posibles.`, "verde");
  },

  narrarEvento(ev, f) {
    const v = ev.vertice, a = ev.arista;
    const archivo = this.archivoMapa();
    if (v && v.linea) Vistas.codigoMapa(archivo, f, ev.tipo === "decision" || ev.tipo === "bloqueo" ? v.linea : v.linea);
    const valores = ev.camino && ev.camino.valores && ev.camino.valores.length
      ? "Con " + ev.camino.valores.map(([t, x]) => `<code>${esc(t)}</code> = ${x ? "sí" : "no"}`).join(", ") : "";
    if (ev.tipo === "inicio") Vistas.narrar("user", `Empieza ${esc(f.nombre)}()`,
      ev.camino && ev.camino.cerrado ? "Este camino intenta llegar a un lugar imposible. Mira dónde se cierra la calle."
        : valores || "Este camino no depende de ninguna condición.", "azul");
    else if (ev.tipo === "decision") {
      const bucle = v.tipo === "bucle";
      Vistas.narrar(bucle ? "repeat" : "arrows-split-2", `Línea ${v.linea}: ¿${esc(v.texto)}? → ${esc(a.etiqueta)}`,
        bucle ? (a.etiqueta === "no" || a.etiqueta === "termina" ? "El bucle termina y sigue adelante." : "Entra al bucle (otra vuelta en la glorieta).")
          : `Toma la calle «${esc(a.etiqueta)}» del ${esc(v.detalle)}.`, bucle ? "morado" : "ambar");
    } else if (ev.tipo === "vuelta") Vistas.narrar("repeat", `Regresa a la glorieta de la línea ${v.linea}`, "El bucle vuelve a preguntar su condición.", "morado");
    else if (ev.tipo === "bloqueo") {
      const h = archivo.hallazgos.find(x => x.linea === v.linea);
      Vistas.narrar("barrier-block", `Calle cerrada en la línea ${v.linea}`, esc(h ? h.detalle : "Este camino es imposible.") + " Ningún valor de las variables permite pasar.", "rojo");
    } else if (ev.tipo === "fin" && v) {
      const error = /^(raise|throw)/.test(v.texto);
      Vistas.narrar(error ? "alert-triangle" : v.tipo === "fin" ? "flag-checkered" : "flag",
        v.tipo === "fin" ? "Terminó la función sin return" : `Llegó a: ${esc(v.texto)}`, v.linea ? `Línea ${v.linea}. Fin del recorrido.` : "Fin del recorrido.", error ? "rojo" : "verde");
    }
  },

  explicarVertice(v, f) {
    const archivo = this.archivoMapa();
    Vistas.codigoMapa(archivo, f, v.linea);
    const hs = archivo.hallazgos.filter(h => h.linea === v.linea);
    if (hs.length) Vistas.narrar("alert-triangle", `Línea ${v.linea}: ${esc(hs[0].titulo)}`, esc(hs[0].detalle) + ` <a href="#" onclick="App.estado.archivo='${esc(archivo.nombre)}';App.ir('errores');App.elegirHallazgo(${hs[0].id});return false">Ver explicación</a>`, hs[0].gravedad === "mal" ? "rojo" : hs[0].gravedad === "aviso" ? "ambar" : "azul");
    else if (v.muerto) Vistas.narrar("barrier-block", "Lugar inalcanzable", "Ningún camino posible llega hasta aquí: es código muerto.", "rojo");
    else Vistas.narrar("map-pin", v.linea ? `Línea ${v.linea}` : esc(v.texto), `<code>${esc(v.texto)}</code>`, "azul");
  },

  // ------------------------------------------------------------------ pruebas
  async pintarPruebas() {
    Vistas.pruebas(this.proyecto, this.estado);
    if (!this.proyecto) return;
    if (!this.estado.archivoPrueba) {
      const a = this.proyecto.archivos.find(x => x.funciones.length);
      if (!a) return;
      this.estado.archivoPrueba = a.nombre; this.estado.funcionPrueba = a.funciones[0].nombre;
      Vistas.pruebas(this.proyecto, this.estado);
    }
    const a = this.proyecto.archivos.find(x => x.nombre === this.estado.archivoPrueba);
    const f = a && a.funciones.find(x => x.nombre === this.estado.funcionPrueba);
    if (!f) return;
    this.pruebaActual = await Motor.pruebas(a.nombre, f.nombre);
    Vistas.detallePruebas(f, this.pruebaActual);
  },

  nombreArchivoPrueba() {
    const f = this.estado.funcionPrueba.split(".");
    return this.estado.archivoPrueba.endsWith(".java") ? f[0] + "Test.java" : "test_" + f.pop() + ".py";
  },
};

// ==================================================================== presentación
const Presentacion = {
  paso: 0,
  pasos: [
    { titulo: "Regla Comprobada", texto: "Un revisor que usa lógica proposicional para encontrar condiciones imposibles en código real de Python y Java.",
      hacer: async () => { if (!App.proyecto) await App.cargar(() => Fuentes.ejemplo()); App.ir("inicio"); } },
    { titulo: "La salud del proyecto", texto: "La nota resume los 5 archivos del ejemplo. Cada problema la baja, y la lista muestra qué archivo necesita más atención.",
      hacer: () => App.ir("salud") },
    { titulo: "Un error real", texto: "En login.py, la línea 15 pregunta si quedan intentos… justo después de un bucle que solo termina cuando ya no quedan.",
      hacer: () => { App.estado.archivo = "login.py"; App.ir("errores"); const h = App.archivoActual().hallazgos.find(x => x.linea === 15); if (h) App.elegirHallazgo(h.id); } },
    { titulo: "¿Por qué? Tabla de verdad", texto: "No hay ninguna fila donde lo que ya se sabe y la condición sean verdaderos a la vez: es una contradicción.",
      hacer: () => App.pestana("porque") },
    { titulo: "El mapa de la ciudad", texto: "La función es un grafo dirigido. El personaje intenta llegar a «reintentar» y choca con la barrera.",
      hacer: () => { App.verMapa("login.py", "iniciar_sesion", 15); } },
    { titulo: "Todas las rutas", texto: "Varios personajes recorren los caminos posibles a la vez: así se cuentan las pruebas necesarias.",
      hacer: () => { App.ir("mapa"); setTimeout(() => App.todosLosCaminos(), 300); } },
    { titulo: "Arreglar con garantía", texto: "El arreglo muestra el antes y el después, y se comprueba con la tabla de verdad que el programa hace lo mismo.",
      hacer: () => { App.estado.archivo = "login.py"; App.ir("errores"); const h = App.archivoActual().hallazgos.find(x => x.tipo === "simplificable"); if (h) { App.elegirHallazgo(h.id); App.pestana("arreglar"); } } },
    { titulo: "Pruebas automáticas", texto: "Cada camino posible se convierte en un caso de prueba listo para unittest o JUnit.",
      hacer: () => { App.estado.archivoPrueba = "login.py"; App.estado.funcionPrueba = "iniciar_sesion"; App.ir("pruebas"); } },
    { titulo: "Laboratorio", texto: "Las mismas ideas aplicadas a permisos (cuantificadores y grafos de roles) y contraseñas (combinatoria).",
      hacer: () => App.ir("laboratorio") },
  ],

  preparar() {
    $("#vista-presentacion").innerHTML = `
      <div class="encabezado"><div><h1>Recorrido guiado</h1><p class="suave">Conoce la herramienta en ${this.pasos.length} pasos con el proyecto de ejemplo. Cada paso abre el apartado que corresponde y explica qué estás viendo.</p></div></div>
      <div class="panel diapositiva"><ol style="line-height:1.9;margin:0 0 16px">${this.pasos.map(p => `<li><b>${p.titulo}.</b> <span class="suave">${p.texto}</span></li>`).join("")}</ol>
      <button class="principal" id="btn-presentar">${icono("player-play")}Empezar el recorrido</button>
      <span class="tenue" style="margin-left:10px">Usa → y ← del teclado para avanzar y retroceder; Esc para salir.</span></div>`;
    $("#btn-presentar").onclick = () => this.empezar();
    document.addEventListener("keydown", e => {
      if ($("#guia").hidden) return;
      if (e.key === "ArrowRight") this.ir(this.paso + 1);
      if (e.key === "ArrowLeft") this.ir(this.paso - 1);
      if (e.key === "Escape") this.salir();
    });
  },

  empezar() { this.ir(0); },
  salir() { $("#guia").hidden = true; },

  async ir(n) {
    if (n < 0 || n >= this.pasos.length) { if (n >= this.pasos.length) this.salir(); return; }
    this.paso = n;
    const p = this.pasos[n];
    const g = $("#guia");
    g.hidden = false;
    g.innerHTML = `<div style="flex:1"><span class="num">PASO ${n + 1} DE ${this.pasos.length}</span><br><b>${p.titulo}</b><p>${p.texto}</p></div>
      <button class="salir" onclick="Presentacion.salir()">Salir</button>
      ${n ? `<button onclick="Presentacion.ir(${n - 1})">${icono("arrow-left")}</button>` : ""}
      <button onclick="Presentacion.ir(${n + 1})">${n === this.pasos.length - 1 ? "Terminar" : "Siguiente"} ${icono("arrow-right")}</button>`;
    await p.hacer();
  },
};

App.iniciar();
