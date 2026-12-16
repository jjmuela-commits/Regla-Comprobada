// Carga el motor de Python (el mismo código del proyecto) dentro del navegador con Pyodide
// y obtiene los archivos a revisar: ejemplo, carpeta, archivos sueltos, .zip o GitHub.

const ARCHIVOS_MOTOR = [
  "__init__.py", "web_api.py",
  "modelo/__init__.py", "modelo/analizador_expresion.py", "modelo/catalogo_escenarios.py",
  "modelo/comparador_equivalencia.py", "modelo/escenario.py", "modelo/excepciones.py",
  "modelo/exportador_regla.py", "modelo/ley_logica.py", "modelo/mapa_karnaugh.py", "modelo/nodo.py",
  "modelo/notacion.py", "modelo/paso_simplificacion.py", "modelo/relacion_condicional.py",
  "modelo/resultado_comparacion.py", "modelo/resultado_simplificacion.py", "modelo/simplificador.py",
  "modelo/tabla_verdad.py", "modelo/tipo_nodo.py",
  "modelo/codigo/__init__.py", "modelo/codigo/estructura.py", "modelo/codigo/lector_python.py",
  "modelo/codigo/lector_java.py", "modelo/codigo/revisor_condiciones.py", "modelo/codigo/grafo_flujo.py",
  "modelo/codigo/proyecto.py",
  "modelo/permisos/__init__.py", "modelo/permisos/comparador_politicas.py", "modelo/permisos/grafo_roles.py",
  "modelo/permisos/politica_acceso.py",
  "modelo/seguridad/__init__.py", "modelo/seguridad/politica_contrasena.py",
];

const EJEMPLO = {
  nombre: "biblioteca (ejemplo)",
  carpeta: "ejemplos/proyecto_biblioteca/",
  archivos: ["login.py", "prestamos.py", "reportes.py", "Multas.java", "Usuarios.java"],
};

const Motor = {
  api: null,
  listo: null,

  iniciar() {
    this.listo = (async () => {
      const py = await loadPyodide();
      py.FS.mkdirTree("/motor/reglacomprobada");
      const textos = await Promise.all(ARCHIVOS_MOTOR.map(async ruta => {
        const r = await fetch("reglacomprobada/" + ruta + "?v=" + Date.now());
        if (!r.ok) throw new Error("No se encontró " + ruta);
        return [ruta, await r.text()];
      }));
      for (const [ruta, texto] of textos) {
        const carpeta = "/motor/reglacomprobada/" + ruta.split("/").slice(0, -1).join("/");
        py.FS.mkdirTree(carpeta);
        py.FS.writeFile("/motor/reglacomprobada/" + ruta, texto);
      }
      py.runPython("import sys; sys.path.insert(0, '/motor')");
      this.py = py;
      this.api = py.pyimport("reglacomprobada.web_api");
      return true;
    })();
    return this.listo;
  },

  async llamar(funcion, ...argumentos) {
    await this.listo;
    const resultado = this.api[funcion](...argumentos);
    return typeof resultado === "string" && /^[\[{]/.test(resultado) ? JSON.parse(resultado) : resultado;
  },

  analizar(archivos, nombre) { return this.llamar("analizar", JSON.stringify(archivos), nombre); },
  pruebas(archivo, funcion) { return this.llamar("pruebas", archivo, funcion); },
  reporte() { return this.llamar("reporte"); },
  compararPoliticas(a, b) { return this.llamar("comparar_politicas", JSON.stringify(a), JSON.stringify(b)); },
  contrasena(texto, largo, clases, velocidad) { return this.llamar("contrasena", texto, largo, JSON.stringify(clases), velocidad); },

  async leerZip(buffer) {
    await this.listo;
    const datos = this.py.toPy(new Uint8Array(buffer));
    try { return JSON.parse(this.api.leer_zip(datos)); } finally { datos.destroy(); }
  },
};

// ------------------------------------------------------------------ fuentes de archivos
const esCodigo = nombre => /\.(py|java)$/i.test(nombre) && !nombre.includes("__pycache__");

const Fuentes = {
  async ejemplo() {
    const archivos = {};
    for (const nombre of EJEMPLO.archivos) {
      const r = await fetch(EJEMPLO.carpeta + nombre + "?v=" + Date.now());
      archivos[nombre] = await r.text();
    }
    return { nombre: EJEMPLO.nombre, archivos };
  },

  // Lista de File (input de archivos o carpeta). Un .zip se abre con Python.
  async desdeArchivos(lista) {
    const archivos = {};
    let nombre = "mi proyecto";
    for (const archivo of lista) {
      const ruta = archivo.webkitRelativePath || archivo.ruta || archivo.name;
      if (/\.zip$/i.test(archivo.name)) {
        Object.assign(archivos, await Motor.leerZip(await archivo.arrayBuffer()));
        nombre = archivo.name.replace(/\.zip$/i, "");
      } else if (esCodigo(ruta) && archivo.size < 400000) {
        archivos[ruta] = await archivo.text();
      }
    }
    const rutas = Object.keys(archivos);
    if (rutas.length && rutas.every(r => r.includes("/")) && new Set(rutas.map(r => r.split("/")[0])).size === 1) {
      nombre = rutas[0].split("/")[0];
      for (const r of rutas) { archivos[r.split("/").slice(1).join("/")] = archivos[r]; delete archivos[r]; }
    }
    return { nombre, archivos };
  },

  // Carpetas arrastradas: se recorren con la API de entradas del sistema de archivos.
  async desdeArrastre(items) {
    const archivos = [];
    const leer = entrada => new Promise(resolver => {
      if (entrada.isFile) {
        entrada.file(f => { f.ruta = entrada.fullPath.replace(/^\//, ""); archivos.push(f); resolver(); }, () => resolver());
      } else if (entrada.isDirectory) {
        const lector = entrada.createReader();
        const todas = [];
        const lote = () => lector.readEntries(async lista => {
          if (!lista.length) { await Promise.all(todas.map(leer)); resolver(); return; }
          todas.push(...lista); lote();
        }, () => resolver());
        lote();
      } else resolver();
    });
    await Promise.all([...items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean).map(leer));
    return this.desdeArchivos(archivos);
  },

  async github(enlace, progreso) {
    const m = enlace.trim().match(/github\.com\/([^/\s]+)\/([^/\s#?]+)(?:\/tree\/([^/\s]+)(?:\/(.*))?)?/i);
    if (!m) throw new Error("Pega un enlace como https://github.com/usuario/repositorio");
    const [, dueno, repo0, rama0, sub] = m;
    const repo = repo0.replace(/\.git$/, "");
    let rama = rama0;
    if (!rama) {
      const r = await fetch(`https://api.github.com/repos/${dueno}/${repo}`);
      if (!r.ok) throw new Error(r.status === 404 ? "No existe o es privado" : "GitHub no respondió (" + r.status + ")");
      rama = (await r.json()).default_branch;
    }
    const r = await fetch(`https://api.github.com/repos/${dueno}/${repo}/git/trees/${rama}?recursive=1`);
    if (!r.ok) throw new Error("No se pudo leer el repositorio (" + r.status + ")");
    const arbol = await r.json();
    const rutas = arbol.tree.filter(x => x.type === "blob" && esCodigo(x.path) && (!sub || x.path.startsWith(sub)) && x.size < 400000)
      .map(x => x.path).slice(0, 120);
    if (!rutas.length) throw new Error("El repositorio no tiene archivos .py ni .java");
    const archivos = {};
    let hechos = 0;
    await Promise.all(rutas.map(async ruta => {
      const t = await fetch(`https://raw.githubusercontent.com/${dueno}/${repo}/${rama}/${ruta.split("/").map(encodeURIComponent).join("/")}`);
      if (t.ok) archivos[sub ? ruta.slice(sub.length).replace(/^\//, "") : ruta] = await t.text();
      progreso && progreso(++hechos, rutas.length);
    }));
    return { nombre: dueno + "/" + repo, archivos };
  },
};
