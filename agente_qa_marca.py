#!/usr/bin/env python3
"""
Agente QA real — MARCA México (https://www.marca.com/mx/)
Regresión + APIs públicas + rendimiento + carga ligera + revisión de código/HTML.
Solo stdlib. Carga ligera a propósito: 10 peticiones concurrentes a la portada,
no es una prueba de estrés agresiva contra producción.
Uso: python3 agente_qa_marca.py [--out reporte.json]
"""
import concurrent.futures
import json
import re
import statistics
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

BASE = "https://www.marca.com/mx"
HEADERS = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 QA-Agent-Marca/1.0"}

results = []

def check(name, passed, detail=""):
    results.append({"name": name, "passed": bool(passed), "detail": str(detail)[:500]})
    print(f"{'PASS' if passed else 'FAIL'} - {name} - {detail}")
    return passed

def get(url, timeout=30):
    req = urllib.request.Request(url, headers=HEADERS)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, body, time.time() - t0, dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body, time.time() - t0, dict(e.headers or {})
    except Exception as e:
        return 0, b"", time.time() - t0, {"error": str(e)}

def main():
    out_path = "reporte.json"
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]

    started = datetime.now(timezone.utc).isoformat()

    # 1. Portada
    status, body, elapsed, headers = get(BASE + "/")
    html = body.decode("utf-8", errors="ignore")
    check("Portada responde 200", status == 200, f"HTTP {status} en {elapsed:.2f}s, {len(body)} bytes")
    check("Portada carga en menos de 5s", elapsed < 5, f"{elapsed:.2f}s")
    check("Título contiene MARCA México", "MARCA México" in html, "title presente")
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    check("Título no vacío", bool(m and m.group(1).strip()), m.group(1).strip()[:80] if m else "")
    check("Meta description presente", 'name="description"' in html, "description encontrada")
    check("Canonical es marca.com/mx/", 'href = "https://www.marca.com/mx/"' in html or 'href="https://www.marca.com/mx/"' in html, "canonical ok")
    check("Idioma es-MX", 'lang="es-MX"' in html, 'lang="es-MX"')
    check("Viewport para móvil presente", 'name="viewport"' in html, "viewport ok")
    check("Charset UTF-8", "charset=utf-8" in html.lower(), "utf-8")

    # 2. Secciones principales (regresión)
    sections = {
        "Fútbol": "/futbol.html",
        "Liga MX": "/futbol/liga-mx.html",
        "Motor": "/motor.html",
        "Otros deportes": "/otros-deportes.html",
        "Actualidad": "/actualidad.html",
        "Trending": "/trending.html",
        "Videos": "/videos.html",
    }
    for name, path in sections.items():
        s, b, t, _ = get(BASE + path)
        check(f"Sección {name} responde 200", s == 200, f"{path} HTTP {s} en {t:.2f}s")

    # 3. Contenido real en portada
    articles = list(dict.fromkeys(re.findall(r'href="(https://www\.marca\.com/mx/[^"]+\.html[^"]*)"', html)))
    # filtrar solo artículos con fecha / contenido, no secciones
    article_pages = [a for a in articles if re.search(r"/\d{4}/\d{2}/\d{2}/", a)]
    check("Portada tiene al menos 50 enlaces a artículos", len(article_pages) >= 50, f"{len(article_pages)} artículos con fecha")
    check("Portada menciona Liga MX", "Liga MX" in html, "Liga MX presente")
    check("Portada menciona Selección", "Selección" in html, "Selección presente")

    # 4. Un artículo real abre
    if article_pages:
        art_url = article_pages[0].split('"')[0]
        s, b, t, _ = get(art_url)
        check("Artículo real abre 200", s == 200, f"{art_url[:100]} HTTP {s} en {t:.2f}s")
    else:
        check("Artículo real abre 200", False, "no se encontró artículo")

    # 5. APIs / feeds públicos
    s, b, t, _ = get(BASE + "/rss/googlenews/portada.xml")
    txt = b.decode("utf-8", errors="ignore")
    check("RSS de portada responde 200 y es XML", s == 200 and ("<rss" in txt or "<?xml" in txt), f"HTTP {s} en {t:.2f}s")
    s, b, t, _ = get(BASE + "/robots.txt")
    check("robots.txt responde 200", s == 200, f"HTTP {s}")

    # 6. Carga ligera (10 concurrentes, no estrés agresivo)
    def one(i):
        s2, _, t2, _ = get(BASE + "/")
        return s2, t2
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        runs = list(ex.map(one, range(10)))
    total = time.time() - t0
    codes = [r[0] for r in runs]
    times = sorted([r[1] for r in runs])
    p95 = times[int(0.95 * len(times)) - 1] if times else 0
    ok = sum(1 for c in codes if c == 200)
    check("Carga ligera: 10/10 peticiones 200", ok == 10, f"{ok}/10 OK, p95 {p95:.2f}s, total {total:.2f}s")
    check("Carga ligera: p95 menor a 5s", p95 < 5, f"p95 {p95:.2f}s")

    # 7. Revisión de código / HTML básica
    check("HTML tiene al menos un H1", "<h1" in html.lower(), "h1 presente" if "<h1" in html.lower() else "sin h1")
    imgs = re.findall(r"<img[^>]*>", html)
    imgs_no_alt = [i for i in imgs if "alt=" not in i]
    check("Imágenes con alt (menos del 20% sin alt)", len(imgs) == 0 or len(imgs_no_alt) / max(len(imgs), 1) < 0.2, f"{len(imgs)} imgs, {len(imgs_no_alt)} sin alt")

    passed = sum(1 for r in results if r["passed"])
    total_n = len(results)
    summary = {
        "target": BASE + "/",
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "passed": passed,
        "failed": total_n - passed,
        "total": total_n,
        "results": results,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nRESULTADO: {passed}/{total_n} pasaron. Reporte: {out_path}")
    return 0 if passed == total_n else 1

if __name__ == "__main__":
    raise SystemExit(main())
