#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================================
# Flujos de negocio — Agente QA MARCA México (Playwright)
# ============================================================================
# Qué hace este archivo:
#   Automatiza flujos que hace un usuario real dentro de la página:
#   abrir la portada, apretar botones, entrar a un módulo, abrir un
#   artículo, volver, buscar un texto. Eso NO lo puede hacer el agente
#   HTTP (agente_qa_marca.py), que solo pide URLs y lee el HTML.
#   Para flujos se necesita un navegador de verdad: Playwright.
#
# Cómo se corre en tu Mac:
#   pip install playwright
#   playwright install chromium
#   python3 flujos_negocio.py --flujos flujos_negocio.json --out reporte-flujos.json
#
# Regla de oro (léela antes de agregar un flujo):
#   Los flujos de LECTURA (navegar, abrir notas, buscar) sí se pueden
#   correr contra marca.com/mx en producción, porque no cambian nada.
#   Los flujos de ESCRITURA (login, alta de usuarios, crear, pagar,
#   borrar) NUNCA se corren en producción con datos reales. Esos van
#   contra un entorno de pruebas, con un usuario de pruebas, y las
#   credenciales se pasan por variables de entorno, NUNCA escritas
#   en el código ni en el JSON.
#
# Mejores prácticas aplicadas:
#   1. Un paso = una acción: ir_a, click_texto, click_selector,
#      escribir, verificar_texto, verificar_url_contiene, volver.
#   2. Los flujos viven en JSON, no en código: para agregar un flujo
#      nuevo, editas flujos_negocio.json, no este archivo.
#   3. Cada flujo es independiente: si uno falla, los demás siguen.
#   4. Timeouts explícitos: si un botón no aparece en 10s, el paso falla.
#   5. Reporte JSON igual que el agente HTTP, para comparar corridas.
# ============================================================================

import argparse  # Importa argparse: lee --flujos y --out de la terminal
import json  # Importa json: lee los flujos y escribe el reporte final
import sys  # Importa sys: devuelve el código de salida del proceso
import time  # Importa time: mide cuánto tarda cada flujo
from dataclasses import dataclass, field  # Importa dataclass/field: crea clases de datos
from datetime import datetime, timezone  # Importa datetime/timezone: marca inicio y fin en UTC
from typing import Dict, List  # Importa tipos: anota listas y diccionarios

try:  # Intenta importar Playwright: si no está instalado, se avisa con instrucciones
    from playwright.sync_api import sync_playwright  # Importa sync_playwright: abre Chromium y lo controla paso a paso
except ImportError:  # Si Playwright no está instalado, entra aquí
    sync_playwright = None  # Guarda None para detectar abajo que falta Playwright


# ============================================================================
# FlujoStep — UN paso de UN flujo de negocio.
# Ejemplo: {"accion": "click_texto", "texto": "Fútbol"}
# ============================================================================
@dataclass  # Decorador: crea la clase de datos FlujoStep
class FlujoStep:  # Define la clase FlujoStep: un paso dentro de un flujo
    """Un paso: acción + datos (url, texto, selector o segundos según la acción)."""  # Docstring: explica la clase
    accion: str  # Guarda la acción: ir_a, click_texto, click_selector, escribir, verificar_texto, verificar_url_contiene, volver, esperar_segundos
    url: str = ""  # Guarda la URL, solo se usa si accion es ir_a
    texto: str = ""  # Guarda el texto a buscar o a escribir, según la acción
    selector: str = ""  # Guarda el selector CSS, solo se usa si accion es click_selector o escribir
    segundos: float = 0.0  # Guarda los segundos a esperar, solo se usa si accion es esperar_segundos


# ============================================================================
# FlujoNegocio — UN flujo completo: id, nombre y su lista de pasos.
# Ejemplo: Portada → Fútbol → primer artículo.
# ============================================================================
@dataclass  # Decorador: crea la clase de datos FlujoNegocio
class FlujoNegocio:  # Define la clase FlujoNegocio: un flujo de negocio completo
    """Un flujo: id, nombre y pasos en orden. Si un paso falla, el flujo falla."""  # Docstring: explica la clase
    id: str  # Guarda el id del flujo, ej. FLUJO-01
    nombre: str  # Guarda el nombre legible del flujo
    pasos: List[FlujoStep] = field(default_factory=list)  # Guarda la lista de pasos en orden


# ============================================================================
# FlujoRunner — EJECUTA los flujos con Playwright. Es el único que toca
# el navegador. Cada flujo abre su propia página, así no se contamina
# el estado del flujo anterior (cookies, navegación, etc.).
# ============================================================================
class FlujoRunner:  # Define la clase FlujoRunner: ejecuta flujos en Chromium
    """Ejecuta flujos en Chromium headless y devuelve PASS/FAIL por flujo."""  # Docstring: explica la clase

    def __init__(self, headless: bool = True) -> None:  # Constructor: recibe si el navegador se ve o no
        """Guarda si Chromium corre sin ventana (headless=True, lo normal en CI/Mac)."""  # Docstring: explica el constructor
        self.headless = headless  # Guarda el modo headless en la instancia

    def run_flujo(self, page, flujo: FlujoNegocio) -> Dict:  # Método run_flujo: ejecuta UN flujo en una página ya abierta
        """Ejecuta los pasos de un flujo en orden; si uno falla, el flujo falla y se anota por qué."""  # Docstring: explica el método
        start = time.time()  # Marca el inicio del flujo para medir su duración
        try:  # Abre el bloque try: si un paso lanza excepción, el flujo falla con ese mensaje
            for step in flujo.pasos:  # Recorre cada paso del flujo, en orden
                self.run_paso(page, step)  # Ejecuta ese paso en la página
            return {"id": flujo.id, "nombre": flujo.nombre, "passed": True, "detail": f"{time.time() - start:.2f}s", "error": ""}  # Devuelve PASS con la duración
        except Exception as error:  # Si cualquier paso falla, entra aquí
            return {"id": flujo.id, "nombre": flujo.nombre, "passed": False, "detail": f"falló en {time.time() - start:.2f}s", "error": str(error)}  # Devuelve FAIL con el mensaje del error

    def run_paso(self, page, step: FlujoStep) -> None:  # Método run_paso: ejecuta UN paso según su acción
        """Ejecuta un paso: ir_a, click, escribir, verificar o esperar. Lanza excepción si no se cumple."""  # Docstring: explica el método
        if step.accion == "ir_a":  # Si la acción es ir_a, navega a una URL
            page.goto(step.url, timeout=30000)  # Navega a la URL con timeout de 30s
        elif step.accion == "click_texto":  # Si la acción es click_texto, aprieta el primer elemento con ese texto
            page.get_by_text(step.texto, exact=False).first.click(timeout=10000)  # Busca el texto y hace click, espera hasta 10s
        elif step.accion == "click_selector":  # Si la acción es click_selector, aprieta por selector CSS
            page.locator(step.selector).first.click(timeout=10000)  # Busca el selector y hace click, espera hasta 10s
        elif step.accion == "escribir":  # Si la acción es escribir, escribe texto en un campo
            page.locator(step.selector).fill(step.texto, timeout=10000)  # Llena el campo del selector con el texto, espera hasta 10s
        elif step.accion == "verificar_texto":  # Si la acción es verificar_texto, valida que ese texto esté visible
            page.get_by_text(step.texto, exact=False).first.wait_for(timeout=10000)  # Espera hasta 10s a que el texto aparezca
        elif step.accion == "verificar_url_contiene":  # Si la acción es verificar_url_contiene, valida la URL actual
            assert step.texto in page.url, f"URL actual {page.url} no contiene {step.texto}"  # Falla si la URL no contiene el texto esperado
        elif step.accion == "volver":  # Si la acción es volver, regresa a la página anterior
            page.go_back(timeout=10000)  # Vuelve atrás en el historial, espera hasta 10s
        elif step.accion == "esperar_segundos":  # Si la acción es esperar_segundos, espera quieto
            page.wait_for_timeout(int(step.segundos * 1000))  # Espera los segundos pedidos, convertidos a milisegundos
        else:  # Si la acción no es ninguna de las conocidas, no se sabe qué hacer
            raise ValueError(f"Acción desconocida: {step.accion}")  # Lanza error con la acción desconocida


# ============================================================================
# Funciones de carga: leen flujos_negocio.json y lo convierten en objetos.
# ============================================================================
def load_flujos(path: str) -> List[FlujoNegocio]:  # Función load_flujos: lee el JSON de flujos
    """Lee el JSON de flujos y devuelve la lista de FlujoNegocio; si falla, devuelve lista vacía."""  # Docstring: explica la función
    try:  # Abre el bloque try: si el archivo no existe o el JSON está roto, se captura abajo
        with open(path, "r", encoding="utf-8") as file:  # Abre el archivo JSON en modo lectura UTF-8
            data = json.load(file)  # Parsea el JSON a una lista de diccionarios
    except Exception as error:  # Si no se pudo leer, entra aquí
        print(f"No se pudieron leer los flujos de {path}: {error}")  # Avisa el error exacto
        return []  # Devuelve lista vacía: no hay flujos que correr
    flujos: List[FlujoNegocio] = []  # Crea la lista vacía donde se guardan los flujos válidos
    for item in data if isinstance(data, list) else []:  # Recorre cada elemento, solo si el JSON es una lista
        pasos = [  # Convierte cada paso del JSON en un FlujoStep
            FlujoStep(  # Crea un paso con los datos del JSON
                accion=str(p.get("accion", "")),  # Pasa la acción como texto
                url=str(p.get("url", "")),  # Pasa la URL si viene, o "" si no viene
                texto=str(p.get("texto", "")),  # Pasa el texto si viene, o "" si no viene
                selector=str(p.get("selector", "")),  # Pasa el selector si viene, o "" si no viene
                segundos=float(p.get("segundos", 0) or 0),  # Pasa los segundos si vienen, o 0 si no vienen
            )  # Cierra la creación del FlujoStep
            for p in item.get("pasos", []) if isinstance(p, dict)  # Recorre los pasos del flujo, solo los dict válidos
        ]  # Cierra la lista de pasos convertidos
        flujos.append(FlujoNegocio(id=str(item.get("id", "")), nombre=str(item.get("nombre", "")), pasos=pasos))  # Agrega el flujo completo a la lista
    return flujos  # Devuelve la lista de flujos listos para ejecutar


def main() -> int:  # Función main: punto de entrada, arma todo y corre los flujos
    """Lee --flujos y --out, corre cada flujo en Chromium y guarda reporte-flujos.json."""  # Docstring: explica la función
    parser = argparse.ArgumentParser(description="Flujos de negocio — MARCA México (Playwright)")  # Crea el parser de argumentos
    parser.add_argument("--flujos", default="flujos_negocio.json", help="Archivo JSON con los flujos")  # Agrega --flujos con valor por defecto
    parser.add_argument("--out", default="reporte-flujos.json", help="Ruta del reporte JSON")  # Agrega --out con valor por defecto
    args = parser.parse_args()  # Parsea los argumentos de la terminal
    if sync_playwright is None:  # Si Playwright no está instalado, no se puede seguir
        print("Falta Playwright. En tu Mac corre: pip install playwright && playwright install chromium")  # Imprime cómo instalarlo
        return 2  # Devuelve 2: error de uso/entorno, distinto de 1 (flujos fallaron)
    flujos = load_flujos(args.flujos)  # Carga los flujos del archivo JSON
    print(f"Flujos cargados: {len(flujos)} de {args.flujos}")  # Imprime cuántos flujos se cargaron
    started = datetime.now(timezone.utc).isoformat()  # Guarda la hora de inicio en UTC
    results: List[Dict] = []  # Crea la lista vacía de resultados por flujo
    runner = FlujoRunner(headless=True)  # Crea el runner con Chromium sin ventana
    with sync_playwright() as playwright:  # Abre Playwright y lo cierra solo al salir del with
        browser = playwright.chromium.launch(headless=True)  # Lanza Chromium sin ventana
        for flujo in flujos:  # Recorre cada flujo, uno por uno
            page = browser.new_page()  # Abre una página nueva y limpia para ese flujo
            result = runner.run_flujo(page, flujo)  # Ejecuta el flujo en esa página
            page.close()  # Cierra la página para no contaminar el siguiente flujo
            results.append(result)  # Guarda el resultado del flujo en la lista
            status = "PASS" if result["passed"] else "FAIL"  # Elige PASS o FAIL según el resultado
            print(f"{status} - [{result['id']}] {result['nombre']} - {result['detail']} {result['error']}")  # Imprime el resultado en vivo
        browser.close()  # Cierra Chromium al terminar todos los flujos
    passed = sum(1 for r in results if r["passed"])  # Cuenta cuántos flujos pasaron
    data = {"target": "https://www.marca.com/mx/", "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(), "passed": passed, "failed": len(results) - passed, "total": len(results), "results": results}  # Construye el dict del reporte
    with open(args.out, "w", encoding="utf-8") as file:  # Abre el archivo de salida para escribir en UTF-8
        json.dump(data, file, ensure_ascii=False, indent=2)  # Escribe el reporte JSON con sangría de 2
    print(f"\nRESULTADO: {passed}/{len(results)} flujos pasaron. Reporte: {args.out}")  # Imprime el resumen final
    return 0 if passed == len(results) else 1  # Devuelve 0 si todo pasó, 1 si algún flujo falló


if __name__ == "__main__":  # Condición: solo corre main() si el archivo se ejecuta directo
    raise SystemExit(main())  # Llama a main() y sale con su código: 0 si todo pasa, 1 si algo falla
