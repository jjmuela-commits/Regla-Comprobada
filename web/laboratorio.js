// Laboratorio: permisos (cuantificadores y grafos de roles) y contraseñas (combinatoria).

const potencia = t => esc(t).replace(/\^(\d+)/, "<sup>$1</sup>");

const Laboratorio = {
  pestana: "permisos",
  politicas: { anterior: null, nueva: null },

  async mostrar() {
    const v = $("#vista-laboratorio");
    v.innerHTML = `
      <div class="encabezado"><div><h1>Laboratorio</h1><p class="suave">Las mismas ideas de lógica aplicadas a dos casos de seguridad.</p></div></div>
      <div class="pestanas" style="margin-bottom:16px">
        <button data-lab="permisos" class="${this.pestana === "permisos" ? "activo" : ""}">${icono("users-group")} Permisos</button>
        <button data-lab="contrasenas" class="${this.pestana === "contrasenas" ? "activo" : ""}">${icono("password")} Contraseñas</button></div>
      <div id="lab-cuerpo"></div>`;
    $$("[data-lab]", v).forEach(b => b.onclick = () => { this.pestana = b.dataset.lab; this.mostrar(); });
    if (this.pestana === "permisos") await this.permisos(); else await this.contrasenas();
  },

  // ================================================================ permisos
  async permisos() {
    const c = $("#lab-cuerpo");
    if (!this.politicas.anterior) {
      const [a, b] = await Promise.all(["ejemplos/politica_notas_v1.json", "ejemplos/politica_notas_v2.json"].map(r => fetch(r).then(x => x.json())));
      this.politicas = { anterior: a, nueva: b };
    }
    c.innerHTML = `
      <div class="panel" style="margin-bottom:14px"><div class="fila" style="justify-content:space-between">
        <div><b>¿Qué cambia si publico la política nueva?</b><br><span class="tenue">Cada celda es un usuario y una acción. Antes: <b id="nom-a"></b> → Después: <b id="nom-b"></b></span></div>
        <div class="fila"><button id="btn-pol-a">${icono("upload")}Cambiar «antes» (.json)</button><button id="btn-pol-b">${icono("upload")}Cambiar «después» (.json)</button>
        <input type="file" id="in-pol-a" accept=".json" hidden><input type="file" id="in-pol-b" accept=".json" hidden></div></div></div>
      <div id="lab-permisos"><div class="vacio"><div class="girando"></div></div></div>`;
    const cargar = cual => async e => {
      const f = e.target.files[0]; if (!f) return;
      try { this.politicas[cual] = JSON.parse(await f.text()); this.permisos(); }
      catch { aviso("Ese archivo no es un JSON válido", "mal"); }
    };
    $("#btn-pol-a").onclick = () => $("#in-pol-a").click();
    $("#btn-pol-b").onclick = () => $("#in-pol-b").click();
    $("#in-pol-a").onchange = cargar("anterior");
    $("#in-pol-b").onchange = cargar("nueva");
    const r = await Motor.compararPoliticas(this.politicas.anterior, this.politicas.nueva);
    if (r.error) { $("#lab-permisos").innerHTML = `<div class="panel c-mal">${esc(r.error)}</div>`; return; }
    const corto = n => n.split(" - ").pop();
    $("#nom-a").textContent = corto(r.nombres[0]); $("#nom-b").textContent = corto(r.nombres[1]);
    const usuarios = r.cambios.filter(x => x.tipo === "usuario");
    const ganan = usuarios.filter(x => x.efecto === "GANA"), pierden = usuarios.filter(x => x.efecto === "PIERDE");
    const malas = r.reglas.filter(x => x.estado === "diferente" || x.estado === "eliminada");
    const estado = ganan.length ? "mal" : pierden.length ? "aviso" : "bien";
    const titulo = ganan.length ? "Revisar antes de publicar" : pierden.length ? "Hay permisos que se pierden" : "Cambio seguro";
    const celda = { gana: "+", pierde: "−", tiene: "✔", nada: "" };
    $("#lab-permisos").innerHTML = `
      <div class="rejilla" style="grid-template-columns:minmax(0,1fr) 340px">
        <div class="rejilla" style="align-content:start">
          <div class="panel fila" style="gap:16px">
            <i class="ti ti-${estado === "bien" ? "circle-check" : "alert-triangle"} c-${estado}" style="font-size:40px"></i>
            <div style="flex:1 1 200px"><b style="font-size:18px" class="c-${estado}">${titulo}</b><br><span class="suave">${ganan.length ? esc([...new Set(ganan.map(g => g.sujeto))].join(", ")) + " ganan permisos que no tenían" : "Nadie gana permisos de más"}</span></div>
            <div class="cifra" style="text-align:center"><b class="c-mal">${ganan.length}</b><small>ganados</small></div>
            <div class="cifra" style="text-align:center"><b class="c-aviso">${pierden.length}</b><small>perdidos</small></div>
            <div class="cifra" style="text-align:center"><b>${malas.length}</b><small>reglas cambian</small></div>
          </div>
          <div class="panel" style="overflow:auto"><h3>Usuarios × acciones</h3>
            <table class="matriz"><tr><th></th>${r.acciones.map(a => `<th>${esc(a.replace(/_/g, " "))}</th>`).join("")}</tr>
            ${r.usuarios.map(u => `<tr><th style="text-align:left">${esc(u)}</th>${r.acciones.map(a => { const k = r.celdas[u + "|" + a]; return `<td class="celda ${k}">${celda[k]}</td>`; }).join("")}</tr>`).join("")}</table>
            <div class="fila tenue" style="margin-top:8px"><span class="celda gana" style="padding:2px 8px;border-radius:5px">+</span> gana el permiso
              <span class="celda pierde" style="padding:2px 8px;border-radius:5px">−</span> lo pierde <span class="celda tiene" style="padding:2px 8px;border-radius:5px">✔</span> lo tiene sin cambio</div></div>
          <div class="panel"><h3>La regla de cada acción</h3>
            ${r.reglas.map(x => `<div style="padding:8px 0;border-bottom:1px solid var(--borde)">
              <b>${icono(x.estado === "diferente" || x.estado === "eliminada" ? "circle-x" : "circle-check", x.estado === "diferente" || x.estado === "eliminada" ? "c-mal" : "c-bien")} ${esc(x.accion)}</b> <span class="chip">${esc(x.estado)}</span>
              ${x.antes && x.antes !== x.despues ? `<div class="mono tenue">antes: ${esc(x.antes)}</div>` : ""}${x.despues ? `<div class="mono">ahora: ${esc(x.despues)}</div>` : ""}
              ${x.estado !== "sin cambios" ? `<div class="tenue">${esc(x.detalle)}</div>` : ""}</div>`).join("")}</div>
        </div>
        <div class="panel" style="align-self:start"><h3>Herencia de roles (grafo dirigido)</h3>${this.grafoRoles(r.roles)}
          <p class="tenue">A → B: A hereda los permisos de B. ${r.roles.ciclo ? `<b class="c-mal">Hay un ciclo: ${esc(r.roles.ciclo.join(" → "))}</b>` : "Sin ciclos."}</p></div>
      </div>`;
  },

  grafoRoles(roles) {
    const niveles = roles.niveles, porNivel = {};
    roles.vertices.forEach(v => (porNivel[niveles[v] || 0] = porNivel[niveles[v] || 0] || []).push(v));
    const maxN = Math.max(0, ...Object.keys(porNivel).map(Number));
    const pos = {};
    Object.entries(porNivel).forEach(([n, lista]) => lista.forEach((v, i) => pos[v] = [40 + (i + .5) * (220 / lista.length), 30 + (maxN - n) * 80]));
    const alto = 60 + maxN * 80;
    return `<svg viewBox="0 0 300 ${alto}" width="100%"><defs><marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#5B6B5E" stroke-width="1.6"/></marker></defs>
      ${roles.aristas.map(([a, b]) => { const [x1, y1] = pos[a], [x2, y2] = pos[b]; const k = 16 / Math.hypot(x2 - x1, y2 - y1); return `<line x1="${x1}" y1="${y1 + 14}" x2="${x2 - (x2 - x1) * k}" y2="${y2 - 14}" stroke="#5B6B5E" stroke-width="1.6" marker-end="url(#fl)"/>`; }).join("")}
      ${roles.vertices.map(v => { const [x, y] = pos[v]; return `<g><rect x="${x - 48}" y="${y - 14}" width="96" height="28" rx="8" fill="#E6F2E1" stroke="#2E7D32" stroke-width="1.5"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-size="13" font-weight="700" fill="#1B5E20" font-family="Nunito">${esc(v)}</text></g>`; }).join("")}</svg>`;
  },

  // ================================================================ contraseñas
  claves: ["mayus", "minus", "digito"],
  async contrasenas() {
    const c = $("#lab-cuerpo");
    const opciones = [["mayus", "Mayúscula"], ["minus", "Minúscula"], ["digito", "Dígito"], ["simbolo", "Símbolo"]];
    c.innerHTML = `
      <div class="rejilla" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)">
        <div class="rejilla" style="align-content:start">
          <div class="panel"><h3>Prueba una contraseña (no se guarda)</h3>
            <div class="fila"><input type="password" id="clave" style="flex:1" placeholder="Escribe una contraseña"><label class="tenue"><input type="checkbox" id="ver-clave"> ver</label></div>
            <div class="medidor-clave" id="medidor-clave"><span></span><span></span><span></span><span></span></div>
            <div id="requisitos"></div><div id="resultado-clave" style="margin-top:8px"></div></div>
          <div class="panel"><h3>Política</h3>
            <div class="fila" style="margin-bottom:10px"><span>Largo mínimo</span><input type="number" id="largo" value="8" min="4" max="20" style="width:80px"></div>
            <div class="fila" style="margin-bottom:10px">${opciones.map(([k, n]) => `<label><input type="checkbox" data-clase="${k}" ${this.claves.includes(k) ? "checked" : ""}> ${n}</label>`).join("")}</div>
            <div class="fila"><span>Atacante</span><select id="velocidad"><option value="1000">Por internet (1.000 intentos/s)</option>
              <option value="1000000000">Una computadora (10⁹/s)</option><option value="10000000000" selected>Varias GPU (10¹⁰/s)</option></select></div></div>
        </div>
        <div class="rejilla" style="align-content:start" id="conteo"></div>
      </div>`;
    const actualizar = () => this.actualizarClave();
    ["clave", "largo", "velocidad"].forEach(id => $("#" + id).addEventListener("input", actualizar));
    $$("[data-clase]").forEach(x => x.onchange = () => { this.claves = $$("[data-clase]").filter(y => y.checked).map(y => y.dataset.clase); actualizar(); });
    $("#ver-clave").onchange = e => $("#clave").type = e.target.checked ? "text" : "password";
    await actualizar();
  },

  async actualizarClave() {
    const r = await Motor.contrasena($("#clave").value, +$("#largo").value || 8, this.claves, +$("#velocidad").value);
    $("#requisitos").innerHTML = r.requisitos.map(([n, ok]) => `<span class="requisito" style="background:var(--${ok ? "verde" : "rojo"}-f);color:var(--${ok ? "verde" : "rojo"})">${icono(ok ? "check" : "x")}${esc(n)}</span>`).join("");
    const p = r.prueba;
    const nivel = !p ? -1 : p.segundos < 3600 ? 0 : p.segundos < 31536000 ? 1 : p.segundos < 31536000000 ? 2 : 3;
    const colores = ["#E53935", "#F2A93B", "#9CCC65", "#43A047"];
    $$("#medidor-clave span").forEach((s, i) => s.style.background = i <= nivel ? colores[nivel] : "#E5E8E2");
    $("#resultado-clave").innerHTML = !p ? `<span class="tenue">Escribe algo para medir cuánto tardaría un atacante.</span>` :
      `<b class="c-${p.cumple ? "bien" : "mal"}" style="font-size:17px">${p.cumple ? "Cumple la política" : "No cumple la política"}</b><br>
       <span class="suave">Se descifra en <b>${esc(p.tiempo)}</b> · ${p.alfabeto}<sup>${p.largo}</sup> combinaciones · ${p.bits} bits</span>`;
    $("#conteo").innerHTML = `
      <div class="panel"><h3>¿Cuántas contraseñas de ${r.largo} caracteres cumplen?</h3>
        <div class="cifras"><div class="cifra"><small>posibles (94<sup>${r.largo}</sup>)</small><b>${potencia(r.total)}</b></div>
        <div class="cifra"><small>cumplen la política</small><b class="c-bien">${potencia(r.validas)}</b></div>
        <div class="cifra"><small>fuerza bruta</small><b>${esc(r.tiempo)}</b></div></div>
        <div class="barra" style="margin:12px 0 4px"><span style="width:${(r.proporcion * 100).toFixed(1)}%;background:var(--verde-m)"></span></div>
        <span class="tenue">${(r.proporcion * 100).toFixed(1).replace(".", ",")} % de todas las posibles. Solo con minúsculas caerían en ${esc(r.tiempo_minusculas)}.</span></div>
      <div class="panel"><h3>Inclusión-exclusión, paso a paso</h3>
        <div class="mono" style="line-height:1.8">${r.terminos.map(t => `${t.signo > 0 ? "+" : "−"} ${String(t.base).padStart(2, " ")}<sup>${r.largo}</sup> &nbsp;<span class="tenue">${t.sin.length ? "sin " + esc(t.sin.join(", sin ")) : "todas"}</span>`).join("<br>")}
        <br><b>= ${potencia(r.validas)}</b></div>
        <p class="tenue">Se restan las que no tienen alguna clase exigida y se suman las que se restaron dos veces. Sin repetir caracteres: V(94, ${r.largo}) = ${potencia(r.sin_repetir)}.</p></div>
      <div class="panel"><h3>Según el largo</h3><table class="casos"><tr><th>Largo</th><th>Cumplen</th><th>%</th><th>Fuerza bruta</th></tr>
        ${r.tabla.map(f => `<tr style="${f.largo === r.largo ? "background:var(--verde-f)" : ""}"><td>${f.largo}</td><td>${potencia(f.validas)}</td><td>${(f.proporcion * 100).toFixed(1)} %</td><td>${esc(f.tiempo)}</td></tr>`).join("")}</table></div>`;
  },
};
