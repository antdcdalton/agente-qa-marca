# Agente QA real — MARCA México

Target: https://www.marca.com/mx/
Fecha de corrida: 2026-12-02 21:43 PST (2026-12-03 05:43 UTC)
Resultado: **26/26 PASARON**

## Instalar y probar en tu Mac (en vivo)

No necesitas instalar nada extra. Python 3 ya viene en la Mac.

```bash
# 1. Clona el repo
git clone https://github.com/antdcdalton/agente-qa-marca.git
cd agente-qa-marca

# 2. Corre el agente (usa solo la librería estándar de Python)
python3 agente_qa_marca.py --out reporte.json
```

Vas a ver cada prueba en verde (PASS) o rojo (FAIL) y al final `26/26 pasaron`.
El resultado completo queda en `reporte.json`.

Si `python3` no responde, instálalo con:
```bash
brew install python
# o descárgalo de https://www.python.org/downloads/macos/
```

## Qué prueba (de verdad, contra el sitio en vivo)
- Portada: 200, 0.97s, 563,360 bytes, título "MARCA México - Diario deportivo líder en México"
- SEO / código: meta description, canonical, lang es-MX, viewport, charset UTF-8, H1, 60 imágenes y 0 sin alt
- Secciones (regresión): Fútbol, Liga MX, Motor, Otros deportes, Actualidad, Trending, Videos — todas 200
- Contenido: 109 artículos con fecha en portada, Liga MX y Selección presentes
- Artículo real: Liga MX 2026-12-03 abre 200 en 0.90s
- Feeds públicos: RSS de portada 200 y XML válido, robots.txt 200
- Carga ligera: 10 peticiones concurrentes a la portada, 10/10 en 200, p95 2.64s

## Hallazgos
- Fútbol: 11.62s — lenta, aunque pasa
- Videos: 6.15s — lenta, aunque pasa
- Liga MX: 3.35s
- Cookies: al pulsar "Rechazar" en el banner aparece el modal "Rechazo de cookies y suscripción" sin botón de cierre visible; bloquea la navegación y solo ofrece registrarse 5 días, pagar 14.99 €/año o aceptar. Verificado en navegador el 2026-12-02 21:42–21:43 PST.

## Qué NO es
No es una prueba de estrés agresiva contra producción. La carga ligera son solo 10 peticiones, como 10 personas abriendo la página al mismo tiempo. Un estrés de verdad (cientos/miles de usuarios) solo se hace contra un entorno de pruebas, con permiso del dueño del sitio.

## Archivos
- `agente_qa_marca.py` — el agente
- `reporte.json` — resultado completo de la corrida 26/26
- `prueba-app-marca.md` — prueba manual de la app nativa de MARCA en iPhone (6 pasos)
