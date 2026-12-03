# User Manual — QA Agent MARCA México

Version 2.0 — December 2, 2026
Repo: https://github.com/antdcdalton/agente-qa-marca
Author: Antonio Domínguez Cruz

## 1. What is this agent?

It is a Python test robot that really tests, against the live site, the MARCA México homepage (https://www.marca.com/mx/).

It is not a simulation. Every time you run it, it requests the real pages and measures what happens.

## 2. What does it test? (26 tests)

| Block | What it validates |
|---|---|
| Homepage (9 tests) | Returns 200, loads in under 5 s, title contains "MARCA México", title is not empty, meta description, canonical, language es-MX, viewport for mobile, charset UTF-8 |
| Sections (7 tests) | Fútbol, Liga MX, Motor, Otros deportes, Actualidad, Trending, and Videos return 200 |
| Content (3 tests) | At least 50 dated articles on the homepage, mentions Liga MX and Selección |
| Real article (1 test) | The first Liga MX article opens with 200 |
| Feeds (2 tests) | Homepage RSS returns 200 and valid XML, robots.txt returns 200 |
| Light load (2 tests) | 10 concurrent requests, 10/10 return 200, p95 under 5 s |
| Code / HTML (2 tests) | At least one H1, fewer than 20% of images without alt |

Reference run (Dec 2, 2026, 9:43 PM PST): **26/26 PASSED**.

## 3. What do you need? (requirements)

- A Mac (it also works on Windows and Linux).
- Python 3.9 or higher. Your Mac already has it. Check with: `python3 --version`
- Git. Your Mac already has it. Check with: `git --version`
- Internet, to request the real MARCA pages.
- Nothing else. No libraries to install: the agent uses only the Python standard library.

## 4. Install on your Mac (2 minutes)

Open Terminal on your Mac and paste these commands, one by one:

```bash
git clone https://github.com/antdcdalton/agente-qa-marca.git
cd agente-qa-marca
```

Done. There is no step 3.

If `git` does not respond, install it with the Xcode tools:
```bash
xcode-select --install
```

If `python3` does not respond, install it with:
```bash
brew install python
```
or download it from https://www.python.org/downloads/macos/

## 5. How to run it live

In the same Terminal, inside the `agente-qa-marca` folder:

```bash
python3 agente_qa_marca.py --out reporte.json
```

You will see each test on screen:

```
PASS - Portada responde 200 - HTTP 200 en 0.97s, 563360 bytes
PASS - Portada carga en menos de 5s - 0.97s
...
RESULTADO: 26/26 pasaron. Reporte: reporte.json
```

- **PASS**: the test passed.
- **FAIL**: the test failed. Read the detail after the dash.
- At the end, the total: `26/26 pasaron` or, if something failed, for example `25/26`.

### Options

| Command | What it does |
|---|---|
| `python3 agente_qa_marca.py` | Runs and saves to `reporte.json` (default) |
| `python3 agente_qa_marca.py --out my-report.json` | Runs and saves to the file you name |
| `python3 agente_qa_marca.py --help` | Shows the help for the options |

## 6. How to read the report (reporte.json)

The `reporte.json` file is created or overwritten on every run. Open it with any text editor. It looks like this:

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

- `passed` / `failed` / `total`: the summary.
- `results`: one entry per test, with its name, whether it passed, and the measured detail (time, HTTP code, article count, etc.).

## 7. How to interpret the findings

These are the real findings from the reference run. They are not agent bugs, they are site issues:

- **Fútbol slow (11.62 s) and Videos slow (6.15 s):** they return 200, but they take too long. For a client, report this as "slow, investigate".
- **Liga MX (3.35 s):** also slower than the rest, but it passes.
- **Cookies — critical finding:** when you press "Rechazar" (Reject) on the cookie banner, the modal "Rechazo de cookies y suscripción" appears with no visible close button. It blocks navigation and only offers to register for 5 days, pay €14.99/year, or accept. Verified in a browser on Dec 2, 2026, 9:42–9:43 PM PST. This is tested manually (see section 9), not with the automatic script.

## 8. What each class does (summary)

Read the full detail in `CLASES.md` (Spanish). Summary:

- **Config:** all limits in one place (times, minimums, URL).
- **HttpClient:** only requests pages over HTTP, never crashes the program if the network fails.
- **HtmlAnalyzer:** only reads HTML (title, articles, images).
- **TestReporter:** only saves results and writes `reporte.json`.
- **MarcaQAAgent:** orchestrates the 26 tests.
- **TestResult / HttpResponse:** named data, not confusing tuples.

Every line in `agente_qa_marca.py` has a `#` comment saying what that line does.

## 9. Manual test of the native MARCA app (iPhone, 6 steps, 5 minutes)

The native app cannot be tested automatically from a web page. It is tested by hand. Full detail in `prueba-app-marca.md` (Spanish).

1. Install the official MARCA app from the App Store and open it.
2. Homepage: does it load completely in a few seconds? Do the main stories show?
3. Open a Liga MX story: does it open, read completely, do the images load?
4. Cookie banner: press "Rechazar" (Reject). Does it let you keep browsing, or does the same no-close modal from the web appear?
5. Results: open live Results, look for Toluca vs Cruz Azul. Is the score up to date?
6. Offline: turn on airplane mode with a story already open. Can you still read it, or does it break?

Write down for each step: pass / fail / slow. That is your app report.

## 9b. Section to upload manual cases (the system turns them into automated tests)

Sometimes you need to add more cases without touching code. That is what `casos_manuales.json` is for.

1. Open `casos_manuales.json` on your Mac with any text editor.
2. Add a new case by copying this format (do not delete the existing ones unless you want to):

```json
{"id": "MAN-05", "nombre": "Sección Boxeo responde 200", "tipo": "status_200", "url": "https://www.marca.com/mx/boxeo.html"}
```

3. Types the system understands:

| Type | What it does | Extra fields |
|---|---|---|
| `status_200` | The URL must return 200 | none |
| `contiene_texto` | The page must contain that text | `"texto": "Toluca"` |
| `tiempo_max` | The page must load in under X seconds | `"segundos": 4` |

4. Run only your manual cases:

```bash
python3 agente_qa_marca.py --only manuales --casos casos_manuales.json --out reporte-manuales.json
```

5. Or run everything (26 automatic + your manual cases):

```bash
python3 agente_qa_marca.py --casos casos_manuales.json --out reporte.json
```

With the 4 example cases, the total goes from 26/26 to 30/30. If a case is incomplete or the type does not exist, the agent skips it, tells you, and keeps going with the rest; it does not break the whole run.

## 9c. Business flows: what a real user does inside the page

The HTTP agent (`agente_qa_marca.py`) only requests URLs and reads HTML. Business flows — pressing buttons, entering a module, opening an article, logging in, registering a user — need a real browser. That is what `flujos_negocio.py` (Playwright) is for.

Flows are also written in JSON, in `flujos_negocio.json`, without touching code. Actions it understands: `ir_a`, `click_texto`, `click_selector`, `escribir`, `verificar_texto`, `verificar_url_contiene`, `volver`, `esperar_segundos`.

Example flows included (read-only, safe in production):

- **FLUJO-01:** Home → Fútbol → first article
- **FLUJO-02:** Home → Últimas noticias → search for Toluca
- **FLUJO-03:** Home → Reject cookies → detects the blocking modal (the known bug)

To run them on your Mac:

```bash
pip install playwright
playwright install chromium
python3 flujos_negocio.py --flujos flujos_negocio.json --out reporte-flujos.json
```

Golden rule: read-only flows can run in production. Write flows — login, user registration, create, pay, delete — **never** in production with real data. They run against a test environment, with a test user, and the password via environment variables, never written in the file. The login/registration template is in `flujos_login_alta_ejemplo.md`.

## 10. Troubleshooting

| Problem | What to do |
|---|---|
| `python3: command not found` | Install Python with `brew install python` or from python.org |
| `git: command not found` | Run `xcode-select --install` in Terminal |
| `Permission denied` when cloning | Check the URL is `https://github.com/antdcdalton/agente-qa-marca.git` |
| Everything FAILs with status 0 | No internet, or MARCA is down. Open marca.com/mx in Safari to check |
| A section is slow but passes | That is the site, not the agent. Note it as a performance finding |
| `reporte.json` does not update | Check you are in the `agente-qa-marca` folder with `pwd` and `ls` |

## 11. Safety and limits

- The load is **light on purpose**: only 10 concurrent requests, like 10 people opening the page at once. It is not an aggressive stress test against production.
- A real stress test (hundreds or thousands of users) is only done against a test environment, with the site owner's permission.
- The agent does not log in, fill in forms, pay anything, or save passwords.

## 12. How do I adapt it to another site?

1. In `agente_qa_marca.py`, change `base_url` in the `Config` class.
2. Change the `SECTIONS` dictionary in `MarcaQAAgent` to that site's sections.
3. Adjust `min_articles` and the texts you look for (for example, "Liga MX" for that site's topic).
4. Run it again and check the report.

## 13. Repo files

- `agente_qa_marca.py` — the agent, commented line by line
- `README.md` — quick summary and how to run it on Mac
- `MANUAL_USUARIO_ES.md` — user manual in Spanish
- `USER_MANUAL_EN.md` — this manual (English)
- `CLASES.md` — what each class does, best practices (Spanish)
- `prueba-app-marca.md` — manual test of the native app (Spanish)
- `reporte.json` — result of the last run
- `LICENSE` — All rights reserved
