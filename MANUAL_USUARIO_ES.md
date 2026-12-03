# Manual de usuario — Agente QA MARCA México

Versión 2.0 — 2 de diciembre de 2026
Repo: https://github.com/antdcdalton/agente-qa-marca
Autor: Antonio Domínguez Cruz

## 1. ¿Qué es este agente?

Es un robot de pruebas en Python que prueba de verdad, contra el sitio en vivo, la portada de MARCA México (https://www.marca.com/mx/).

No es una simulación. Cada vez que lo corres, pide las páginas reales y mide lo que pasa.

## 2. ¿Qué prueba? (26 pruebas)

| Bloque | Qué valida |
|---|---|
| Portada (9 pruebas) | Responde 200, carga en menos de 5 s, título con "MARCA México", título no vacío, meta description, canonical, idioma es-MX, viewport para móvil, charset UTF-8 |
| Secciones (7 pruebas) | Fútbol, Liga MX, Motor, Otros deportes, Actualidad, Trending y Videos responden 200 |
| Contenido (3 pruebas) | Al menos 50 artículos con fecha en portada, menciona Liga MX y Selección |
| Artículo real (1 prueba) | El primer artículo de Liga MX abre en 200 |
| Feeds (2 pruebas) | RSS de portada es 200 y XML válido, robots.txt es 200 |
| Carga ligera (2 pruebas) | 10 peticiones a la vez, 10/10 en 200, p95 menor a 5 s |
| Código / HTML (2 pruebas) | Hay al menos un H1, menos del 20% de imágenes sin alt |

Resultado de referencia (2 dic 2026, 21:43 PST): **26/26 PASARON**.

## 3. ¿Qué necesitas? (requisitos)

- Una Mac (también funciona en Windows y Linux).
- Python 3.9 o superior. La Mac ya lo trae. Compruébalo con: `python3 --version`
- Git. La Mac ya lo trae. Compruébalo con: `git --version`
- Internet, para pedir las páginas reales de MARCA.
- Nada más. No hay que instalar librerías: el agente usa solo la librería estándar de Python.

## 4. Instalación en tu Mac (2 minutos)

Abre Terminal en tu Mac y pega estos comandos, uno por uno:

```bash
git clone https://github.com/antdcdalton/agente-qa-marca.git
cd agente-qa-marca
```

Listo. No hay paso 3 de instalación.

Si `git` no responde, instálalo con las herramientas de Xcode:
```bash
xcode-select --install
```

Si `python3` no responde, instálalo con:
```bash
brew install python
```
o descárgalo de https://www.python.org/downloads/macos/

## 5. Cómo correrlo en vivo

En la misma Terminal, dentro de la carpeta `agente-qa-marca`:

```bash
python3 agente_qa_marca.py --out reporte.json
```

Vas a ver cada prueba en pantalla:

```
PASS - Portada responde 200 - HTTP 200 en 0.97s, 563360 bytes
PASS - Portada carga en menos de 5s - 0.97s
...
RESULTADO: 26/26 pasaron. Reporte: reporte.json
```

- **PASS** en verde (en tu cabeza): la prueba pasó.
- **FAIL**: la prueba falló. Lee el detalle que viene después del guion.
- Al final, el número total: `26/26 pasaron` o, si algo falló, por ejemplo `25/26`.

### Opciones

| Comando | Qué hace |
|---|---|
| `python3 agente_qa_marca.py` | Corre y guarda en `reporte.json` (valor por defecto) |
| `python3 agente_qa_marca.py --out mi-reporte.json` | Corre y guarda en el archivo que tú digas |
| `python3 agente_qa_marca.py --help` | Muestra la ayuda de las opciones |

## 6. Cómo leer el reporte (reporte.json)

El archivo `reporte.json` se crea o se sobrescribe en cada corrida. Ábrelo con cualquier editor de texto. Tiene esta forma:

```json
{
  "target": "https://www.marca.com/mx/",
  "started_utc": "2026-12-03T05:43:32Z",
  "finished_utc": "2026-12-03T05:44:05Z",
  "passed": 26,
  "failed": 0,
  "total": 26,
  "results": [
    { "name": "Portada responde 200", "passed": true, "detail": "HTTP 200 en 0.97s" }
  ]
}
```

- `passed` / `failed` / `total`: el resumen.
- `results`: una entrada por prueba, con su nombre, si pasó y el detalle medido (tiempo, código HTTP, cantidad de artículos, etc.).

## 7. Cómo interpretar los hallazgos

Estos son los hallazgos reales de la corrida de referencia. No son errores del agente, son del sitio:

- **Fútbol lenta (11.62 s) y Videos lenta (6.15 s):** pasan el 200, pero tardan mucho. Si esto fuera para un cliente, se reporta como "lento, investigar".
- **Liga MX (3.35 s):** también más lenta que el resto, pero pasa.
- **Cookies — hallazgo crítico:** al pulsar "Rechazar" en el banner de cookies aparece el modal "Rechazo de cookies y suscripción" sin botón de cierre visible. Bloquea la navegación y solo ofrece registrarse 5 días, pagar 14.99 €/año o aceptar. Verificado en navegador el 2 dic 2026, 21:42–21:43 PST. Esto se prueba a mano (ver sección 9), no con el script automático.

## 8. Qué hace cada clase (resumen)

Lee el detalle completo en `CLASES.md`. Resumen:

- **Config:** todos los límites en un solo lugar (tiempos, mínimos, URL).
- **HttpClient:** solo pide páginas por HTTP, nunca rompe el programa si falla la red.
- **HtmlAnalyzer:** solo lee el HTML (título, artículos, imágenes).
- **TestReporter:** solo guarda resultados y escribe `reporte.json`.
- **MarcaQAAgent:** orquesta las 26 pruebas.
- **TestResult / HttpResponse:** datos con nombre, no tuplas confusas.

Cada línea de `agente_qa_marca.py` tiene un comentario `#` que dice qué hace esa línea.

## 9. Prueba manual de la app nativa de MARCA (iPhone, 6 pasos, 5 minutos)

La app nativa no se puede probar automáticamente desde una página web. Se prueba a mano. Detalle completo en `prueba-app-marca.md`.

1. Instala la app oficial de MARCA desde App Store y ábrela.
2. Portada: ¿carga completa en pocos segundos? ¿Se ven las notas principales?
3. Abre una nota de Liga MX: ¿abre, se lee completa, las imágenes cargan?
4. Banner de cookies: pulsa "Rechazar". ¿Te deja seguir navegando o te sale el mismo modal sin cierre que en la web?
5. Resultados: abre Resultados en directo, busca Toluca vs Cruz Azul. ¿El marcador está actualizado?
6. Sin conexión: activa modo avión con una nota ya abierta. ¿Se sigue leyendo o se rompe?

Anota en cada paso: pasa / falla / lento. Eso es tu reporte de la app.

## 9b. Apartado para subir casos a mano (el sistema los vuelve automatizados)

A veces hay que agregar más casos sin tocar código. Para eso está `casos_manuales.json`.

1. Abre `casos_manuales.json` en tu Mac con cualquier editor de texto.
2. Agrega un caso nuevo copiando este formato (no borres los que ya están si no quieres):

```json
{"id": "MAN-05", "nombre": "Sección Boxeo responde 200", "tipo": "status_200", "url": "https://www.marca.com/mx/boxeo.html"}
```

3. Tipos que entiende el sistema:

| Tipo | Qué hace | Campos extra |
|---|---|---|
| `status_200` | La URL debe responder 200 | ninguno |
| `contiene_texto` | La página debe contener ese texto | `"texto": "Toluca"` |
| `tiempo_max` | La página debe cargar en menos de X segundos | `"segundos": 4` |

Ejemplo de los 3 tipos:

```json
[
  {"id": "MAN-01", "nombre": "Boxeo responde 200", "tipo": "status_200", "url": "https://www.marca.com/mx/boxeo.html"},
  {"id": "MAN-02", "nombre": "Últimas noticias menciona Toluca", "tipo": "contiene_texto", "url": "https://www.marca.com/mx/ultimas-noticias.html", "texto": "Toluca"},
  {"id": "MAN-03", "nombre": "Portada en menos de 4s", "tipo": "tiempo_max", "url": "https://www.marca.com/mx/", "segundos": 4}
]
```

4. Corre solo tus casos manuales:

```bash
python3 agente_qa_marca.py --only manuales --casos casos_manuales.json --out reporte-manuales.json
```

5. O corre todo (26 automáticos + tus manuales):

```bash
python3 agente_qa_marca.py --casos casos_manuales.json --out reporte.json
```

Con los 4 casos de ejemplo, el total pasa de 26/26 a 30/30. Si un caso está incompleto o el tipo no existe, el agente lo salta, te avisa y sigue con los demás, no rompe toda la corrida.

## 9c. Flujos de negocio: lo que hace un usuario dentro de la página

El agente HTTP (`agente_qa_marca.py`) solo pide URLs y lee el HTML. Los flujos de negocio —apretar botones, entrar a un módulo, abrir un artículo, hacer login, dar de alta un usuario— necesitan un navegador de verdad. Para eso está `flujos_negocio.py` (Playwright).

Los flujos también se escriben en JSON, en `flujos_negocio.json`, sin tocar código. Acciones que entiende: `ir_a`, `click_texto`, `click_selector`, `escribir`, `verificar_texto`, `verificar_url_contiene`, `volver`, `esperar_segundos`.

Flujos de ejemplo ya incluidos (solo lectura, seguros en producción):

- **FLUJO-01:** Portada → Fútbol → primer artículo
- **FLUJO-02:** Portada → Últimas noticias → busca Toluca
- **FLUJO-03:** Portada → Rechazar cookies → detecta el modal que bloquea (el bug conocido)

Para correrlos en tu Mac:

```bash
pip install playwright
playwright install chromium
python3 flujos_negocio.py --flujos flujos_negocio.json --out reporte-flujos.json
```

Regla de oro: los flujos de lectura sí se corren en producción. Los de escritura —login, alta de usuarios, crear, pagar, borrar— **nunca** en producción con datos reales. Van contra un entorno de pruebas, con usuario de pruebas, y la clave por variables de entorno, nunca escrita en el archivo. La plantilla de login y alta está en `flujos_login_alta_ejemplo.md`.

## 10. Solución de problemas

| Problema | Qué hacer |
|---|---|
| `python3: command not found` | Instala Python con `brew install python` o desde python.org |
| `git: command not found` | Corre `xcode-select --install` en Terminal |
| `Permission denied` al clonar | Revisa que la URL sea `https://github.com/antdcdalton/agente-qa-marca.git` |
| Todo sale FAIL con status 0 | No hay internet, o MARCA está caído. Abre marca.com/mx en Safari para comprobar |
| Una sección tarda mucho pero pasa | Es el sitio, no el agente. Anótalo como hallazgo de rendimiento |
| `reporte.json` no se actualiza | Revisa que estés en la carpeta `agente-qa-marca` con `pwd` y `ls` |

## 11. Seguridad y límites

- La carga es **ligera a propósito**: solo 10 peticiones a la vez, como 10 personas abriendo la página. No es una prueba de estrés agresiva contra producción.
- Un estrés de verdad (cientos o miles de usuarios) solo se hace contra un entorno de pruebas, con permiso del dueño del sitio.
- El agente no inicia sesión, no llena formularios, no paga nada y no guarda contraseñas.

## 12. ¿Cómo lo adapto a otro sitio?

1. En `agente_qa_marca.py`, cambia `base_url` en la clase `Config`.
2. Cambia el diccionario `SECTIONS` de `MarcaQAAgent` por las secciones de ese sitio.
3. Ajusta `min_articles` y los textos que buscas (por ejemplo, "Liga MX" por el tema de ese sitio).
4. Corre de nuevo y revisa el reporte.

## 13. Archivos del repo

- `agente_qa_marca.py` — el agente, comentado línea por línea
- `README.md` — resumen rápido y cómo correrlo en Mac
- `MANUAL_USUARIO_ES.md` — este manual (español)
- `USER_MANUAL_EN.md` — manual en inglés
- `CLASES.md` — qué hace cada clase, mejores prácticas
- `prueba-app-marca.md` — prueba manual de la app nativa
- `reporte.json` — resultado de la última corrida
- `LICENSE` — Todos los derechos reservados
