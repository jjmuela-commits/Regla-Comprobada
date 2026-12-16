"""Puente entre la página web y el motor en Python (se ejecuta dentro del navegador con
Pyodide). Cada función recibe y devuelve texto JSON para no depender de tipos de JavaScript.
"""
import io
import json
import zipfile

from reglacomprobada.modelo.codigo.proyecto import (
    analizar_proyecto, es_codigo, generar_pruebas, reporte_markdown)
from reglacomprobada.modelo.excepciones import PoliticaInvalidaError
from reglacomprobada.modelo.permisos.comparador_politicas import ComparadorPoliticas
from reglacomprobada.modelo.permisos.politica_acceso import PoliticaAcceso
from reglacomprobada.modelo.seguridad.politica_contrasena import (
    CLASES, MINUSCULA, TAMANO_ALFABETO, PoliticaContrasena, formatear_numero, formatear_tiempo)

MAXIMO_ARCHIVOS = 300
MAXIMO_BYTES = 400_000

_proyecto = None


def _json(valor):
    return json.dumps(valor, ensure_ascii=False)


# ---------------------------------------------------------------------- código
def analizar(archivos_json, nombre):
    global _proyecto
    _proyecto = analizar_proyecto(json.loads(archivos_json), nombre)
    return _json(_proyecto)


def leer_zip(datos):
    """Archivos .py y .java de un .zip: {ruta: código}. Quita la carpeta raíz común."""
    archivos = {}
    with zipfile.ZipFile(io.BytesIO(bytes(datos))) as comprimido:
        for info in comprimido.infolist():
            if info.is_dir() or not es_codigo(info.filename) or info.file_size > MAXIMO_BYTES:
                continue
            archivos[info.filename] = comprimido.read(info).decode("utf-8", errors="replace")
            if len(archivos) >= MAXIMO_ARCHIVOS:
                break
    partes = [ruta.split("/") for ruta in archivos]
    if partes and all(len(p) > 1 for p in partes) and len({p[0] for p in partes}) == 1:
        archivos = {"/".join(ruta.split("/")[1:]): codigo for ruta, codigo in archivos.items()}
    return _json(archivos)


def pruebas(nombre_archivo, nombre_funcion):
    archivo = next(a for a in _proyecto["archivos"] if a["nombre"] == nombre_archivo)
    funcion = next(f for f in archivo["funciones"] if f["nombre"] == nombre_funcion)
    return _json(generar_pruebas(archivo, funcion))


def reporte():
    return reporte_markdown(_proyecto)


# ---------------------------------------------------------------------- laboratorio
def comparar_politicas(anterior_json, nueva_json):
    try:
        anterior = PoliticaAcceso.desde_diccionario(json.loads(anterior_json))
        nueva = PoliticaAcceso.desde_diccionario(json.loads(nueva_json))
    except (PoliticaInvalidaError, ValueError) as error:
        return _json({"error": getattr(error, "mensaje", str(error))})
    analisis, cambios = ComparadorPoliticas().comparar(anterior, nueva)
    usuarios_a = {u.nombre: u for u in anterior.usuarios}
    usuarios_b = {u.nombre: u for u in nueva.usuarios}
    nombres = list(dict.fromkeys(list(usuarios_b) + list(usuarios_a)))
    acciones = list(dict.fromkeys(nueva.acciones + anterior.acciones))
    celdas = {}
    for nombre in nombres:
        for accion in acciones:
            antes = (nombre in usuarios_a and accion in anterior.acciones
                     and anterior.permite(usuarios_a[nombre], accion))
            despues = (nombre in usuarios_b and accion in nueva.acciones
                       and nueva.permite(usuarios_b[nombre], accion))
            celdas[nombre + "|" + accion] = ("gana" if despues and not antes else
                                             "pierde" if antes and not despues else
                                             "tiene" if despues else "nada")
    grafo = nueva.grafo
    return _json({
        "nombres": [anterior.nombre, nueva.nombre], "usuarios": nombres, "acciones": acciones,
        "celdas": celdas,
        "cambios": [{"sujeto": c.sujeto, "tipo": c.tipo_sujeto, "accion": c.accion,
                     "efecto": c.efecto} for c in cambios],
        "reglas": [{"accion": a.accion, "antes": a.texto_antes, "despues": a.texto_despues,
                    "estado": a.estado, "detalle": a.detalle} for a in analisis],
        "roles": {"vertices": grafo.vertices, "aristas": grafo.aristas(), "niveles": grafo.niveles(),
                  "ciclo": grafo.buscar_ciclo()},
    })


def contrasena(texto, longitud, claves_json, velocidad):
    claves = json.loads(claves_json)
    exigidas = [c for c in CLASES if c.clave in claves]
    politica = PoliticaContrasena(int(longitud), exigidas)
    cumple, requisitos = politica.validar(texto)
    prueba = None
    if texto:
        alfabeto = politica.alfabeto_usado(texto)
        combinaciones = alfabeto ** len(texto)
        segundos = politica.tiempo_fuerza_bruta(combinaciones, velocidad)
        prueba = {"cumple": cumple, "tiempo": formatear_tiempo(segundos), "segundos": segundos,
                  "alfabeto": alfabeto, "largo": len(texto),
                  "bits": round(politica.entropia_bits(alfabeto, len(texto)))}
    n = politica.longitud_minima
    conteo = politica.contar(n)
    terminos = []
    for termino in conteo.terminos:
        quitadas = ([c.nombre.split(" ", 1)[1] for c in termino.clases_excluidas]
                    if termino.clases_excluidas else [])
        terminos.append({"signo": termino.signo, "base": termino.base, "sin": quitadas})
    tabla = []
    for largo in range(6, 14, 2):
        fila = PoliticaContrasena(1, exigidas).contar(largo)
        tabla.append({"largo": largo, "validas": formatear_numero(fila.validas),
                      "proporcion": fila.proporcion,
                      "tiempo": formatear_tiempo(fila.validas / velocidad)})
    return _json({
        "requisitos": [[nombre, ok] for nombre, ok in requisitos], "prueba": prueba,
        "regla": politica.texto_regla(), "alfabeto": TAMANO_ALFABETO, "largo": n,
        "total": formatear_numero(conteo.total), "validas": formatear_numero(conteo.validas),
        "proporcion": conteo.proporcion, "terminos": terminos,
        "tiempo": formatear_tiempo(conteo.validas / velocidad),
        "tiempo_minusculas": formatear_tiempo(MINUSCULA.tamano ** n / velocidad),
        "sin_repetir": formatear_numero(conteo.sin_repetir), "tabla": tabla,
    })
