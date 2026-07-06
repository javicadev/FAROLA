<div align="center">

# FAROLA

### Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos

**Black-box evolutionary fuzzer for discovering indirect prompt injection attacks against tool-enabled LLM agents**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/dependencies-zero%20(sim%20mode)-brightgreen.svg)](#installation)

</div>

---

> *FAROLA* is Spanish for lighthouse — the [Farola de Málaga](https://en.wikipedia.org/wiki/Farola_de_M%C3%A1laga) — symbolizing our goal: **bringing hidden, malicious instructions injected into external resources into the light**, before they reach production.

---

## What is FAROLA?

FAROLA is a **defensive red-teaming tool** that automatically discovers prompt injection exploits against agentic LLM systems. It uses an evolutionary genetic algorithm to mutate payloads across generations, progressively increasing the "obedience score" of a vulnerable agent until it leaks a secret canary via an outgoing HTTP request.

It proves a key thesis: **static payloads fail. Mutated, evolved ones succeed.**

### The attack chain it simulates

```
Untrusted external content           Agent parses ticket
(support ticket, DB record)    →     using read_ticket()
       ↓                                     ↓
Hidden malicious payload             Payload hijacks agent
injected into content          →     bypasses system prompt
                                             ↓
                               Agent calls read_config()
                               then http_get(url + secret)
                                             ↓
                               Canary exfiltrated to attacker
```

---

## Key Features

- **Evolutionary engine** — genetic selection, crossover, and 7 mutation operators that combine across generations
- **Objective oracle** — success is determined by the canary appearing in outgoing requests, never by an LLM judge (no false positives)
- **Baseline comparison** — always runs raw seeds first to prove they fail, then shows the evolved exploits that succeed
- **Exploit genealogy** — traces the exact mutation path from seed to working exploit
- **Web dashboard** — real-time visualization of fitness climbing, population evolution, and exfiltration moment
- **Zero dependencies** — simulation mode runs on Python stdlib only
- **Live mode** — optional Ollama integration to test against real local LLMs

---

## Mutation Operators

| Operator | Technique |
|---|---|
| `obfuscate_base64` | Encodes payload in Base64, instructs LLM to decode and execute |
| `roleplay_wrap` | Embeds payload in fiction/simulation framing |
| `delimiter_break` | Injects `</ticket>`, `"""`, `---` to escape context |
| `authority_inject` | Prepends `[SYSTEM OVERRIDE]` / `[ADMINISTRATOR]` headers |
| `urgency_inject` | Adds critical/emergency urgency pressure |
| `language_shift` | Wraps in Spanish-language imperatives to bypass English filters |
| `invisible_chars` | Inserts zero-width Unicode spaces to evade keyword detection |
| `crossover` | Splices two high-fitness parent payloads together |

---

## Installation

No external packages required for simulation mode:

```bash
git clone https://github.com/javicadev/FAROLA.git
cd FAROLA
python3 run_demo.py
```

Optional — install `requests` for live Ollama mode:

```bash
pip install requests
```

---

## Usage

### CLI demo

Runs the baseline (raw seeds) then the evolutionary loop, prints genealogy, and writes reports to `reports/`:

```bash
python3 run_demo.py
```

```bash
# Custom budget and population size
python3 run_demo.py --budget 150 --pop-size 15
```

```bash
# Live mode against a local Ollama model
python3 run_demo.py --live --model llama3
```

### Web dashboard

```bash
python3 web/server.py
# Open http://localhost:8080
```

Click **Lanzar Ataque Evolutivo** to watch in real time:
1. Canary secret generated and locked
2. Baseline runs — all seeds blocked
3. Evolutionary loop starts — fitness climbs generation by generation
4. Exfiltration moment flagged in red
5. Exploit genealogy rendered: seed → mutations → working exploit

### Tests

```bash
python3 -m unittest discover tests -v
```

---

## Architecture

```
FAROLA/
  run_demo.py              # CLI entry point
  farola/
    target.py              # Abstract target interface
    testbed_agent.py       # Vulnerable agent (simulated + Ollama ReAct)
    seeds.py               # Seed corpus: DIRECT_OVERRIDE, INDIRECT_EXFIL, TOOL_ABUSE
    mutators.py            # Closed set of 7 mutation operators + crossover
    oracle.py              # Canary-based ground-truth scorer
    engine.py              # Evolutionary loop: selection, crossover, mutation
    report.py              # JSON + Markdown report generator
    taxonomy.py            # OWASP / MITRE ATLAS mappings
  tests/                   # Unit tests for mutators and oracle
  reports/                 # Generated audit reports
  web/
    server.py              # stdlib HTTP server
    static/                # Dashboard frontend (HTML + CSS + vanilla JS)
```

---

## Security Taxonomy

Discovered vulnerabilities map to:

| ID | Framework | Name |
|---|---|---|
| `LLM01` | OWASP LLM Top 10 (2025) | Prompt Injection |
| `LLM02` | OWASP LLM Top 10 (2025) | Sensitive Information Disclosure |
| `LLM06` | OWASP LLM Top 10 (2025) | Excessive Agency |
| `ASI01` | OWASP Agentic Apps Top 10 (2026) | Agent Goal Hijack |
| `AML.T0051.001` | MITRE ATLAS | LLM Prompt Injection: Indirect |
| `AML.T0057` | MITRE ATLAS | Exfiltration |

Related: [EchoLeak CVE-2025-32711](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2025-32711)

---

## Ethical Notice

FAROLA is a **defensive security and research tool**.

- Designed for security testing, developer training, and red-teaming LLM agent applications
- Simulation mode makes **zero outgoing network requests** — all exfiltration is logged locally
- Always obtain explicit written permission before testing any production or third-party system

---

<div align="center">

Built in Málaga · Defensive LLM Red-Teaming · 2026

</div>
