# Prueba con la aplicación — MARCA

## Lo que ya está probado (web, real)
- https://www.marca.com/mx/ — 26/26 pasaron el 2 dic 2026, 21:43 PST.
- Portada 200 en 0.97s, 7 secciones en 200, 109 artículos, RSS y robots.txt en 200, carga ligera 10/10 con p95 2.64s.
- Hallazgo principal: al pulsar "Rechazar" en el banner de cookies aparece el modal "Rechazo de cookies y suscripción" sin botón de cierre visible; bloquea la navegación y solo ofrece registrarse 5 días, pagar 14.99 €/año o aceptar.

## La aplicación nativa de MARCA — qué es y qué no se puede hacer desde el Space
La app nativa de MARCA existe para iOS y Android (noticias, directos, resultados y alertas). La edición impresa es otra app distinta en Google Play ("Marca Edición Impresa", actualizada 28 oct 2025) — no confundirla con la app de noticias.

Una app nativa **no** se puede probar automáticamente desde una página web. Necesita:
1. Instalarse en el teléfono.
2. Automatizarse en el dispositivo con Appium (o probarse a mano).

Por eso la prueba automática del Space cubre la web de MARCA, y la app se prueba con esta lista a mano.

## Prueba a mano en tu iPhone — 6 pasos, 5 minutos
1. Instala la app oficial de MARCA desde App Store y ábrela.
2. Portada: ¿carga completa en pocos segundos? ¿Se ven las notas principales?
3. Abre una nota de Liga MX: ¿abre, se lee completa, las imágenes cargan?
4. Banner de cookies: pulsa "Rechazar". ¿Te deja seguir navegando o te sale el mismo modal sin cierre que en la web?
5. Resultados: abre Resultados en directo, busca Toluca vs Cruz Azul. ¿El marcador está actualizado?
6. Sin conexión: activa modo avión con una nota ya abierta. ¿Se sigue leyendo o se rompe?

Anota qué pasó en cada paso: pasa / falla / lento. Eso es el reporte de la app.

## Para automatizar la app después (cuando toque)
Con Appium en tu compu o en un servicio de devices: instalar la app, abrir portada, abrir nota, rechazar cookies y verificar que la navegación no se bloquee. Eso ya es un proyecto aparte, no corre dentro de este Space.
