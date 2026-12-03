# Qué hace cada clase — Agente QA MARCA (mejores prácticas)

## 1. Config
Guarda TODOS los valores que cambian: URL base, timeout 30s, límite portada 5s, límite p95 5s, mínimo 50 artículos, máximo 20% imágenes sin alt, 10 peticiones concurrentes, User-Agent.
Buena práctica: sin números mágicos regados. Cambias un límite en un solo lugar.

## 2. TestResult
Un resultado: nombre, pasó/no pasó, detalle.
Buena práctica: dataclass en vez de dict suelto, siempre tiene los mismos 3 campos.

## 3. HttpResponse
Una respuesta HTTP: status, body en bytes, tiempo, headers.
Buena práctica: devolver un objeto con nombre, no una tupla donde se confunde el orden.

## 4. HttpClient
SOLO hace peticiones HTTP. No sabe qué es una prueba.
Buena práctica: una sola responsabilidad + inyección de dependencias. El agente recibe el cliente ya creado, así se puede probar con un cliente falso sin internet. Nunca lanza excepción: error HTTP devuelve su código, error de red devuelve 0.

## 5. HtmlAnalyzer
SOLO lee HTML: título, enlaces a artículos con fecha, imágenes sin alt.
Buena práctica: métodos estáticos y puros, se prueban solos con un HTML de ejemplo.

## 6. TestReporter
SOLO guarda resultados y escribe reporte.json.
Buena práctica: el agente no escribe archivos directo, el reporter es el único que sabe el formato.

## 7. MarcaQAAgent
EL ORQUESTADOR. Es la única clase que sabe QUÉ probar.
Métodos: check_homepage, check_sections, check_content, check_first_article, check_feeds, check_light_load, check_html_quality, run.
Buena práctica: recibe Config + HttpClient + TestReporter ya creados, no los crea por dentro.

## 8. main / parse_args
Punto de entrada. Solo arma las piezas y corre el agente.
Buena práctica: main() es corto, la lógica vive en las clases. El archivo se puede importar sin correr pruebas. Código de salida: 0 si todo pasa, 1 si algo falla, para CI/CD.

## Cada línea comentada
En `agente_qa_marca.py` cada línea de código tiene un comentario `#` que dice qué hace esa línea, y cada clase y método tiene un docstring que dice qué hace, qué recibe y qué devuelve.
