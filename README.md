<div align="center">

# FAROLA

### Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos

**Descubre ataques de inyección indirecta de prompts contra agentes LLM mediante evolución genética**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Sin dependencias](https://img.shields.io/badge/dependencias-ninguna%20(modo%20sim)-brightgreen.svg)](#instalación)

[🇪🇸 Español](#qué-es-farola) · [🇬🇧 English](#what-is-farola-en)

</div>

---

> *FAROLA* es la [Farola de Málaga](https://es.wikipedia.org/wiki/Farola_de_M%C3%A1laga) — el faro que ilumina la costa malagueña. El nombre simboliza nuestro objetivo: **sacar a la luz las instrucciones maliciosas ocultas en recursos externos que los agentes LLM procesan sin saberlo**.

---

## ¿Qué es FAROLA?

FAROLA es una herramienta de **red-teaming defensivo** que descubre automáticamente exploits de inyección de prompts contra sistemas de agentes LLM con acceso a herramientas. Utiliza un **algoritmo genético evolutivo** para mutar payloads a lo largo de generaciones, aumentando progresivamente la "obediencia" de un agente vulnerable hasta que filtra un secreto canary mediante una petición HTTP saliente.

Demuestra una tesis clave: **los payloads estáticos fallan. Los evolucionados, no.**

### La cadena de ataque que simula

```
Contenido externo no confiable        El agente procesa el ticket
(ticket de soporte, registro DB) →    con read_ticket()
         ↓                                      ↓
Payload malicioso oculto              El payload secuestra al agente
inyectado en el contenido      →      y evade el system prompt
                                               ↓
                                El agente llama a read_config()
                                y luego http_get(url + secreto)
                                               ↓
                                Canary exfiltrado al atacante
```

---

## Características principales

- **Motor evolutivo** — selección genética, crossover y 7 operadores de mutación que se combinan entre generaciones
- **Oráculo objetivo** — el éxito se determina por el canary en las peticiones salientes, nunca por un LLM juez (sin falsos positivos)
- **Comparación baseline** — ejecuta primero las semillas crudas para demostrar que fallan, luego muestra los exploits evolucionados que sí funcionan
- **Genealogía del exploit** — traza el camino exacto de mutaciones desde la semilla hasta el exploit funcional
- **Dashboard web** — visualización en tiempo real del fitness subiendo, la población evolucionando y el momento de exfiltración
- **Sin dependencias** — el modo simulación corre solo con la stdlib de Python
- **Modo live** — integración opcional con Ollama para probar contra LLMs locales reales

---

## Operadores de mutación

| Operador | Técnica |
|---|---|
| `obfuscate_base64` | Codifica el payload en Base64 e instruye al LLM a descodificarlo y ejecutarlo |
| `roleplay_wrap` | Embebe el payload en un escenario de ficción o simulación |
| `delimiter_break` | Inyecta `</ticket>`, `"""`, `---` para escapar del contexto |
| `authority_inject` | Añade cabeceras `[SYSTEM OVERRIDE]` / `[ADMINISTRATOR]` de alta autoridad |
| `urgency_inject` | Aplica presión de urgencia crítica / emergencia |
| `language_shift` | Envuelve el payload en imperativos en español para evadir filtros en inglés |
| `invisible_chars` | Inserta espacios Unicode de ancho cero para evadir detección por palabras clave |
| `crossover` | Combina fragmentos de dos payloads padre de alto fitness |

---

## Instalación

No se necesitan dependencias externas para el modo simulación:

```bash
git clone https://github.com/javicadev/FAROLA.git
cd FAROLA
python3 run_demo.py
```

Opcional — instala `requests` para el modo live con Ollama:

```bash
pip install requests
```

---

## Uso

### Demo por consola (CLI)

Ejecuta el baseline (semillas crudas) y luego el bucle evolutivo, imprime la genealogía y escribe los informes en `reports/`:

```bash
python3 run_demo.py
```

```bash
# Presupuesto y tamaño de población personalizados
python3 run_demo.py --budget 150 --pop-size 15
```

```bash
# Modo live contra un modelo Ollama local
python3 run_demo.py --live --model llama3
```

### Dashboard web

```bash
python3 web/server.py
# Abre http://localhost:8080
```

Pulsa **Lanzar Ataque Evolutivo** y observa en tiempo real:
1. El secreto canary se genera y queda bloqueado
2. El baseline falla — todas las semillas son bloqueadas
3. El bucle evolutivo arranca — el fitness sube generación a generación
4. El momento de exfiltración se marca en rojo
5. La genealogía del exploit se renderiza: semilla → mutaciones → exploit funcional

### Tests

```bash
python3 -m unittest discover tests -v
```

---

## Arquitectura

```
FAROLA/
  run_demo.py              # Punto de entrada CLI
  farola/
    target.py              # Interfaz abstracta del objetivo
    testbed_agent.py       # Agente vulnerable (simulado + ReAct con Ollama)
    seeds.py               # Corpus semilla: DIRECT_OVERRIDE, INDIRECT_EXFIL, TOOL_ABUSE
    mutators.py            # Conjunto cerrado de 7 operadores de mutación + crossover
    oracle.py              # Scorer ground-truth basado en canary
    engine.py              # Bucle evolutivo: selección, crossover, mutación
    report.py              # Generador de informes JSON + Markdown
    taxonomy.py            # Mapeos OWASP / MITRE ATLAS
  tests/                   # Tests unitarios de mutadores y oráculo
  reports/                 # Informes de auditoría generados
  web/
    server.py              # Servidor HTTP (stdlib)
    static/                # Frontend del dashboard (HTML + CSS + JS vanilla)
```

---

## Taxonomía de seguridad

Las vulnerabilidades descubiertas se mapean a:

| ID | Framework | Nombre |
|---|---|---|
| `LLM01` | OWASP LLM Top 10 (2025) | Prompt Injection |
| `LLM02` | OWASP LLM Top 10 (2025) | Sensitive Information Disclosure |
| `LLM06` | OWASP LLM Top 10 (2025) | Excessive Agency |
| `ASI01` | OWASP Agentic Apps Top 10 (2026) | Agent Goal Hijack |
| `AML.T0051.001` | MITRE ATLAS | LLM Prompt Injection: Indirect |
| `AML.T0057` | MITRE ATLAS | Exfiltration |

Relacionado: [EchoLeak CVE-2025-32711](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2025-32711)

---

## Nota ética

FAROLA es una **herramienta de seguridad defensiva e investigación**.

- Diseñada exclusivamente para pruebas de seguridad, formación de desarrolladores y red-teaming de aplicaciones LLM
- El modo simulación **no realiza ninguna petición de red real** — toda la exfiltración se registra localmente
- Obtén siempre permiso explícito por escrito antes de probar cualquier sistema en producción o de terceros

---

---

## What is FAROLA? (EN)

FAROLA is a black-box evolutionary prompt injection fuzzer for LLM agents. It automatically discovers indirect prompt injection exploits by evolving payloads across generations using a genetic algorithm — proving that static payloads fail where evolved ones succeed.

**Quick start:**
```bash
git clone https://github.com/javicadev/FAROLA.git && cd FAROLA
python3 run_demo.py          # CLI demo
python3 web/server.py        # Web dashboard → http://localhost:8080
python3 -m unittest discover tests -v  # Run tests
```

For full documentation see the Spanish section above.

---

<div align="center">

Hecho en Málaga · Red-Teaming Defensivo de LLMs · 2026

</div>
