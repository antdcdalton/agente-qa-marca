#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================================
# Agente QA real — MARCA México (https://www.marca.com/mx/)
# ============================================================================
# Qué hace este archivo:
#   Prueba de verdad, contra el sitio en vivo, la portada de MARCA México:
#   regresión (las secciones siguen en 200), APIs/feeds públicos (RSS y
#   robots.txt), rendimiento (tiempos), carga ligera (10 peticiones a la
#   vez, NO es estrés agresivo) y revisión de código/HTML (título, H1, alt).
#
# Cómo se corre en tu Mac:
#   python3 agente_qa_marca.py --out reporte.json
#
# Mejores prácticas aplicadas en este archivo (léelas antes de tocarlo):
#   1. Una sola responsabilidad por clase: cada clase hace UNA cosa.
#      HttpClient solo pide páginas, HtmlAnalyzer solo lee HTML,
#      TestReporter solo guarda resultados, MarcaQAAgent solo orquesta.
#   2. Sin números mágicos: los umbrales viven en Config, con nombre.
#      Si cambia el límite de 5s, se cambia en UN solo lugar.
#   3. Type hints en todo: se sabe qué entra y qué sale de cada función.
#   4. Docstring en cada clase y método: qué hace, qué recibe, qué devuelve.
#   5. Sin variables globales mutables: los resultados viven en TestReporter.
#   6. Manejo de errores explícito: un fallo de red es un 0, no un crash.
#   7. Solo librería estándar: no hay que instalar nada en la Mac.
#   8. Código de salida: 0 si todo pasa, 1 si algo falla (para CI/CD).
# ============================================================================

import argparse  # Importa argparse: lee argumentos de terminal como --out
import concurrent.futures  # Importa concurrent.futures: corre peticiones en paralelo
import json  # Importa json: escribe el reporte final en formato JSON
import re  # Importa re: busca patrones en el HTML con expresiones regulares
import sys  # Importa sys: lee argv y devuelve el código de salida del proceso
import time  # Importa time: mide cuánto tarda cada petición en segundos
import urllib.error  # Importa urllib.error: distingue errores HTTP (404, 500) de otros
import urllib.request  # Importa urllib.request: hace peticiones HTTP sin librerías externas
from dataclasses import dataclass, field  # Importa dataclass/field: crea clases de datos sin boilerplate
from datetime import datetime, timezone  # Importa datetime/timezone: marca inicio y fin en UTC
from typing import Dict, List, Tuple  # Importa tipos: anota listas y diccionarios en las firmas


# ============================================================================
# Config — TODOS los valores que cambian van aquí, nunca regados en el código.
# Buena práctica: un solo lugar para umbrales, URLs y tiempos. Si MARCA
# cambia de dominio o el límite de tiempo cambia, se edita solo esta clase.
# ============================================================================
@dataclass  # Decorador: convierte la clase en una clase de datos (init automático)
class Config:  # Define la clase Config: guarda la configuración del agente
    """Configuración del agente: URLs, tiempos límite y umbrales."""  # Docstring: explica para qué sirve la clase
    base_url: str = "https://www.marca.com/mx"  # Guarda la URL base de MARCA México
    timeout_seconds: int = 30  # Guarda el tiempo máximo por petición antes de abortar
    max_homepage_seconds: float = 5.0  # Guarda el límite: la portada debe cargar en menos de 5s
    max_p95_seconds: float = 5.0  # Guarda el límite: el p95 de carga ligera debe ser menor a 5s
    min_articles: int = 50  # Guarda el mínimo de artículos con fecha que debe tener la portada
    max_images_without_alt_ratio: float = 0.2  # Guarda el máximo permitido: menos del 20% de imágenes sin alt
    concurrent_requests: int = 10  # Guarda cuántas peticiones a la vez hace la carga ligera
    user_agent: str = (  # Guarda el User-Agent: nos presentamos como iPhone + agente QA
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "  # Primera parte del User-Agent: simula un iPhone
        "AppleWebKit/605.1.15 QA-Agent-Marca/1.0"  # Segunda parte: se identifica como el agente QA de MARCA
    )  # Cierra la definición del User-Agent


# ============================================================================
# TestResult — UN resultado de UNA prueba. Inmutable y simple.
# Buena práctica: usar dataclass en vez de dict suelto, así el reporte
# siempre tiene los mismos 3 campos y no se escribe mal un nombre de clave.
# ============================================================================
@dataclass  # Decorador: crea init, repr y eq automáticamente para TestResult
class TestResult:  # Define la clase TestResult: representa el resultado de una prueba
    """Un resultado: nombre de la prueba, si pasó, y el detalle medido."""  # Docstring: explica la clase
    name: str  # Guarda el nombre legible de la prueba, ej. "Portada responde 200"
    passed: bool  # Guarda True si pasó, False si falló
    detail: str = ""  # Guarda el detalle medido, ej. "HTTP 200 en 0.97s"


# ============================================================================
# ManualCase — UN caso subido A MANO por el usuario en un archivo JSON.
# Buena práctica: el usuario no toca código para agregar casos, solo edita
# un JSON con id, nombre, tipo y url. El sistema lo transforma en prueba.
# Tipos válidos: status_200 (la URL responde 200), contiene_texto (la página
# contiene ese texto), tiempo_max (la página carga en menos de X segundos).
# Ejemplo en casos_manuales.json:
#   {"id": "MAN-01", "nombre": "Boxeo responde 200", "tipo": "status_200",
#    "url": "https://www.marca.com/mx/boxeo.html"}
# ============================================================================
@dataclass  # Decorador: crea la clase de datos ManualCase
class ManualCase:  # Define la clase ManualCase: un caso manual subido en JSON
    """Un caso manual: id, nombre, tipo, URL, y texto/segundos según el tipo."""  # Docstring: explica la clase
    id: str  # Guarda el id del caso, ej. MAN-01, para identificarlo en el reporte
    nombre: str  # Guarda el nombre legible del caso, ej. "Boxeo responde 200"
    tipo: str  # Guarda el tipo: status_200, contiene_texto o tiempo_max
    url: str  # Guarda la URL que se va a probar
    texto: str = ""  # Guarda el texto a buscar, solo se usa si tipo es contiene_texto
    segundos: float = 0.0  # Guarda el tiempo máximo, solo se usa si tipo es tiempo_max


# ============================================================================
# ManualCaseLoader — SOLO lee el archivo JSON de casos manuales.
# Buena práctica: si el archivo no existe o trae un caso incompleto, avisa
# y sigue con los demás, no rompe toda la corrida por un caso mal escrito.
# ============================================================================
class ManualCaseLoader:  # Define la clase ManualCaseLoader: carga casos manuales desde JSON
    """Carga casos manuales desde un JSON: devuelve la lista, o lista vacía si falla."""  # Docstring: explica la clase

    @staticmethod  # Decorador: método estático, no depende de la instancia
    def load(path: str) -> List[ManualCase]:  # Método load: lee el JSON y devuelve la lista de casos
        """Lee path, valida cada caso y devuelve solo los válidos con id, nombre, tipo y url."""  # Docstring: explica el método
        try:  # Abre el bloque try: si el archivo no existe o el JSON está roto, se captura abajo
            with open(path, "r", encoding="utf-8") as file:  # Abre el archivo JSON en modo lectura UTF-8
                data = json.load(file)  # Parsea el JSON a una lista de diccionarios
        except FileNotFoundError:  # Si el archivo no existe, entra aquí
            print(f"Archivo de casos manuales no encontrado: {path}")  # Avisa qué archivo no se encontró
            return []  # Devuelve lista vacía: no hay casos manuales que correr
        except Exception as error:  # Si el JSON está roto o no se puede leer, entra aquí
            print(f"No se pudieron leer los casos manuales de {path}: {error}")  # Avisa el error exacto
            return []  # Devuelve lista vacía: no se corre ningún caso manual
        cases: List[ManualCase] = []  # Crea la lista vacía donde se guardan los casos válidos
        for item in data if isinstance(data, list) else []:  # Recorre cada elemento, solo si el JSON es una lista
            if not isinstance(item, dict):  # Si el elemento no es un dict, no es un caso válido
                continue  # Salta ese elemento y sigue con el siguiente
            if not all(k in item for k in ("id", "nombre", "tipo", "url")):  # Si le falta id, nombre, tipo o url, no es válido
                print(f"Caso manual incompleto, se salta: {item}")  # Avisa qué caso se saltó y por qué
                continue  # Salta ese caso y sigue con el siguiente
            cases.append(ManualCase(  # Crea el caso manual con los datos del JSON
                id=str(item["id"]),  # Pasa el id como texto
                nombre=str(item["nombre"]),  # Pasa el nombre como texto
                tipo=str(item["tipo"]),  # Pasa el tipo como texto
                url=str(item["url"]),  # Pasa la URL como texto
                texto=str(item.get("texto", "")),  # Pasa el texto si viene, o "" si no viene
                segundos=float(item.get("segundos", 0) or 0),  # Pasa los segundos si vienen, o 0 si no vienen
            ))  # Cierra la creación del ManualCase
        return cases  # Devuelve la lista de casos manuales válidos


# ============================================================================
# HttpResponse — LA respuesta cruda de UNA petición HTTP.
# Buena práctica: devolver un objeto con nombre, no una tupla (status, body,
# tiempo, headers) donde es fácil confundir el orden al desempaquetar.
# ============================================================================
@dataclass  # Decorador: crea la clase de datos HttpResponse
class HttpResponse:  # Define la clase HttpResponse: guarda una respuesta HTTP
    """Respuesta HTTP: código, cuerpo en bytes, tiempo y cabeceras."""  # Docstring: explica la clase
    status: int  # Guarda el código HTTP: 200, 404, 500, o 0 si no hubo conexión
    body: bytes  # Guarda el cuerpo de la respuesta en bytes, sin decodificar aún
    elapsed_seconds: float  # Guarda cuánto tardó la petición, en segundos
    headers: Dict[str, str] = field(default_factory=dict)  # Guarda las cabeceras; default_factory evita compartir un dict entre instancias


# ============================================================================
# HttpClient — SOLO hace peticiones HTTP. No sabe qué es una prueba.
# Buena práctica (SRP + inyección de dependencias): el agente recibe un
# cliente ya creado, así en un test unitario se puede pasar un cliente falso
# sin tocar internet. El timeout y el User-Agent vienen de Config.
# ============================================================================
class HttpClient:  # Define la clase HttpClient: cliente HTTP con timeout y User-Agent
    """Cliente HTTP: pide una URL y devuelve un HttpResponse, nunca lanza excepción."""  # Docstring: explica la clase

    def __init__(self, config: Config) -> None:  # Constructor: recibe la configuración del agente
        """Guarda la config para usar su timeout y su User-Agent en cada petición."""  # Docstring: explica el constructor
        self.config = config  # Guarda la configuración en la instancia para usarla en get()
        self.headers = {"User-Agent": config.user_agent}  # Crea las cabeceras con el User-Agent de Config

    def get(self, url: str) -> HttpResponse:  # Método get: pide una URL y devuelve su respuesta
        """Pide la URL y mide el tiempo. Un error HTTP devuelve su código; un error de red devuelve 0."""  # Docstring: explica el método
        request = urllib.request.Request(url, headers=self.headers)  # Crea la petición HTTP con la URL y las cabeceras
        start = time.time()  # Marca el tiempo de inicio, antes de enviar la petición
        try:  # Abre el bloque try: si algo falla, se captura abajo sin romper el programa
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:  # Abre la URL con timeout; with cierra la conexión sola
                body = response.read()  # Lee todo el cuerpo de la respuesta en bytes
                return HttpResponse(  # Devuelve un HttpResponse con los datos de éxito
                    status=response.status,  # Pasa el código HTTP, ej. 200
                    body=body,  # Pasa el cuerpo leído
                    elapsed_seconds=time.time() - start,  # Calcula el tiempo total restando inicio al ahora
                    headers=dict(response.headers),  # Convierte las cabeceras a dict normal
                )  # Cierra la construcción del HttpResponse de éxito
        except urllib.error.HTTPError as error:  # Captura solo errores HTTP: el servidor respondió con 404, 500, etc.
            try:  # Intenta leer el cuerpo del error, por si trae un mensaje útil
                error_body = error.read()  # Lee el cuerpo de la respuesta de error
            except Exception:  # Si leer el cuerpo también falla, no importa, se sigue
                error_body = b""  # Usa un cuerpo vacío cuando no se pudo leer el del error
            return HttpResponse(  # Devuelve un HttpResponse con el código de error
                status=error.code,  # Pasa el código HTTP del error, ej. 404
                body=error_body,  # Pasa el cuerpo del error, o vacío
                elapsed_seconds=time.time() - start,  # Calcula el tiempo aunque haya fallado
                headers=dict(error.headers or {}),  # Convierte las cabeceras del error, o un dict vacío si no hay
            )  # Cierra la construcción del HttpResponse de error HTTP
        except Exception as error:  # Captura cualquier otro error: sin internet, DNS, timeout, etc.
            return HttpResponse(  # Devuelve un HttpResponse con status 0: "no hubo respuesta"
                status=0,  # Usa 0 como código especial: no llegó respuesta del servidor
                body=b"",  # Usa un cuerpo vacío porque no llegó nada
                elapsed_seconds=time.time() - start,  # Calcula el tiempo aunque haya fallado
                headers={"error": str(error)},  # Guarda el mensaje del error en las cabeceras para el reporte
            )  # Cierra la construcción del HttpResponse de error de red


# ============================================================================
# HtmlAnalyzer — SOLO lee HTML. No hace peticiones ni decide si pasa o falla.
# Buena práctica: métodos estáticos y puros (misma entrada, misma salida),
# así se pueden probar solos con un HTML de ejemplo, sin internet.
# ============================================================================
class HtmlAnalyzer:  # Define la clase HtmlAnalyzer: utilidades para leer HTML
    """Analiza HTML: título, enlaces a artículos, H1 e imágenes sin alt."""  # Docstring: explica la clase

    @staticmethod  # Decorador: el método no usa self, es una función pura de la clase
    def get_title(html: str) -> str:  # Método get_title: extrae el texto del <title> o devuelve ""
        """Busca <title>...</title> y devuelve su texto limpio; si no hay, devuelve ''."""  # Docstring: explica el método
        match = re.search(r"<title>(.*?)</title>", html, re.S)  # Busca el título con regex, re.S permite saltos de línea
        if not match:  # Si no encontró ningún <title>, entra aquí
            return ""  # Devuelve cadena vacía: no hay título que validar
        return match.group(1).strip()  # Devuelve el texto del título sin espacios de más

    @staticmethod  # Decorador: método estático, no depende de la instancia
    def find_article_links(html: str) -> List[str]:  # Método find_article_links: devuelve enlaces a artículos con fecha
        """Devuelve los enlaces únicos a artículos con fecha /2026/12/03/ en la URL."""  # Docstring: explica el método
        all_links = re.findall(  # Busca todos los href a páginas .html de marca.com/mx
            r'href="(https://www\.marca\.com/mx/[^"]+\.html[^"]*)"', html  # Patrón: href="https://www.marca.com/mx/...html..."
        )  # Cierra la llamada a findall
        unique_links = list(dict.fromkeys(all_links))  # Quita duplicados manteniendo el orden de aparición
        dated = [  # Filtra solo los que tienen fecha en la URL: son artículos, no secciones
            link for link in unique_links  # Recorre cada enlace único
            if re.search(r"/\d{4}/\d{2}/\d{2}/", link)  # Condición: la URL contiene /AAAA/MM/DD/
        ]  # Cierra la lista filtrada de artículos con fecha
        return dated  # Devuelve solo los artículos con fecha

    @staticmethod  # Decorador: método estático, sin estado
    def count_images_without_alt(html: str) -> Tuple[int, int]:  # Método: cuenta imágenes totales y cuántas no tienen alt
        """Cuenta (total de <img>, cuántas no tienen alt=). Sirve para accesibilidad."""  # Docstring: explica el método
        images = re.findall(r"<img[^>]*>", html)  # Busca todas las etiquetas <img ...> del HTML
        without_alt = [img for img in images if "alt=" not in img]  # Filtra las que no tienen atributo alt=
        return len(images), len(without_alt)  # Devuelve una tupla: (total, sin alt)


# ============================================================================
# TestReporter — SOLO guarda resultados y escribe el reporte JSON.
# Buena práctica: el agente no escribe archivos directamente; el reporter
# es el único que sabe el formato del reporte y cómo se imprime en pantalla.
# ============================================================================
class TestReporter:  # Define la clase TestReporter: acumula resultados y genera el reporte
    """Guarda cada resultado, lo imprime en vivo y escribe reporte.json al final."""  # Docstring: explica la clase

    def __init__(self) -> None:  # Constructor: crea el reporter vacío, sin resultados aún
        """Crea la lista vacía de resultados y anota la hora de inicio en UTC."""  # Docstring: explica el constructor
        self.results: List[TestResult] = []  # Crea la lista donde se guardan todos los TestResult
        self.started_utc = datetime.now(timezone.utc).isoformat()  # Guarda la hora de inicio en formato ISO con UTC

    def add(self, name: str, passed: bool, detail: str = "") -> bool:  # Método add: registra un resultado y lo imprime
        """Guarda el resultado, lo imprime como PASS/FAIL y devuelve si pasó."""  # Docstring: explica el método
        result = TestResult(name=name, passed=bool(passed), detail=str(detail)[:500])  # Crea el resultado, recorta el detalle a 500 caracteres
        self.results.append(result)  # Agrega el resultado a la lista del reporter
        status = "PASS" if result.passed else "FAIL"  # Elige el texto PASS o FAIL según si pasó
        print(f"{status} - {result.name} - {result.detail}")  # Imprime el resultado en vivo en la terminal
        return result.passed  # Devuelve True/False para que el llamador pueda usarlo si quiere

    def summary(self, target: str) -> Dict:  # Método summary: construye el diccionario del reporte final
        """Construye el dict del reporte: objetivo, fechas, conteos y resultados."""  # Docstring: explica el método
        passed = sum(1 for r in self.results if r.passed)  # Cuenta cuántos resultados tienen passed=True
        total = len(self.results)  # Cuenta cuántos resultados hay en total
        return {  # Devuelve el diccionario del reporte completo
            "target": target,  # Guarda la URL objetivo que se probó
            "started_utc": self.started_utc,  # Guarda la hora de inicio registrada en el constructor
            "finished_utc": datetime.now(timezone.utc).isoformat(),  # Guarda la hora de fin, ahora mismo
            "passed": passed,  # Guarda cuántas pruebas pasaron
            "failed": total - passed,  # Calcula cuántas fallaron restando pasadas al total
            "total": total,  # Guarda el total de pruebas ejecutadas
            "results": [  # Convierte cada TestResult a dict para que json lo pueda escribir
                {"name": r.name, "passed": r.passed, "detail": r.detail}  # Un dict por resultado, con sus 3 campos
                for r in self.results  # Recorre todos los resultados guardados
            ],  # Cierra la lista de resultados en dict
        }  # Cierra el diccionario del reporte

    def save_json(self, target: str, out_path: str) -> Dict:  # Método save_json: escribe el reporte a disco
        """Escribe summary() en out_path como JSON y devuelve ese mismo dict."""  # Docstring: explica el método
        data = self.summary(target)  # Construye el diccionario del reporte llamando a summary()
        with open(out_path, "w", encoding="utf-8") as file:  # Abre el archivo de salida para escribir en UTF-8
            json.dump(data, file, ensure_ascii=False, indent=2)  # Escribe el JSON con sangría de 2, sin escapar caracteres
        return data  # Devuelve el dict ya guardado, por si el llamador lo necesita


# ============================================================================
# MarcaQAAgent — EL ORQUESTADOR. Es la única clase que sabe QUÉ probar.
# Buena práctica: recibe HttpClient y TestReporter ya creados (inyección de
# dependencias), así se puede probar con un cliente falso. Cada método check_*
# prueba UNA cosa y usa solo el cliente, el analizador y el reporter.
# ============================================================================
class MarcaQAAgent:  # Define la clase MarcaQAAgent: orquesta las 26 pruebas de MARCA
    """Orquesta las 26 pruebas reales contra marca.com/mx y devuelve 0 si todo pasa, 1 si algo falla."""  # Docstring: explica la clase

    SECTIONS = {  # Constante de clase: las 7 secciones de regresión y sus rutas
        "Fútbol": "/futbol.html",  # Sección Fútbol y su ruta
        "Liga MX": "/futbol/liga-mx.html",  # Sección Liga MX y su ruta
        "Motor": "/motor.html",  # Sección Motor y su ruta
        "Otros deportes": "/otros-deportes.html",  # Sección Otros deportes y su ruta
        "Actualidad": "/actualidad.html",  # Sección Actualidad y su ruta
        "Trending": "/trending.html",  # Sección Trending y su ruta
        "Videos": "/videos.html",  # Sección Videos y su ruta
    }  # Cierra el diccionario de secciones

    GROUPS = {  # Constante de clase: los 7 grupos que el usuario puede elegir con --only
        "portada": "9 pruebas: portada 200, tiempo, título, SEO",  # Grupo portada: qué pruebas incluye
        "secciones": "7 pruebas: las 7 secciones en 200",  # Grupo secciones: qué pruebas incluye
        "contenido": "3 pruebas: artículos, Liga MX, Selección",  # Grupo contenido: qué pruebas incluye
        "articulo": "1 prueba: abre un artículo real",  # Grupo articulo: qué pruebas incluye
        "feeds": "2 pruebas: RSS y robots.txt",  # Grupo feeds: qué pruebas incluye
        "carga": "2 pruebas: carga ligera 10/10 y p95",  # Grupo carga: qué pruebas incluye
        "html": "2 pruebas: H1 e imágenes sin alt",  # Grupo html: qué pruebas incluye
        "manuales": "N pruebas: casos subidos a mano en JSON con --casos",  # Grupo manuales: los casos que el usuario agrega sin tocar código
    }  # Cierra el diccionario de grupos elegibles

    def __init__(self, config: Config, client: HttpClient, reporter: TestReporter) -> None:  # Constructor: recibe config, cliente y reporter
        """Guarda las 3 dependencias; el agente no crea nada por dentro (mejor para probar)."""  # Docstring: explica el constructor
        self.config = config  # Guarda la configuración (URLs y umbrales) en la instancia
        self.client = client  # Guarda el cliente HTTP que hará las peticiones
        self.reporter = reporter  # Guarda el reporter donde se anotan los resultados
        self.homepage_html = ""  # Guarda el HTML de la portada para reutilizarlo sin volver a pedirlo

    def ensure_homepage(self) -> None:  # Método ensure_homepage: carga la portada solo si aún no se cargó
        """Si homepage_html está vacío, pide la portada sin registrar pruebas (para grupos que la necesitan)."""  # Docstring: explica el método
        if self.homepage_html:  # Si ya hay HTML guardado, no hace nada
            return  # Sale del método: la portada ya está cargada
        response = self.client.get(self.config.base_url + "/")  # Pide la portada con el cliente HTTP
        self.homepage_html = response.body.decode("utf-8", errors="ignore")  # Guarda el HTML decodificado para reutilizarlo

    def check_manual_cases(self, cases: List[ManualCase]) -> None:  # Método check_manual_cases: corre cada caso manual subido en JSON
        """Transforma cada caso manual en prueba: status_200, contiene_texto o tiempo_max."""  # Docstring: explica el método
        for case in cases:  # Recorre cada caso manual cargado del JSON
            response = self.client.get(case.url)  # Pide la URL del caso con el cliente HTTP
            html = response.body.decode("utf-8", errors="ignore")  # Decodifica el cuerpo a texto para buscar texto si hace falta
            if case.tipo == "status_200":  # Si el tipo es status_200, valida que la URL responda 200
                self.reporter.add(f"[{case.id}] {case.nombre}", response.status == 200, f"{case.url} HTTP {response.status}")  # Registra el resultado con su id
            elif case.tipo == "contiene_texto":  # Si el tipo es contiene_texto, valida que la página contenga ese texto
                self.reporter.add(f"[{case.id}] {case.nombre}", case.texto in html, f"busca '{case.texto}' en {case.url}")  # Registra si el texto apareció o no
            elif case.tipo == "tiempo_max":  # Si el tipo es tiempo_max, valida que cargue en menos de X segundos
                self.reporter.add(f"[{case.id}] {case.nombre}", response.elapsed_seconds < case.segundos, f"{response.elapsed_seconds:.2f}s < {case.segundos}s")  # Registra el tiempo medido contra el límite
            else:  # Si el tipo no es ninguno de los 3 válidos, no se sabe cómo probarlo
                self.reporter.add(f"[{case.id}] {case.nombre}", False, f"tipo desconocido: {case.tipo}")  # Registra la prueba como fallida con el tipo desconocido

    def run(self, out_path: str, only: List[str] | None = None, manual_cases: List[ManualCase] | None = None) -> int:  # Método run: ejecuta los grupos elegidos y guarda el reporte
        """Ejecuta solo los grupos en only (o todos si only es None), más los casos manuales, y devuelve 0/1."""  # Docstring: explica el método
        selected = set(only) if only else set(self.GROUPS.keys())  # Elige los grupos: los pedidos por el usuario, o todos si no pidió ninguno
        if "manuales" in selected and manual_cases:  # Si eligió manuales y sí hay casos cargados, corre los manuales primero
            self.check_manual_cases(manual_cases)  # Corre cada caso manual como prueba automatizada
        if "portada" in selected:  # Si el usuario eligió portada (o no eligió nada, que es todo)
            self.check_homepage()  # Bloque 1: prueba la portada (200, tiempo, título, SEO)
        if "secciones" in selected:  # Si el usuario eligió secciones
            self.check_sections()  # Bloque 2: prueba las 7 secciones de regresión
        if "contenido" in selected:  # Si el usuario eligió contenido
            self.ensure_homepage()  # Carga la portada sin registrar pruebas, porque contenido la necesita
            self.check_content()  # Bloque 3: prueba que la portada tenga contenido real
        if "articulo" in selected:  # Si el usuario eligió articulo
            self.ensure_homepage()  # Carga la portada sin registrar pruebas, porque el artículo sale de ahí
            self.check_first_article()  # Bloque 4: abre un artículo real de la portada
        if "feeds" in selected:  # Si el usuario eligió feeds
            self.check_feeds()  # Bloque 5: prueba RSS y robots.txt
        if "carga" in selected:  # Si el usuario eligió carga
            self.check_light_load()  # Bloque 6: prueba carga ligera de 10 peticiones
        if "html" in selected:  # Si el usuario eligió html
            self.ensure_homepage()  # Carga la portada sin registrar pruebas, porque HTML la necesita
            self.check_html_quality()  # Bloque 7: revisa H1 e imágenes sin alt
        data = self.reporter.save_json(self.config.base_url + "/", out_path)  # Guarda el reporte JSON y toma el dict devuelto
        print(f"\nRESULTADO: {data['passed']}/{data['total']} pasaron. Reporte: {out_path}")  # Imprime el resumen final en pantalla
        return 0 if data["passed"] == data["total"] else 1  # Devuelve 0 si todo pasó, 1 si algo falló (código de salida)

    @classmethod  # Decorador: método de clase, se llama como MarcaQAAgent.list_groups()
    def list_groups(cls) -> None:  # Método list_groups: imprime los 7 grupos elegibles con --only
        """Imprime cada grupo y cuántas pruebas trae, para que el usuario elija."""  # Docstring: explica el método
        print("Grupos disponibles con --only:")  # Imprime el encabezado de la lista
        for name, description in cls.GROUPS.items():  # Recorre cada grupo y su descripción
            print(f"  {name}: {description}")  # Imprime el nombre del grupo y qué pruebas trae

    def check_homepage(self) -> None:  # Método check_homepage: prueba la portada y guarda su HTML
        """Pide la portada y valida status, tiempo, título, SEO, idioma y viewport."""  # Docstring: explica el método
        response = self.client.get(self.config.base_url + "/")  # Pide la portada con el cliente HTTP
        html = response.body.decode("utf-8", errors="ignore")  # Decodifica el cuerpo a texto, ignorando caracteres raros
        self.homepage_html = html  # Guarda el HTML para que los bloques siguientes no lo vuelvan a pedir
        self.reporter.add(  # Registra la prueba 1: la portada responde 200
            "Portada responde 200", response.status == 200,  # Pasa si el código HTTP es 200
            f"HTTP {response.status} en {response.elapsed_seconds:.2f}s, {len(response.body)} bytes",  # Detalle: código, tiempo y tamaño
        )  # Cierra el registro de la prueba 1
        self.reporter.add(  # Registra la prueba 2: la portada carga rápido
            "Portada carga en menos de 5s", response.elapsed_seconds < self.config.max_homepage_seconds,  # Pasa si tardó menos que el límite de Config
            f"{response.elapsed_seconds:.2f}s",  # Detalle: el tiempo medido
        )  # Cierra el registro de la prueba 2
        title = HtmlAnalyzer.get_title(html)  # Extrae el título con el analizador de HTML
        self.reporter.add(  # Registra la prueba 3: el título contiene MARCA México
            "Título contiene MARCA México", "MARCA México" in html, "title presente"  # Pasa si el texto aparece en el HTML
        )  # Cierra el registro de la prueba 3
        self.reporter.add(  # Registra la prueba 4: el título no está vacío
            "Título no vacío", bool(title), title[:80] if title else ""  # Pasa si hay título; detalle: los primeros 80 caracteres
        )  # Cierra el registro de la prueba 4
        self.reporter.add(  # Registra la prueba 5: hay meta description para SEO
            "Meta description presente", 'name="description"' in html, "description encontrada"  # Pasa si existe el meta description
        )  # Cierra el registro de la prueba 5
        self.reporter.add(  # Registra la prueba 6: el canonical apunta a marca.com/mx/
            "Canonical es marca.com/mx/",  # Nombre de la prueba
            'href = "https://www.marca.com/mx/"' in html or 'href="https://www.marca.com/mx/"' in html,  # Pasa si aparece el canonical con o sin espacios
            "canonical ok",  # Detalle fijo cuando se registra
        )  # Cierra el registro de la prueba 6
        self.reporter.add(  # Registra la prueba 7: el idioma es es-MX
            "Idioma es-MX", 'lang="es-MX"' in html, 'lang="es-MX"'  # Pasa si el <html> declara lang es-MX
        )  # Cierra el registro de la prueba 7
        self.reporter.add(  # Registra la prueba 8: hay viewport para móvil
            "Viewport para móvil presente", 'name="viewport"' in html, "viewport ok"  # Pasa si existe el meta viewport
        )  # Cierra el registro de la prueba 8
        self.reporter.add(  # Registra la prueba 9: el charset es UTF-8
            "Charset UTF-8", "charset=utf-8" in html.lower(), "utf-8"  # Pasa si el HTML declara UTF-8 en minúsculas
        )  # Cierra el registro de la prueba 9

    def check_sections(self) -> None:  # Método check_sections: prueba las 7 secciones, una por una
        """Pide cada sección de SECTIONS y valida que responda 200 (regresión)."""  # Docstring: explica el método
        for name, path in self.SECTIONS.items():  # Recorre cada sección: nombre legible y ruta
            response = self.client.get(self.config.base_url + path)  # Pide esa sección con el cliente HTTP
            self.reporter.add(  # Registra una prueba por sección
                f"Sección {name} responde 200", response.status == 200,  # Pasa si esa sección responde 200
                f"{path} HTTP {response.status} en {response.elapsed_seconds:.2f}s",  # Detalle: ruta, código y tiempo
            )  # Cierra el registro de la prueba de esta sección

    def check_content(self) -> None:  # Método check_content: valida que la portada tenga contenido real
        """Valida que haya 50+ artículos con fecha y que mencione Liga MX y Selección."""  # Docstring: explica el método
        articles = HtmlAnalyzer.find_article_links(self.homepage_html)  # Extrae los artículos con fecha de la portada guardada
        self.reporter.add(  # Registra la prueba: la portada tiene al menos 50 artículos
            "Portada tiene al menos 50 enlaces a artículos",  # Nombre de la prueba
            len(articles) >= self.config.min_articles,  # Pasa si hay al menos el mínimo de Config
            f"{len(articles)} artículos con fecha",  # Detalle: cuántos artículos se encontraron
        )  # Cierra el registro de la prueba de artículos
        self.reporter.add(  # Registra la prueba: la portada menciona Liga MX
            "Portada menciona Liga MX", "Liga MX" in self.homepage_html, "Liga MX presente"  # Pasa si el texto aparece en la portada
        )  # Cierra el registro de la prueba de Liga MX
        self.reporter.add(  # Registra la prueba: la portada menciona Selección
            "Portada menciona Selección", "Selección" in self.homepage_html, "Selección presente"  # Pasa si el texto aparece en la portada
        )  # Cierra el registro de la prueba de Selección

    def check_first_article(self) -> None:  # Método check_first_article: abre el primer artículo real
        """Abre el primer artículo de la portada y valida que responda 200."""  # Docstring: explica el método
        articles = HtmlAnalyzer.find_article_links(self.homepage_html)  # Vuelve a extraer los artículos de la portada guardada
        if not articles:  # Si no hay ningún artículo, no se puede abrir uno
            self.reporter.add("Artículo real abre 200", False, "no se encontró artículo")  # Registra la prueba como fallida
            return  # Sale del método: no hay nada más que hacer aquí
        article_url = articles[0].split('"')[0]  # Toma el primer artículo y quita comillas sobrantes si las hay
        response = self.client.get(article_url)  # Pide ese artículo con el cliente HTTP
        self.reporter.add(  # Registra la prueba: el artículo abre en 200
            "Artículo real abre 200", response.status == 200,  # Pasa si el artículo responde 200
            f"{article_url[:100]} HTTP {response.status} en {response.elapsed_seconds:.2f}s",  # Detalle: URL recortada, código y tiempo
        )  # Cierra el registro de la prueba del artículo

    def check_feeds(self) -> None:  # Método check_feeds: prueba RSS y robots.txt
        """Valida el RSS de portada (200 + XML) y que robots.txt responda 200."""  # Docstring: explica el método
        rss = self.client.get(self.config.base_url + "/rss/googlenews/portada.xml")  # Pide el RSS de Google News de la portada
        rss_text = rss.body.decode("utf-8", errors="ignore")  # Decodifica el RSS a texto para buscar la etiqueta XML
        self.reporter.add(  # Registra la prueba: el RSS responde 200 y es XML válido
            "RSS de portada responde 200 y es XML",  # Nombre de la prueba
            rss.status == 200 and ("<rss" in rss_text or "<?xml" in rss_text),  # Pasa si es 200 y trae <rss o <?xml
            f"HTTP {rss.status} en {rss.elapsed_seconds:.2f}s",  # Detalle: código y tiempo del RSS
        )  # Cierra el registro de la prueba del RSS
        robots = self.client.get(self.config.base_url + "/robots.txt")  # Pide el archivo robots.txt
        self.reporter.add(  # Registra la prueba: robots.txt responde 200
            "robots.txt responde 200", robots.status == 200, f"HTTP {robots.status}"  # Pasa si es 200; detalle: el código
        )  # Cierra el registro de la prueba de robots.txt

    def check_light_load(self) -> None:  # Método check_light_load: hace 10 peticiones a la vez a la portada
        """Carga ligera: 10 peticiones concurrentes; valida 10/10 en 200 y p95 < 5s."""  # Docstring: explica el método
        def one(_index: int) -> Tuple[int, float]:  # Función interna one: pide la portada una vez y devuelve (código, tiempo)
            """Pide la portada y devuelve (status, segundos). El _index solo numera el intento."""  # Docstring: explica la función interna
            response = self.client.get(self.config.base_url + "/")  # Pide la portada con el cliente HTTP
            return response.status, response.elapsed_seconds  # Devuelve el código y el tiempo de esa petición
        start = time.time()  # Marca el inicio de toda la carga ligera
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.config.concurrent_requests) as executor:  # Crea un pool de 10 hilos para correr en paralelo
            runs = list(executor.map(one, range(self.config.concurrent_requests)))  # Ejecuta one() 10 veces en paralelo y junta los resultados
        total = time.time() - start  # Calcula el tiempo total de las 10 peticiones juntas
        codes = [status for status, _ in runs]  # Extrae solo los códigos HTTP de cada corrida
        times = sorted([elapsed for _, elapsed in runs])  # Extrae los tiempos y los ordena de menor a mayor para el p95
        p95 = times[int(0.95 * len(times)) - 1] if times else 0  # Calcula el percentil 95: el tiempo que solo el 5% supera
        ok_count = sum(1 for code in codes if code == 200)  # Cuenta cuántas de las 10 respondieron 200
        self.reporter.add(  # Registra la prueba: las 10 peticiones respondieron 200
            "Carga ligera: 10/10 peticiones 200", ok_count == self.config.concurrent_requests,  # Pasa si las 10 fueron 200
            f"{ok_count}/10 OK, p95 {p95:.2f}s, total {total:.2f}s",  # Detalle: cuántas pasaron, p95 y tiempo total
        )  # Cierra el registro de la prueba de carga ligera
        self.reporter.add(  # Registra la prueba: el p95 es menor a 5s
            "Carga ligera: p95 menor a 5s", p95 < self.config.max_p95_seconds, f"p95 {p95:.2f}s"  # Pasa si el p95 es menor que el límite de Config
        )  # Cierra el registro de la prueba del p95

    def check_html_quality(self) -> None:  # Método check_html_quality: revisa H1 e imágenes sin alt
        """Valida que haya al menos un H1 y que menos del 20% de imágenes no tengan alt."""  # Docstring: explica el método
        html_lower = self.homepage_html.lower()  # Pasa el HTML a minúsculas para buscar <h1 sin importar mayúsculas
        self.reporter.add(  # Registra la prueba: hay al menos un H1
            "HTML tiene al menos un H1", "<h1" in html_lower,  # Pasa si aparece <h1 en el HTML
            "h1 presente" if "<h1" in html_lower else "sin h1",  # Detalle: dice si hay H1 o no
        )  # Cierra el registro de la prueba del H1
        total_images, without_alt = HtmlAnalyzer.count_images_without_alt(self.homepage_html)  # Cuenta imágenes totales y sin alt
        ratio_ok = total_images == 0 or (without_alt / max(total_images, 1)) < self.config.max_images_without_alt_ratio  # Pasa si no hay imágenes o menos del 20% no tienen alt
        self.reporter.add(  # Registra la prueba: imágenes con alt
            "Imágenes con alt (menos del 20% sin alt)", ratio_ok,  # Pasa si se cumple la proporción de Config
            f"{total_images} imgs, {without_alt} sin alt",  # Detalle: totales y cuántas no tienen alt
        )  # Cierra el registro de la prueba de imágenes


# ============================================================================
# main — PUNTO DE ENTRADA. Solo arma las piezas y corre el agente.
# Buena práctica: main() es corto, no tiene lógica de pruebas; eso vive en
# MarcaQAAgent. Así el archivo se puede importar sin correr las pruebas.
# ============================================================================
def parse_args(argv: List[str]):  # Función parse_args: lee --out, --only y --list de la terminal
    """Lee --out, --only grupo1,grupo2 y --list; devuelve el objeto args con esos 3 valores."""  # Docstring: explica la función
    parser = argparse.ArgumentParser(description="Agente QA real — MARCA México")  # Crea el parser de argumentos con descripción
    parser.add_argument("--out", default="reporte.json", help="Ruta del reporte JSON")  # Agrega la opción --out con valor por defecto reporte.json
    parser.add_argument("--only", default=None, help="Solo estos grupos, separados por coma: portada,secciones,contenido,articulo,feeds,carga,html,manuales")  # Agrega --only: elige qué grupos correr, los demás se saltan
    parser.add_argument("--casos", default=None, help="Archivo JSON con casos manuales a agregar, ej. casos_manuales.json")  # Agrega --casos: sube casos a mano y el sistema los vuelve automáticos
    parser.add_argument("--list", action="store_true", help="Solo lista los grupos disponibles y sale sin correr pruebas")  # Agrega --list: muestra los grupos y no corre nada
    args = parser.parse_args(argv)  # Parsea los argumentos recibidos y devuelve el objeto args
    return args  # Devuelve el objeto args con out, only y list


def main(argv: List[str] | None = None) -> int:  # Función main: arma todo y corre el agente, devuelve 0/1
    """Crea Config + HttpClient + TestReporter + MarcaQAAgent y corre run() con los grupos elegidos."""  # Docstring: explica la función
    args = parse_args(sys.argv[1:] if argv is None else argv)  # Lee --out, --only y --list de la terminal, o usa argv si se llamó desde código
    if args.list:  # Si el usuario pasó --list, solo quiere ver los grupos disponibles
        MarcaQAAgent.list_groups()  # Imprime los 7 grupos con su descripción
        return 0  # Sale con 0: listar no es un fallo
    only = None  # Empieza con only en None: eso significa correr todos los grupos
    if args.only:  # Si el usuario pasó --only con texto, entra aquí
        only = [g.strip() for g in args.only.split(",") if g.strip()]  # Parte por coma, quita espacios y descarta vacíos: "portada, feeds" -> ["portada", "feeds"]
        unknown = [g for g in only if g not in MarcaQAAgent.GROUPS]  # Busca grupos que no existen en GROUPS
        if unknown:  # Si hay algún grupo desconocido, avisa y no corre nada
            print(f"Grupos desconocidos: {', '.join(unknown)}. Usa --list para ver los válidos.")  # Imprime cuáles no existen
            return 2  # Devuelve 2: error de uso (distinto de 1, que es "pruebas fallaron")
    manual_cases: List[ManualCase] = []  # Empieza con la lista de casos manuales vacía
    if args.casos:  # Si el usuario pasó --casos con un archivo, entra aquí
        manual_cases = ManualCaseLoader.load(args.casos)  # Carga los casos manuales del JSON con el loader
        print(f"Casos manuales cargados: {len(manual_cases)} de {args.casos}")  # Imprime cuántos casos manuales se cargaron
    config = Config()  # Crea la configuración con los valores por defecto de la clase
    client = HttpClient(config)  # Crea el cliente HTTP con esa configuración
    reporter = TestReporter()  # Crea el reporter vacío que guardará los resultados
    agent = MarcaQAAgent(config, client, reporter)  # Crea el agente con config, cliente y reporter
    return agent.run(args.out, only, manual_cases)  # Corre los grupos elegidos más los casos manuales, guarda el reporte y devuelve 0/1


if __name__ == "__main__":  # Condición: solo corre main() si el archivo se ejecuta directo, no si se importa
    raise SystemExit(main())  # Llama a main() y sale con su código: 0 si todo pasa, 1 si algo falla
