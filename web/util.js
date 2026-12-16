// Utilidades comunes de la interfaz.
const $ = (selector, raiz = document) => raiz.querySelector(selector);
const $$ = (selector, raiz = document) => [...raiz.querySelectorAll(selector)];

function esc(texto) {
  return String(texto ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

const icono = (nombre, clase = "") => `<i class="ti ti-${nombre} ${clase}"></i>`;

function aviso(texto, tipo = "") {
  const caja = document.createElement("div");
  caja.className = "aviso " + tipo;
  caja.innerHTML = icono(tipo === "mal" ? "alert-triangle" : "circle-check") + `<span>${esc(texto)}</span>`;
  $("#avisos").appendChild(caja);
  setTimeout(() => caja.remove(), 4200);
}

function cortina(texto) {
  const c = $("#cortina");
  if (texto === false) { c.hidden = true; return; }
  $("#cortina-texto").textContent = texto;
  c.hidden = false;
}

const pintar = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 20)));

function descargar(nombre, texto) {
  const url = URL.createObjectURL(new Blob([texto], { type: "text/plain;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = nombre; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function copiar(texto) {
  try { await navigator.clipboard.writeText(texto); aviso("Copiado al portapapeles"); }
  catch { aviso("No se pudo copiar; selecciónalo a mano", "mal"); }
}

// ------------------------------------------------------------------ resaltado de código
const PALABRAS = {
  python: new Set("def class if elif else while for in return raise break continue and or not is None True False import from as try except finally with lambda pass yield global nonlocal assert del async await".split(" ")),
  java: new Set("public private protected static final class interface enum record void int long double float boolean char byte short new return if else while for do switch case default break continue throw throws try catch finally this super null true false import package extends implements var instanceof".split(" ")),
};

function resaltar(linea, lenguaje) {
  const comentario = lenguaje === "java" ? "\\/\\/.*" : "#.*";
  const patron = new RegExp(`(${comentario})|("(?:\\\\.|[^"\\\\])*"|'(?:\\\\.|[^'\\\\])*')|(\\b\\d+(?:\\.\\d+)?\\b)|([A-Za-z_][\\w]*)`, "g");
  let salida = "", ultimo = 0, m;
  while ((m = patron.exec(linea))) {
    salida += esc(linea.slice(ultimo, m.index));
    if (m[1]) salida += `<span class="cm">${esc(m[1])}</span>`;
    else if (m[2]) salida += `<span class="s">${esc(m[2])}</span>`;
    else if (m[3]) salida += `<span class="n">${esc(m[3])}</span>`;
    else salida += PALABRAS[lenguaje].has(m[4]) ? `<span class="k">${esc(m[4])}</span>` : esc(m[4]);
    ultimo = patron.lastIndex;
  }
  return salida + esc(linea.slice(ultimo));
}

// ------------------------------------------------------------------ textos comunes
const GRAVEDAD = {
  mal: { icono: "circle-x", nombre: "grave", clase: "mal" },
  aviso: { icono: "alert-triangle", nombre: "aviso", clase: "aviso" },
  info: { icono: "info-circle", nombre: "se puede mejorar", clase: "info" },
};

const TIPOS = {
  "nunca": { titulo: "Código muerto", icono: "skull", explicacion: "La condición es imposible: ese bloque jamás se ejecuta." },
  "inalcanzable": { titulo: "Rama inalcanzable", icono: "barrier-block", explicacion: "Por lo que pasó antes, nunca se llega a cumplir." },
  "siempre": { titulo: "Siempre se cumple", icono: "infinity", explicacion: "El if no filtra nada: deja pasar todo." },
  "redundante": { titulo: "Ya se sabe", icono: "copy", explicacion: "En ese punto la condición ya es verdadera." },
  "parte que sobra": { titulo: "Una parte sobra", icono: "scissors", explicacion: "Un pedazo del and / or ya está decidido." },
  "simplificable": { titulo: "Se puede simplificar", icono: "wand", explicacion: "Hay una condición más corta y equivalente." },
};

function colorSalud(nota) {
  if (nota === null || nota === undefined) return "#9E9E9E";
  if (nota >= 85) return "#43A047";
  if (nota >= 65) return "#F2A93B";
  return "#E53935";
}

function textoSalud(nota) {
  if (nota === null || nota === undefined) return "No se pudo leer";
  if (nota >= 85) return "Código sano";
  if (nota >= 65) return "Necesita una revisión";
  return "Tiene problemas serios";
}

const plural = (n, uno, varios) => n + " " + (n === 1 ? uno : varios);
