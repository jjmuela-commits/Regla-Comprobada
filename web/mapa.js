// Mapa de la ciudad: dibuja el grafo de flujo de una función como calles y cruces, y
// mueve personajes por los caminos. El motor de Python ya calculó columnas y filas.

const COL = 180, FILA = 112, MX = 100, MY = 70;
const COLORES_PERSONAJE = ["#1565C0", "#D84315", "#6A1B9A", "#00838F", "#AD1457", "#2E7D32"];
const NS = "http://www.w3.org/2000/svg";

function largo(puntos) {
  let total = 0;
  for (let i = 1; i < puntos.length; i++) total += Math.hypot(puntos[i][0] - puntos[i - 1][0], puntos[i][1] - puntos[i - 1][1]);
  return total;
}

function puntoA(puntos, distancia) {
  for (let i = 1; i < puntos.length; i++) {
    const [x0, y0] = puntos[i - 1], [x1, y1] = puntos[i];
    const d = Math.hypot(x1 - x0, y1 - y0);
    if (distancia <= d) { const k = d ? distancia / d : 0; return [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k]; }
    distancia -= d;
  }
  return puntos[puntos.length - 1];
}

function recorte(puntos, distancia) {
  // Puntos del inicio de la polilínea hasta la distancia dada.
  const salida = [puntos[0]];
  for (let i = 1; i < puntos.length; i++) {
    const [x0, y0] = puntos[i - 1], [x1, y1] = puntos[i];
    const d = Math.hypot(x1 - x0, y1 - y0);
    if (distancia <= d) { salida.push(puntoA([puntos[i - 1], puntos[i]], distancia)); return salida; }
    salida.push(puntos[i]); distancia -= d;
  }
  return salida;
}

function azar(semilla) {
  let s = 0;
  for (const c of semilla) s = (s * 31 + c.charCodeAt(0)) >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

class Ciudad {
  constructor(lienzo, eventos) {
    this.lienzo = lienzo;
    this.eventos = eventos;
    this.escala = 1;
    this.velocidad = 1;
    this.turno = 0;
  }

  pos(v) { return [MX + v.columna * COL, MY + v.fila * FILA]; }

  dibujar(funcion) {
    this.detener();
    this.funcion = funcion;
    const V = funcion.vertices, A = funcion.aristas;
    this.V = Object.fromEntries(V.map(v => [v.id, v]));
    const maxCol = Math.max(...V.map(v => v.columna)), maxFila = Math.max(...V.map(v => v.fila));
    const ocupado = new Set(V.map(v => v.columna + "," + v.fila));
    const libreFila = (fila, c1, c2) => { for (let c = Math.min(c1, c2) + 1; c < Math.max(c1, c2); c++) if (ocupado.has(c + "," + fila)) return false; return true; };
    let carril = 0;
    const baseCarril = MY + maxFila * FILA + FILA * 0.62;
    this.rutas = {};
    for (const a of A) {
      const o = this.V[a.origen], d = this.V[a.destino];
      const [ax, ay] = this.pos(o), [bx, by] = this.pos(d);
      let p;
      if (a.vuelta) {
        const y = baseCarril + carril++ * 30;
        p = [[ax, ay], [ax + COL / 2, ay], [ax + COL / 2, y], [bx - COL / 2, y], [bx - COL / 2, by], [bx, by]];
      } else if (o.fila === d.fila) {
        p = (d.columna - o.columna <= 1 || libreFila(o.fila, o.columna, d.columna)) ? [[ax, ay], [bx, by]]
          : [[ax, ay], [ax + COL / 2, ay], [ax + COL / 2, ay - FILA / 2], [bx - COL / 2, ay - FILA / 2], [bx - COL / 2, by], [bx, by]];
      } else if (libreFila(d.fila, o.columna, d.columna)) {
        p = [[ax, ay], [ax + COL / 2, ay], [ax + COL / 2, by], [bx, by]];
      } else if (libreFila(o.fila, o.columna, d.columna)) {
        p = [[ax, ay], [bx - COL / 2, ay], [bx - COL / 2, by], [bx, by]];
      } else {
        const ym = by + (ay < by ? -FILA / 2 : FILA / 2);
        p = [[ax, ay], [ax + COL / 2, ay], [ax + COL / 2, ym], [bx - COL / 2, ym], [bx - COL / 2, by], [bx, by]];
      }
      this.rutas[a.id] = p;
    }
    this.ancho = MX * 2 + maxCol * COL;
    this.alto = Math.max(MY * 2 + maxFila * FILA, carril ? baseCarril + (carril - 1) * 30 + 60 : 0);
    this._pintar();
    this.ajustar();
  }

  _pintar() {
    const A = this.funcion.aristas;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", this.ancho); svg.setAttribute("height", this.alto);
    const capa = (attrs, tipo = "polyline") => { const e = document.createElementNS(NS, tipo); for (const k in attrs) e.setAttribute(k, attrs[k]); svg.appendChild(e); return e; };
    const pts = p => p.map(q => q.join(",")).join(" ");

    // Árboles donde no hay calles ni lugares.
    const rnd = azar(this.funcion.nombre);
    const segmentos = Object.values(this.rutas).flatMap(p => p.slice(1).map((q, i) => [p[i], q]));
    const lejos = (x, y) => segmentos.every(([[x0, y0], [x1, y1]]) => {
      const dx = x1 - x0, dy = y1 - y0, l = dx * dx + dy * dy || 1;
      const t = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / l));
      return Math.hypot(x - x0 - t * dx, y - y0 - t * dy) > 34;
    }) && this.funcion.vertices.every(v => { const [vx, vy] = this.pos(v); return Math.abs(x - vx) > 100 || Math.abs(y - vy) > 40; });
    for (let i = 0; i < (this.ancho * this.alto) / 5200; i++) {
      const x = rnd() * this.ancho, y = rnd() * this.alto, r = 9 + rnd() * 9;
      if (lejos(x, y)) {
        capa({ cx: x, cy: y + 3, r, fill: "#A9CB86" }, "circle");
        capa({ cx: x, cy: y, r, fill: rnd() < .5 ? "#8DBF63" : "#7DB356" }, "circle");
      }
    }
    for (const a of A) capa({ points: pts(this.rutas[a.id]), fill: "none", stroke: "#E9EDE4", "stroke-width": 32, "stroke-linecap": "round", "stroke-linejoin": "round" });
    for (const v of this.funcion.vertices.filter(v => v.tipo === "bucle")) {
      const [x, y] = this.pos(v);
      capa({ cx: x, cy: y, r: 46, fill: "none", stroke: "#E9EDE4", "stroke-width": 32 }, "circle");
    }
    for (const a of A) capa({ points: pts(this.rutas[a.id]), fill: "none", stroke: a.cerrada ? "#C4C9C0" : "#8E978C", "stroke-width": 22, "stroke-linecap": "round", "stroke-linejoin": "round" });
    for (const v of this.funcion.vertices.filter(v => v.tipo === "bucle")) {
      const [x, y] = this.pos(v);
      capa({ cx: x, cy: y, r: 46, fill: "#9BC86E", stroke: "#8E978C", "stroke-width": 20 }, "circle");
      capa({ cx: x, cy: y, r: 46, fill: "none", stroke: "#E1D4FF", "stroke-width": 2, "stroke-dasharray": "6 8", class: "flujo" }, "circle");
    }
    for (const a of A) {
      if (a.cerrada) continue;
      capa({ points: pts(this.rutas[a.id]), fill: "none", stroke: a.vuelta ? "#E1D4FF" : "#FFFFFF", "stroke-width": 2.2, "stroke-dasharray": "8 8", class: "flujo" });
    }
    this.rastros = document.createElementNS(NS, "g");
    svg.appendChild(this.rastros);

    const interior = document.createElement("div");
    interior.className = "lienzo-interior";
    interior.style.width = this.ancho + "px"; interior.style.height = this.alto + "px";
    interior.appendChild(svg);
    this.interior = interior;
    this.lugares = {};

    // Etiquetas «sí» / «no» y barreras de las calles cerradas.
    for (const a of A) {
      if (!a.etiqueta) continue;
      const [x, y] = puntoA(this.rutas[a.id], a.etiqueta === "no" || a.etiqueta === "termina" ? 46 : 40);
      const e = document.createElement("div");
      e.className = "etiqueta-calle" + (a.vuelta ? " vuelta" : "");
      e.textContent = a.vuelta ? "↺ " + a.etiqueta : a.etiqueta;
      e.style.left = x + "px"; e.style.top = y + "px";
      interior.appendChild(e);
      if (a.cerrada) {
        const [bx, by] = puntoA(this.rutas[a.id], Math.min(largo(this.rutas[a.id]) * .5, 95));
        const b = document.createElement("div");
        b.className = "barrera"; b.innerHTML = icono("barrier-block");
        b.title = "Calle cerrada: este camino es imposible";
        b.style.left = bx + "px"; b.style.top = by + "px";
        b.onclick = () => this.eventos.alElegirBarrera && this.eventos.alElegirBarrera(a);
        interior.appendChild(b);
        a._barrera = [bx, by];
      }
    }
    for (const v of this.funcion.vertices) interior.appendChild(this._lugar(v));

    const tam = document.createElement("div");
    tam.appendChild(interior);
    this.tamano = tam;
    this.lienzo.querySelectorAll(":scope > div:not(.controles-mapa)").forEach(e => e.remove());
    this.lienzo.appendChild(tam);
  }

  _lugar(v) {
    const e = document.createElement("div");
    const [x, y] = this.pos(v);
    const corto = (t, n = 24) => t.length > n ? t.slice(0, n - 1) + "…" : t;
    let clase = v.tipo, ic, html;
    if (v.tipo === "inicio") { ic = "user"; html = `<span class="txt">${esc(corto(v.texto.split(".").pop(), 20))}()</span>`; }
    else if (v.tipo === "pregunta") { ic = "arrows-split-2"; html = `<span class="txt"><span class="ln">L${v.linea} · ${esc(v.detalle)}</span>${esc(corto(v.texto))}</span>`; }
    else if (v.tipo === "bucle") { ic = "repeat"; html = `<span class="txt"><span class="ln">L${v.linea} · ${esc(v.detalle)}</span>${esc(corto(v.texto))}</span>`; }
    else if (v.tipo === "salida") {
      const error = /^(raise|throw)/.test(v.texto);
      ic = error ? "alert-triangle" : "flag"; if (error) clase += " error";
      html = `<span class="txt"><span class="ln">L${v.linea}</span>${esc(corto(v.texto))}</span>`;
    } else { ic = "flag-checkered"; html = `<span class="txt">Termina</span>`; }
    if (v.muerto) { clase += " muerto"; ic = "barrier-block"; }
    e.className = "lugar " + clase;
    e.innerHTML = icono(ic) + html;
    e.title = (v.linea ? "Línea " + v.linea + ": " : "") + v.texto;
    if (v.hallazgos && v.hallazgos.length) {
      const g = v.hallazgos.some(t => t === "nunca" || t === "inalcanzable") ? "#C62828" : v.hallazgos.some(t => t !== "simplificable") ? "#E0A030" : "#1565C0";
      e.insertAdjacentHTML("beforeend", `<span class="alerta" style="background:${g}">!</span>`);
    }
    e.style.left = x + "px"; e.style.top = y + "px";
    e.onclick = () => this.eventos.alElegirVertice && this.eventos.alElegirVertice(v);
    this.lugares[v.id] = e;
    return e;
  }

  // ------------------------------------------------------------------ zoom
  zoom(factor) { this.escala = Math.max(.35, Math.min(1.8, this.escala * factor)); this._aplicarEscala(); }
  ajustar(todo = false) {
    const ancho = this.lienzo.clientWidth - 20, alto = this.lienzo.clientHeight - 20;
    this.escala = Math.max(todo ? .3 : .72,Math.min(1.1, ancho / this.ancho, alto / this.alto));
    this._aplicarEscala();
  }
  _aplicarEscala() {
    if (!this.interior) return;
    this.interior.style.transform = `scale(${this.escala})`;
    this.tamano.style.width = this.ancho * this.escala + "px";
    this.tamano.style.height = this.alto * this.escala + "px";
  }

  // ------------------------------------------------------------------ recorridos
  detener() {
    this.turno++;
    this.saltando = false;
    if (this.interior) {
      this.interior.querySelectorAll(".personaje").forEach(p => p.remove());
      this.rastros && (this.rastros.innerHTML = "");
      Object.values(this.lugares || {}).forEach(l => l.classList.remove("actual"));
    }
  }

  saltar() { this.saltando = true; }

  _personaje(color) {
    const p = document.createElement("div");
    p.className = "personaje"; p.style.background = color; p.innerHTML = icono("user");
    this.interior.appendChild(p);
    const r = document.createElementNS(NS, "polyline");
    r.setAttribute("fill", "none"); r.setAttribute("stroke", color); r.setAttribute("stroke-width", 7);
    r.setAttribute("stroke-linecap", "round"); r.setAttribute("stroke-linejoin", "round"); r.setAttribute("opacity", ".55");
    this.rastros.appendChild(r);
    return { p, r, puntos: [] };
  }

  // El rastro sigue las esquinas de la calle aunque el personaje avance a saltos.
  _colocar(pj, x, y, tramo = null) {
    pj.p.style.left = x + "px"; pj.p.style.top = y + "px";
    const puntos = tramo ? pj.puntos.concat(tramo) : (pj.puntos.push([x, y]), pj.puntos);
    pj.r.setAttribute("points", puntos.map(q => q.join(",")).join(" "));
  }

  _seguir(x, y) {
    const l = this.lienzo, s = this.escala;
    const vx = x * s - l.scrollLeft, vy = y * s - l.scrollTop;
    if (vx < 60 || vx > l.clientWidth - 60 || vy < 60 || vy > l.clientHeight - 60)
      l.scrollTo({ left: x * s - l.clientWidth / 2, top: y * s - l.clientHeight / 2, behavior: "smooth" });
  }

  async _mover(pj, puntos, turno, seguir) {
    const total = largo(puntos);
    let recorrido = 0, antes = performance.now();
    while (recorrido < total) {
      if (turno !== this.turno) return false;
      if (this.saltando) recorrido = total;
      await new Promise(r => requestAnimationFrame(r));
      const ahora = performance.now();
      recorrido = Math.min(total, recorrido + Math.min(ahora - antes, 60) * 0.17 * this.velocidad);
      antes = ahora;
      const tramo = recorte(puntos, recorrido);
      const [x, y] = tramo[tramo.length - 1];
      this._colocar(pj, x, y, tramo);
      if (seguir) this._seguir(x, y);
    }
    pj.puntos = pj.puntos.concat(puntos);
    return true;
  }

  async _pausa(ms, turno) {
    if (this.saltando) return turno === this.turno;
    const fin = performance.now() + ms / this.velocidad;
    while (performance.now() < fin) { if (turno !== this.turno || this.saltando) break; await new Promise(r => setTimeout(r, 30)); }
    return turno === this.turno;
  }

  // Recorre un camino. eventos.alNarrar recibe {tipo, vertice, arista}.
  async recorrer(camino, { color = COLORES_PERSONAJE[0], narrar = true, limpiar = true } = {}) {
    if (limpiar) this.detener();
    const turno = this.turno;
    this.saltando = false;
    const pj = this._personaje(color);
    const inicio = this.V[0];
    this._colocar(pj, ...this.pos(inicio));
    const contar = (tipo, vertice, arista) => {
      if (!narrar) return;
      Object.values(this.lugares).forEach(l => l.classList.remove("actual"));
      if (vertice) this.lugares[vertice.id].classList.add("actual");
      this.eventos.alNarrar && this.eventos.alNarrar({ tipo, vertice, arista, camino });
    };
    contar("inicio", inicio);
    if (!(await this._pausa(700, turno))) return false;
    for (const id of camino.aristas) {
      const a = this.funcion.aristas[id];
      const origen = this.V[a.origen];
      if (a.etiqueta) { contar("decision", origen, a); if (!(await this._pausa(650, turno))) return false; }
      if (a.cerrada) {
        const ruta = recorte(this.rutas[a.id], this._distanciaBarrera(a) - 22);
        if (!(await this._mover(pj, ruta, turno, narrar))) return false;
        contar("bloqueo", origen, a);
        await this._pausa(500, turno);
        if (!(await this._mover(pj, [...ruta].reverse(), turno, narrar))) return false;
        return true;
      }
      if (!(await this._mover(pj, this.rutas[a.id], turno, narrar))) return false;
      const destino = this.V[a.destino];
      contar(a.vuelta ? "vuelta" : "llegada", destino, a);
      if (destino.tipo === "salida" || destino.tipo === "fin") break;
      if (!(await this._pausa(a.vuelta ? 650 : 250, turno))) return false;
    }
    contar("fin", this.V[camino.salida]);
    return true;
  }

  _distanciaBarrera(a) {
    const ruta = this.rutas[a.id];
    let mejor = 0, menor = Infinity;
    for (let d = 0; d <= largo(ruta); d += 4) {
      const [x, y] = puntoA(ruta, d);
      const dist = Math.hypot(x - a._barrera[0], y - a._barrera[1]);
      if (dist < menor) { menor = dist; mejor = d; }
    }
    return mejor;
  }

  async todos(caminos) {
    this.detener();
    const vivos = caminos.filter(c => !c.cerrado).slice(0, COLORES_PERSONAJE.length);
    await Promise.all(vivos.map((c, i) => this.recorrer(c, { color: COLORES_PERSONAJE[i], narrar: false, limpiar: false })));
    return vivos.length;
  }
}
