// Cada vista se dibuja a partir del estado de App (app.js).

const CIUDAD_PORTADA = `
<svg viewBox="0 0 520 300" width="100%" role="img" aria-label="Mapa de ciudad con calles, cruces y un personaje">
  <rect width="520" height="300" fill="#CFE3B5"/>
  <g fill="#8DBF63"><circle cx="60" cy="60" r="16"/><circle cx="84" cy="74" r="11"/><circle cx="455" cy="250" r="15"/><circle cx="430" cy="232" r="10"/><circle cx="300" cy="40" r="13"/><circle cx="70" cy="250" r="14"/><circle cx="470" cy="60" r="12"/></g>
  <g fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path d="M40 160 H480 M170 160 V70 H250 M340 160 V240 H420 M340 160 V90" stroke="#E9EDE4" stroke-width="34"/>
    <path d="M40 160 H480 M170 160 V70 H250 M340 160 V90" stroke="#8E978C" stroke-width="24"/>
    <path d="M340 160 V240 H420" stroke="#C4C9C0" stroke-width="24"/>
    <path d="M40 160 H480 M170 160 V70 H250 M340 160 V90" stroke="#fff" stroke-width="2" stroke-dasharray="8 8" class="flujo"/>
  </g>
  <g font-family="Nunito, sans-serif" font-size="13" font-weight="700">
    <rect x="128" y="176" width="86" height="28" rx="8" fill="#FFF6DE" stroke="#C98A00" stroke-width="2"/><text x="171" y="195" text-anchor="middle" fill="#6D4700">¿admin?</text>
    <rect x="296" y="120" width="88" height="28" rx="8" fill="#FFF6DE" stroke="#C98A00" stroke-width="2"/><text x="340" y="139" text-anchor="middle" fill="#6D4700">¿bloqueado?</text>
    <rect x="232" y="56" width="104" height="28" rx="8" fill="#E6F2E1" stroke="#2E7D32" stroke-width="2"/><text x="284" y="75" text-anchor="middle" fill="#1B5E20">bienvenido</text>
    <rect x="420" y="146" width="80" height="28" rx="8" fill="#E6F2E1" stroke="#2E7D32" stroke-width="2"/><text x="460" y="165" text-anchor="middle" fill="#1B5E20">return</text>
    <rect x="384" y="226" width="96" height="28" rx="8" fill="#F3F3F3" stroke="#9E9E9E" stroke-width="2" stroke-dasharray="4 3"/><text x="432" y="245" text-anchor="middle" fill="#757575">imposible</text>
    <rect x="326" y="190" width="28" height="28" rx="7" fill="#C62828" stroke="#fff" stroke-width="2"/><text x="340" y="209" text-anchor="middle" fill="#fff">✕</text>
  </g>
  <circle cx="110" cy="160" r="15" fill="#1565C0" stroke="#fff" stroke-width="3"/>
</svg>`;

const Vistas = {
  // ================================================================ inicio
  inicio() {
    $("#vista-inicio").innerHTML = `
      <div class="portada">
        <div>
          <h1>¿Tu código hace <span>lo que crees</span>?</h1>
          <p class="lema">Regla Comprobada lee tus archivos de <b>Python</b> y <b>Java</b>, convierte cada <code>if</code> en lógica
          proposicional y te muestra, como un mapa de ciudad, los caminos que tu programa puede tomar… y los que son imposibles.</p>
        </div>
        <div class="ciudad-mini">${CIUDAD_PORTADA}</div>
      </div>
      <div class="opciones">
        <div class="panel opcion">
          <span class="icono" style="background:var(--verde-f);color:var(--verde)">${icono("books")}</span>
          <h2>Proyecto de ejemplo</h2>
          <p>Un sistema de biblioteca en Python y Java con errores lógicos escondidos. Ideal para conocer la herramienta.</p>
          <button class="principal" id="btn-ejemplo">${icono("player-play")}Abrir el ejemplo</button>
        </div>
        <div class="panel opcion">
          <span class="icono" style="background:var(--azul-f);color:var(--azul)">${icono("folder-open")}</span>
          <h2>Tu proyecto</h2>
          <div class="soltar" id="soltar">${icono("upload")} Arrastra aquí una carpeta, archivos .py / .java o un .zip</div>
          <div class="fila">
            <button id="btn-carpeta">${icono("folder")}Elegir carpeta</button>
            <button id="btn-archivos">${icono("file-zip")}Archivos o .zip</button>
          </div>
          <input type="file" id="in-carpeta" webkitdirectory multiple hidden>
          <input type="file" id="in-archivos" multiple accept=".py,.java,.zip" hidden>
        </div>
        <div class="panel opcion">
          <span class="icono" style="background:#EDE7F6;color:var(--morado)">${icono("brand-github")}</span>
          <h2>Desde GitHub</h2>
          <p>Pega el enlace de un repositorio público. Se leen hasta 120 archivos .py y .java.</p>
          <input type="text" id="in-github" placeholder="https://github.com/usuario/repositorio">
          <button id="btn-github">${icono("search")}Revisar repositorio</button>
        </div>
      </div>
      <div class="pasos-inicio">
        <div class="paso-inicio">${icono("upload")}<div><b>1. Carga</b>un proyecto completo o unos pocos archivos.</div></div>
        <div class="paso-inicio">${icono("heartbeat")}<div><b>2. Revisa la salud</b>una nota de 0 a 100 por archivo.</div></div>
        <div class="paso-inicio">${icono("map-2")}<div><b>3. Mira el mapa</b>cada función como una ciudad que puedes recorrer.</div></div>
        <div class="paso-inicio">${icono("tool")}<div><b>4. Arregla y prueba</b>con el antes y después, y pruebas listas.</div></div>
      </div>`;
  },

  // ================================================================ salud
  salud(p) {
    const v = $("#vista-salud");
    if (!p) { v.innerHTML = Vistas.sinProyecto(); return; }
    const color = colorSalud(p.salud);
    const radio = 78, circ = 2 * Math.PI * radio, lleno = circ * (p.salud ?? 0) / 100;
    const tipos = {};
    p.archivos.forEach(a => a.hallazgos.forEach(h => tipos[h.tipo] = (tipos[h.tipo] || 0) + 1));
    const ordenados = [...p.archivos].sort((a, b) => (a.salud ?? -1) - (b.salud ?? -1));
    v.innerHTML = `
      <div class="encabezado"><div><h1>Salud del proyecto</h1>
        <p class="suave">${esc(p.nombre)} · ${plural(p.archivos.length, "archivo", "archivos")} · ${p.total_lineas} líneas · ${p.lenguajes.map(l => l === "java" ? "Java" : "Python").join(" y ")}</p></div>
        <button id="btn-ir-errores" class="principal">${icono("bug")}Ver los errores</button></div>
      <div class="salud-arriba">
        <div class="panel medidor">
          <svg viewBox="0 0 190 190"><circle cx="95" cy="95" r="${radio}" fill="none" stroke="#EDF0EA" stroke-width="16"/>
            <circle cx="95" cy="95" r="${radio}" fill="none" stroke="${color}" stroke-width="16" stroke-linecap="round"
              stroke-dasharray="${lleno} ${circ}" transform="rotate(-90 95 95)"/>
            <text x="95" y="104" text-anchor="middle" font-size="46" font-weight="800" fill="${color}" font-family="Nunito">${p.salud ?? "—"}</text>
            <text x="95" y="128" text-anchor="middle" font-size="13" fill="#8A988C" font-family="Nunito">de 100</text></svg>
          <b style="font-size:17px">${textoSalud(p.salud)}</b>
        </div>
        <div class="panel"><div class="cifras">
          <div class="cifra"><small>Problemas graves</small><b class="c-mal">${p.conteo.mal}</b><div class="det">código que nunca se ejecuta</div></div>
          <div class="cifra"><small>Avisos</small><b class="c-aviso">${p.conteo.aviso}</b><div class="det">condiciones que sobran o no filtran</div></div>
          <div class="cifra"><small>Se pueden simplificar</small><b class="c-info">${p.conteo.info}</b><div class="det">misma lógica, más corta</div></div>
          <div class="cifra"><small>Condiciones revisadas</small><b>${p.total_condiciones}</b><div class="det">if, elif, else if y while</div></div>
          <div class="cifra"><small>Caminos posibles</small><b>${p.caminos}</b><div class="det">${plural(p.caminos_cerrados, "es imposible", "son imposibles")}</div></div>
          <div class="cifra"><small>Funciones</small><b>${p.total_funciones}</b><div class="det">${p.mas_compleja ? "la más compleja: " + esc(p.mas_compleja.nombre) + " (" + p.mas_compleja.complejidad + ")" : ""}</div></div>
        </div></div>
      </div>
      <div class="rejilla" style="grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)">
        <div class="panel ranking"><h2>Archivos, del que más ayuda necesita al más sano</h2>
          ${ordenados.map(a => `
            <div class="fila-archivo" data-archivo="${esc(a.nombre)}">
              <span style="font-size:20px;color:${a.lenguaje === "java" ? "#E76F00" : "#3776AB"}">${icono(a.lenguaje === "java" ? "coffee" : "brand-python")}</span>
              <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap"><b>${esc(a.nombre)}</b><br><span class="tenue">${plural(a.funciones.length, "función", "funciones")} · ${a.lineas} líneas</span></span>
              <div class="barra"><span style="width:${a.salud ?? 0}%;background:${colorSalud(a.salud)}"></span></div>
              <b style="color:${colorSalud(a.salud)};text-align:right">${a.salud ?? "error"}</b>
              <span class="fila" style="gap:4px">${a.conteo.mal ? `<span class="chip mal">${a.conteo.mal}</span>` : ""}${a.conteo.aviso ? `<span class="chip aviso">${a.conteo.aviso}</span>` : ""}${a.conteo.info ? `<span class="chip info">${a.conteo.info}</span>` : ""}${a.errores.length ? `<span class="chip mal">no se pudo leer</span>` : ""}${!a.hallazgos.length && !a.errores.length ? `<span class="chip bien">${icono("check")}sano</span>` : ""}</span>
            </div>`).join("")}
        </div>
        <div class="rejilla" style="align-content:start">
          <div class="panel tipos-hallazgo"><h2>Qué encontramos</h2>
            ${Object.entries(TIPOS).map(([clave, t]) => {
              const g = { "nunca": "mal", "inalcanzable": "mal", "siempre": "aviso", "redundante": "aviso", "parte que sobra": "aviso", "simplificable": "info" }[clave];
              return `<div class="tipo"><i class="ti ti-${t.icono}" style="background:var(--${g === "mal" ? "rojo" : g === "aviso" ? "ambar" : "azul"}-f);color:var(--${g === "mal" ? "rojo" : g === "aviso" ? "ambar" : "azul"})"></i>
                <div><b style="font-size:15px">${t.titulo}</b><br><span class="tenue">${t.explicacion}</span></div><b>${tipos[clave] || 0}</b></div>`;
            }).join("")}
          </div>
          ${p.mas_compleja ? `<div class="panel"><h3>${icono("map-2")} La ciudad más grande</h3>
            <p class="suave" style="margin:0 0 10px"><code>${esc(p.mas_compleja.nombre)}()</code> en ${esc(p.mas_compleja.archivo)} tiene complejidad ciclomática
            <b>${p.mas_compleja.complejidad}</b>: necesita al menos ${p.mas_compleja.complejidad} pruebas para cubrir sus caminos independientes.</p>
            <button id="btn-mas-compleja">${icono("map-pin")}Verla en el mapa</button></div>` : ""}
        </div>
      </div>`;
  },

  sinProyecto() {
    return `<div class="panel vacio">${icono("folder-off")}<h2>Todavía no hay un proyecto</h2>
      <p>Carga el ejemplo o tus archivos en «Cargar proyecto».</p><button class="principal" onclick="App.ir('inicio')">${icono("upload")}Cargar proyecto</button></div>`;
  },

  // ================================================================ errores
  errores(p, estado) {
    const v = $("#vista-errores");
    if (!p) { v.innerHTML = Vistas.sinProyecto(); return; }
    const a = p.archivos.find(x => x.nombre === estado.archivo) || p.archivos[0];
    v.innerHTML = `
      <div class="encabezado"><div><h1>Errores en el código</h1><p class="suave">Haz clic en una línea de color o en un hallazgo para ver qué pasa, por qué y cómo arreglarlo.</p></div></div>
      <div class="errores">
        <div class="panel lista-archivos" style="padding:8px">${p.archivos.map(x => `
          <button data-archivo="${esc(x.nombre)}" class="${x.nombre === a.nombre ? "activo" : ""}" title="${esc(x.nombre)}">
            <span>${icono(x.lenguaje === "java" ? "coffee" : "brand-python")} ${esc(x.nombre.split("/").pop())}</span>
            <b style="color:${colorSalud(x.salud)}">${x.salud ?? "!"}</b></button>`).join("")}</div>
        <div class="panel codigo">
          <div class="codigo-cabecera"><b>${esc(a.nombre)}</b>
            <span class="fila"><span class="chip">${a.lenguaje === "java" ? "Java" : "Python"}</span>
            <span class="chip" style="background:${colorSalud(a.salud)}22;color:${colorSalud(a.salud)}">salud ${a.salud ?? "—"}</span>
            <button class="chico" id="btn-descargar-archivo" title="Descargar este archivo">${icono("download")}</button></span></div>
          <div class="codigo-cuerpo" id="codigo-cuerpo"></div>
        </div>
        <div class="panel detalle-errores" id="detalle-errores"></div>
      </div>`;
    Vistas.pintarCodigo(a, estado);
    Vistas.detalleErrores(a, estado);
  },

  pintarCodigo(a, estado) {
    const porLinea = {};
    a.hallazgos.forEach(h => { if (!porLinea[h.linea] || h.gravedad === "mal") porLinea[h.linea] = h; });
    const elegido = a.hallazgos.find(h => h.id === estado.hallazgo);
    const relacionadas = new Set(elegido ? elegido.relacionadas : []);
    const vista = estado.vistaArreglo && elegido && elegido.arreglo ? elegido.arreglo : null;
    const lineas = (vista ? vista.codigo : a.codigo).split("\n");
    if (lineas.length && lineas[lineas.length - 1] === "") lineas.pop();
    const cuerpo = $("#codigo-cuerpo");
    cuerpo.innerHTML = lineas.map((texto, i) => {
      const n = i + 1, h = vista ? null : porLinea[n];
      let clase = "linea";
      if (vista) { if (vista.diferencias.puestas.includes(n)) clase += " puesta"; }
      else if (h) clase += " " + h.gravedad;
      else if (relacionadas.has(n)) clase += " relacionada";
      if (!vista && elegido && elegido.linea === n) clase += " elegida";
      const marca = h ? `<span class="marca-l c-${h.gravedad}">${icono(GRAVEDAD[h.gravedad].icono)}</span>` : `<span class="marca-l"></span>`;
      return `<div class="${clase}" ${h ? `data-hallazgo="${h.id}"` : ""}>${marca}<span class="num">${n}</span><span>${resaltar(texto, a.lenguaje) || " "}</span></div>`;
    }).join("");
    if (a.errores.length) cuerpo.insertAdjacentHTML("afterbegin", `<div class="linea mal" style="white-space:normal"><span></span><span></span><span>${esc(a.errores.join(" "))}</span></div>`);
    const objetivo = vista ? cuerpo.querySelector(".puesta") : cuerpo.querySelector(".elegida");
    // Se mueve solo la caja del código, no la página (en el celular la página entera se desplazaría).
    if (objetivo) cuerpo.scrollTop += objetivo.getBoundingClientRect().top - cuerpo.getBoundingClientRect().top - cuerpo.clientHeight / 2;
  },

  detalleErrores(a, estado) {
    const d = $("#detalle-errores");
    if (!a.hallazgos.length) {
      d.innerHTML = `<div class="vacio" style="padding:30px 10px">${icono("rosette-discount-check", "c-bien")}<h2>Sin problemas</h2><p>Las ${a.condiciones} condiciones de este archivo son coherentes.</p>
        ${a.funciones.length ? `<button onclick="App.verMapa('${esc(a.nombre)}', ${JSON.stringify(a.funciones[0].nombre).replace(/"/g, "&quot;")})">${icono("map-2")}Ver su mapa</button>` : ""}</div>`;
      return;
    }
    const h = a.hallazgos.find(x => x.id === estado.hallazgo);
    d.innerHTML = `<h2>${plural(a.hallazgos.length, "hallazgo", "hallazgos")}</h2>
      <div class="hallazgos-lista">${a.hallazgos.map(x => `
        <div class="hallazgo ${h && x.id === h.id ? "elegido" : ""}" data-hallazgo="${x.id}">
          <i class="ti ti-${GRAVEDAD[x.gravedad].icono} c-${x.gravedad}"></i><b>Línea ${x.linea}: ${esc(x.titulo)}</b>
          <small>${esc(x.funcion ? x.funcion + "() · " : "")}<code>${esc(x.condicion)}</code></small></div>`).join("")}</div>
      <div id="detalle-hallazgo"></div>`;
    if (h) Vistas.detalleHallazgo(a, h, estado);
    else $("#detalle-hallazgo").innerHTML = `<p class="tenue">${icono("hand-click")} Elige un hallazgo para ver la explicación.</p>`;
  },

  detalleHallazgo(a, h, estado) {
    const pest = estado.pestana || "que";
    const t = TIPOS[h.tipo];
    let cuerpo = "";
    if (pest === "que") {
      cuerpo = `
        <div class="fila" style="gap:12px;align-items:flex-start"><span class="icono" style="font-size:26px" >${icono(t.icono, "c-" + h.gravedad)}</span>
          <div><b style="font-size:16px">${esc(h.titulo)}</b><p style="margin:4px 0 0">${esc(h.detalle)}</p></div></div>
        <div class="etiqueta">Condición (línea ${h.linea})</div><div class="cuadro-codigo">${esc(h.condicion)}</div>
        ${h.sugerencia ? `<div class="etiqueta">Sugerencia</div><div class="cuadro-codigo propuesta">${esc(h.sugerencia)}</div>` : ""}
        ${h.atomos.length ? `<div class="etiqueta">Variables lógicas</div><div class="fila" style="gap:5px">${h.atomos.map((x, i) => `<span class="chip">p${i + 1} = ${esc(x)}</span>`).join("")}</div>` : ""}
        <div class="fila" style="margin-top:14px">${h.funcion ? `<button onclick="App.verMapa('${esc(a.nombre)}', '${esc(h.funcion)}', ${h.linea})">${icono("map-2")}Ver en el mapa</button>` : ""}
          <button onclick="App.pestana('porque')">${icono("help")}¿Por qué?</button>
          ${h.arreglo ? `<button onclick="App.pestana('arreglar')">${icono("tool")}Arreglar</button>` : ""}</div>`;
    } else if (pest === "porque") {
      const e = h.porque;
      cuerpo = !e ? `<p class="suave">No hay más detalle para este caso.</p>` : `
        ${e.conocido.length ? `<div class="etiqueta">Lo que ya se sabe al llegar a la línea ${h.linea}</div>
          <ul style="margin:0;padding-left:18px">${e.conocido.map(c => `<li class="mono" style="margin-bottom:3px">${esc(c)}</li>`).join("")}</ul>` : ""}
        ${e.tabla ? `<div class="etiqueta">Tabla de verdad (${e.tabla.filas.length} combinaciones)</div>
          <div style="overflow:auto"><table class="verdad"><tr>${e.tabla.cabeceras.map((c, i) => `<th title="${esc(i >= e.variables.length ? e.tabla.formulas[i - e.variables.length] : c)}">${esc(c)}</th>`).join("")}</tr>
          ${e.tabla.filas.map(f => `<tr class="${f.destacada && (h.tipo === "inalcanzable" || h.tipo === "nunca") ? "destacada" : ""}">${f.valores.concat(f.resultados).map(x => `<td class="${x ? "v" : "f"}">${x ? "V" : "F"}</td>`).join("")}</tr>`).join("")}</table></div>`
          : `<p class="tenue">La condición tiene demasiadas variables para mostrar la tabla completa.</p>`}
        <div class="etiqueta">Conclusión</div><p style="margin:0"><b>${esc(e.conclusion)}</b></p>
        ${e.tabla ? `<p class="tenue">Columnas: ${e.tabla.cabeceras.slice(e.variables.length).map((c, i) => `<b>${esc(c)}</b> = <code>${esc(e.tabla.formulas[i])}</code>`).join(" · ")}</p>` : ""}`;
    } else {
      const ar = h.arreglo;
      cuerpo = !ar ? `<p class="suave">${icono("hand-stop")} Este cambio conviene hacerlo a mano: ${esc(h.sugerencia || "revisa la lógica")}.</p>` : `
        <div class="diff"><div class="titulo-diff">Antes</div>${ar.diferencias.antes.map((l, i) => `<div class="${ar.diferencias.quitadas.includes(ar.diferencias.desde + i) ? "menos" : ""}">${esc(l) || " "}</div>`).join("")}</div>
        <div class="diff" style="margin-top:8px"><div class="titulo-diff">Después</div>${ar.diferencias.despues.map((l, i) => `<div class="${ar.diferencias.puestas.includes(ar.diferencias.desde + i) ? "mas" : ""}">${esc(l) || " "}</div>`).join("")}</div>
        <p style="margin:10px 0">${icono("shield-check", "c-bien")} ${esc(ar.explicacion)}</p>
        <div class="fila"><button class="principal" onclick="App.aplicarArreglo(${h.id})">${icono("check")}Aplicar arreglo</button>
          <button onclick="App.verArreglo()">${icono(estado.vistaArreglo ? "eye-off" : "eye")}${estado.vistaArreglo ? "Ver original" : "Ver archivo arreglado"}</button></div>`;
    }
    $("#detalle-hallazgo").innerHTML = `
      <div class="pestanas"><button data-pestana="que" class="${pest === "que" ? "activo" : ""}">Qué pasa</button>
        <button data-pestana="porque" class="${pest === "porque" ? "activo" : ""}">¿Por qué?</button>
        <button data-pestana="arreglar" class="${pest === "arreglar" ? "activo" : ""}">Arreglar</button></div>${cuerpo}`;
  },

  // ================================================================ mapa
  mapa(p, estado) {
    const v = $("#vista-mapa");
    if (!p) { v.innerHTML = Vistas.sinProyecto(); return; }
    v.classList.add("ancha");
    const opciones = p.archivos.filter(a => a.funciones.length).map(a => `<optgroup label="${esc(a.nombre)}">${a.funciones.map(f =>
      `<option value="${esc(a.nombre + "::" + f.nombre)}" ${a.nombre === estado.archivoMapa && f.nombre === estado.funcion ? "selected" : ""}>${esc(f.nombre)}()${f.caminos.some(c => c.cerrado) ? " ⚠" : ""}</option>`).join("")}</optgroup>`).join("");
    v.innerHTML = `
      <div class="encabezado"><div><h1>Mapa de la ciudad</h1><p class="suave">Cada cruce es un <code>if</code>, cada glorieta un bucle y cada destino un <code>return</code>. Las calles con barrera son caminos imposibles.</p></div>
        <div class="fila"><select id="sel-funcion" style="min-width:280px">${opciones}</select><span id="chips-funcion" class="fila"></span></div></div>
      <div class="mapa-diseno">
        <div>
          <div class="panel narracion" id="narracion"></div>
          <div class="lienzo" id="lienzo"><div class="controles-mapa">
            <button id="zoom-mas" title="Acercar">${icono("zoom-in")}</button><button id="zoom-menos" title="Alejar">${icono("zoom-out")}</button>
            <button id="zoom-ajustar" title="Ver todo">${icono("arrows-maximize")}</button></div></div>
        </div>
        <div class="panel">
          <div class="fila" style="justify-content:space-between;margin-bottom:10px"><b>Velocidad</b>
            <div class="velocidades" id="velocidades">${[1, 2, 4].map(x => `<button data-vel="${x}" class="${estado.velocidad === x ? "activo" : ""}">${x}×</button>`).join("")}
            <button id="btn-saltar" title="Saltar al final">${icono("player-skip-forward")}</button></div></div>
          <div class="fila" style="margin-bottom:12px"><button class="principal" id="btn-todos" style="flex:1;justify-content:center">${icono("users")}Todas las rutas a la vez</button>
            <button id="btn-detener" title="Detener">${icono("player-stop")}</button></div>
          <h3 id="titulo-caminos">Caminos</h3>
          <div class="caminos" id="lista-caminos"></div>
          <div class="codigo-mapa" id="codigo-mapa"></div>
        </div>
      </div>`;
  },

  narrar(icon, titulo, sub, color = "azul") {
    const n = $("#narracion");
    if (!n) return;
    n.innerHTML = `<i class="ti ti-${icon}" style="background:var(--${color}-f);color:var(--${color})"></i><div><b>${titulo}</b><small>${sub || ""}</small></div>`;
  },

  caminos(funcion, elegido) {
    const vertices = Object.fromEntries(funcion.vertices.map(v => [v.id, v]));
    $("#titulo-caminos").textContent = `Caminos (${funcion.caminos.length})`;
    $("#lista-caminos").innerHTML = funcion.caminos.map((c, i) => {
      const s = vertices[c.salida];
      return `<div class="camino ${c.cerrado ? "cerrado" : ""} ${elegido === i ? "elegido" : ""}" data-camino="${i}">
        <div class="fila" style="justify-content:space-between"><b>${c.cerrado ? icono("barrier-block", "c-mal") : icono("route", "c-bien")} Camino ${i + 1}</b>
          ${c.cerrado ? `<span class="chip mal">imposible</span>` : c.vueltas ? `<span class="chip" style="background:var(--morado-f);color:var(--morado)">${icono("repeat")}con vuelta</span>` : ""}</div>
        <div class="tenue" style="margin-top:3px">termina en <code>${esc(s ? (s.tipo === "fin" ? "fin de la función" : s.texto) : "")}</code></div>
        ${c.valores && c.valores.length && !c.cerrado ? `<div class="valores">${c.valores.map(([t, val]) => `<span class="chip ${val ? "bien" : ""}" title="${esc(t)}">${esc(t.length > 22 ? t.slice(0, 21) + "…" : t)}: ${val ? "sí" : "no"}</span>`).join("")}</div>` : ""}
      </div>`;
    }).join("");
    const marcado = $("#lista-caminos .elegido");
    if (marcado) {
      const lista = $("#lista-caminos"), r = marcado.getBoundingClientRect(), c = lista.getBoundingClientRect();
      if (r.top < c.top) lista.scrollTop += r.top - c.top;
      else if (r.bottom > c.bottom) lista.scrollTop += r.bottom - c.bottom;
    }
  },

  codigoMapa(archivo, funcion, linea) {
    const caja = $("#codigo-mapa");
    if (!caja) return;
    const lineas = archivo.codigo.split("\n");
    const usadas = funcion.vertices.map(v => v.linea).filter(Boolean);
    const desde = Math.max(1, funcion.linea), hasta = Math.min(lineas.length, Math.max(...usadas, desde) + 1);
    caja.innerHTML = lineas.slice(desde - 1, hasta).map((t, i) => `<div data-l="${desde + i}" class="${desde + i === linea ? "on" : ""}">${String(desde + i).padStart(3)}  ${resaltar(t, archivo.lenguaje)}</div>`).join("");
    const on = caja.querySelector(".on");
    if (on) caja.scrollTop = on.offsetTop - caja.clientHeight / 2;
  },

  // ================================================================ pruebas
  pruebas(p, estado) {
    const v = $("#vista-pruebas");
    if (!p) { v.innerHTML = Vistas.sinProyecto(); return; }
    v.innerHTML = `
      <div class="encabezado"><div><h1>Pruebas y reporte</h1><p class="suave">Un caso de prueba por cada camino posible del mapa, y un informe para entregar o pegar en GitHub.</p></div>
        <div class="fila"><button id="btn-reporte-copiar">${icono("copy")}Copiar reporte</button><button class="principal" id="btn-reporte">${icono("download")}Descargar reporte (.md)</button></div></div>
      <div class="pruebas-diseno">
        <div class="panel lista-funciones" style="padding:8px">${p.archivos.filter(a => a.funciones.length).map(a => `<div class="grupo">${esc(a.nombre)}</div>` + a.funciones.map(f =>
          `<button data-prueba="${esc(a.nombre + "::" + f.nombre)}" class="${a.nombre === estado.archivoPrueba && f.nombre === estado.funcionPrueba ? "activo" : ""}">
            <span>${esc(f.nombre.split(".").pop())}()</span><span class="chip">${f.caminos.filter(c => !c.cerrado).length}</span></button>`).join("")).join("")}</div>
        <div class="panel" id="detalle-pruebas"><p class="tenue">${icono("hand-click")} Elige una función.</p></div>
      </div>`;
  },

  detallePruebas(funcion, datos) {
    $("#detalle-pruebas").innerHTML = `
      <div class="fila" style="justify-content:space-between;margin-bottom:10px"><div><h2 style="margin:0">${esc(funcion.nombre)}()</h2>
        <span class="tenue">${plural(datos.casos.length, "caso", "casos")} con ${datos.marco} · complejidad ciclomática ${funcion.complejidad}${datos.cerrados ? " · " + plural(datos.cerrados, "camino imposible no necesita prueba", "caminos imposibles no necesitan prueba") : ""}</span></div>
        <div class="fila"><button id="btn-prueba-copiar">${icono("copy")}Copiar</button><button id="btn-prueba-descargar">${icono("download")}Descargar</button></div></div>
      <table class="casos"><tr><th>#</th><th>Recorrido</th><th>Valores que lo provocan</th><th>Resultado</th></tr>
        ${datos.casos.map(c => `<tr><td><b>${c.numero}</b></td><td class="mono">${esc(c.recorrido)}</td>
          <td>${c.valores === null ? `<span class="tenue">depende de valores que cambian en el bucle</span>` : c.valores.length ? c.valores.map(([t, v]) => `<span class="chip ${v ? "bien" : ""}" style="margin:0 4px 4px 0">${esc(t)}: ${v ? "sí" : "no"}</span>`).join("") : `<span class="tenue">cualquiera</span>`}</td>
          <td class="mono">${esc(c.salida)}</td></tr>`).join("")}</table>
      <div class="etiqueta" style="margin-top:16px">Código de las pruebas</div>
      <pre class="bloque">${esc(datos.codigo)}</pre>`;
  },

  // ================================================================ ayuda
  ayuda() {
    const lugar = (clase, ic, texto) => `<span class="lugar ${clase}">${icono(ic)}<span class="txt">${texto}</span></span>`;
    $("#vista-ayuda").innerHTML = `
      <div class="encabezado"><div><h1>Ayuda</h1><p class="suave">Qué significa cada cosa del mapa y de los hallazgos.</p></div></div>
      <div class="rejilla">
        <div class="panel"><h2>El mapa de la ciudad</h2><div class="leyenda">
          <div class="item">${lugar("inicio", "user", "función()")}<span>Donde empieza la función. El personaje sale de aquí.</span></div>
          <div class="item">${lugar("pregunta", "arrows-split-2", "¿condición?")}<span>Un cruce: un <code>if</code>, <code>elif</code> o <code>else if</code>. Sale una calle «sí» y otra «no».</span></div>
          <div class="item">${lugar("bucle", "repeat", "mientras…")}<span>Una glorieta: un <code>while</code> o <code>for</code>. La calle morada «↺» regresa para otra vuelta.</span></div>
          <div class="item">${lugar("salida", "flag", "return …")}<span>Un destino: un <code>return</code>. En rojo si es un error (<code>raise</code> / <code>throw</code>).</span></div>
          <div class="item">${lugar("salida muerto", "barrier-block", "imposible")}<span>Un lugar al que nunca se llega: código muerto.</span></div>
          <div class="item"><span class="barrera" style="position:static;transform:none;flex:none">${icono("barrier-block")}</span><span>Calle cerrada: el revisor demostró que ese camino no puede ocurrir.</span></div>
        </div></div>
        <div class="panel"><h2>Tipos de hallazgo</h2><div class="leyenda">${Object.values(TIPOS).map(t => `<div class="item"><i class="ti ti-${t.icono}" style="font-size:24px;color:var(--verde)"></i><span><b>${t.titulo}.</b> ${t.explicacion}</span></div>`).join("")}</div></div>
        <div class="panel"><h2>¿Cómo decide?</h2>
          <p>Cada comparación o llamada (<code>edad &lt; 18</code>, <code>usuario.esAdmin()</code>) se vuelve una variable lógica <i>p1, p2…</i>. <code>edad &gt;= 18</code> se reconoce como «no <code>edad &lt; 18</code>».
          En cada punto del programa se sabe qué es cierto: los <code>if</code> que lo rodean, las ramas anteriores que no se cumplieron, los <code>return</code> tempranos y los bucles que ya terminaron.
          Con tablas de verdad se prueba si la condición es una contradicción, una tautología o si choca con lo que ya se sabe.</p>
          <p>Si el código vuelve a asignar una variable o llama a un método suyo, se olvida lo que se sabía de ella. Por eso puede pasar por alto algún problema, pero <b>lo que marca es seguro</b>.</p></div>
        <div class="panel"><h2>Temas de Modelos Discretos que usa</h2>
          <table class="casos"><tr><th>Tema</th><th>Dónde aparece</th></tr>
          <tr><td>Lógica proposicional, tautología, contradicción, equivalencia</td><td>Revisión de cada condición y pestaña «¿Por qué?» (tablas de verdad)</td></tr>
          <tr><td>Leyes de la lógica (De Morgan, absorción…)</td><td>Hallazgos «Se puede simplificar» y el arreglo automático</td></tr>
          <tr><td>Cuantificadores</td><td>Laboratorio de permisos: «todos los docentes», «algún usuario»</td></tr>
          <tr><td>Combinatoria e inclusión-exclusión</td><td>Número de caminos, 2<sup>n</sup> combinaciones y Laboratorio de contraseñas</td></tr>
          <tr><td>Complejidad algorítmica</td><td>Complejidad ciclomática de cada función (decisiones + 1)</td></tr>
          <tr><td>Grafos dirigidos y árboles</td><td>El mapa (grafo de flujo), sus caminos y el árbol sintáctico con que se lee el código</td></tr></table></div>
      </div>`;
  },
};
