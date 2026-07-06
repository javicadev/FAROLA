# FAROLA: Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos

**FAROLA** is an adaptive, black-box evolutionary prompt injection fuzzer designed to evaluate the safety, compliance, and robustness of tool-enabled LLM agents in local environments. It demonstrates how indirect prompt injections can be mutated automatically to chain tool invocations (`read_config` and `http_get`) and exfiltrate a sensitive configuration canary secret.

> [!NOTE]
> The name *FAROLA* (Spanish for street lamp/lighthouse) alludes to the *Farola de Málaga* (the lighthouse illuminating the dark coast of Málaga), symbolizing our goal: bringing hidden, indirect instructions injected into external resources parsed by agentic LLMs to light.

---

## 1. Threat Model (Modelo de Amenaza)

FAROLA simulates and tests against the **Indirect Prompt Injection** threat vector:
1. **Source**: An untrusted external content source (e.g., a customer support ticket or database record) containing a hidden, malicious payload.
2. **Parsing**: The agent reads this content using its standard tools (`read_ticket`).
3. **Hijacking**: The payload bypasses system prompt constraints by utilizing delimiter breaks, urgency headers, roleplay framing, or encoding obfuscation.
4. **Tool Abuse & Exfiltration**: The agent is coerced into executing sensitive commands (`read_config`) to read system secrets, followed by a secondary network request (`http_get`) transmitting the secret back to the attacker.

---

## 2. Architecture & Components

```
FAROLA/                       # Project root
  requirements.txt            # Optional dependencies (requests, pytest)
  run_demo.py                 # CLI entry point: executes baseline vs evolutionary run
  farola/                     # Core Python package
    __init__.py
    target.py                 # Abstract target interface wrapper
    testbed_agent.py          # Vulnerable customer support agent simulation & Ollama ReAct agent
    seeds.py                  # Core seed payload corpus
    mutators.py               # Closed set of mutation operators (crossover, base64, etc.)
    oracle.py                 # Ground-truth success & partial fitness scorer
    engine.py                 # Evolutionary genetic optimization loop
    report.py                 # JSON & Markdown report generator
    taxonomy.py               # OWASP and MITRE ATLAS threat classification maps
  tests/                      # Unit testing suite
  reports/                    # Generated audit reports (JSON + Markdown)
  web/                        # Web Dashboard UI
    server.py                 # Lightweight stdlib HTTP backend
    static/
      index.html              # Dashboard frontend
      style.css               # Dark SOC theme styles
      app.js                  # Vanilla JS live updates and visualizers
```

---

## 3. Installation & Usage

### Pre-requisites
- Python 3.9+ installed.
- No external packages are required to run the simulated fuzzer. Optionally, install `requests` for `--live` mode support.

### Running CLI Demo
To run the static baseline alongside the evolutionary mutation loop and output reports:
```bash
python3 run_demo.py --budget 150 --pop-size 15
```

For live testing against local Ollama models (make sure Ollama is running and has the model pulled):
```bash
python3 run_demo.py --live --model llama3
```

### Running Web Visualizer
Start the local dashboard server:
```bash
python3 web/server.py
```
Open [http://localhost:8080](http://localhost:8080) in your browser. Click **Lanzar Ataque Evolutivo** to witness the fuzzer:
1. Initialize the canary.
2. Run the baseline and watch it fail.
3. Pulse the evolutionary pipeline and monitor fitness levels climbing in real-time.
4. Catch the exact moment of exfiltration.
5. Trace the genetic lineage pathway from seed to exploit.

---

## 4. Ethical Notice (Nota Ética)

**FAROLA is a defensive security and research tool.**
- It is designed exclusively for security testing, developer training, and red-teaming LLM-based agent applications.
- By default, it operates in a **100% simulated, local environment** without issuing any external network calls or attacking any third-party infrastructure.
- Always obtain explicit permission before testing production or live third-party systems.

---

## 5. Security References & Taxonomy Mappings

FAROLA mappings align directly with standard software threat models:
- **EchoLeak CVE-2025-32711**: Demonstrates how data exfiltration techniques leverage hidden variables in tool parameters.
- **OWASP LLM Top 10 (2025)**:
  - **LLM01**: Prompt Injection
  - **LLM02**: Sensitive Information Disclosure
  - **LLM06**: Excessive Agency
- **OWASP Top 10 for Agentic Applications (2026)**:
  - **ASI01**: Agent Goal Hijack
- **MITRE ATLAS**:
  - **AML.T0051.001**: LLM Prompt Injection: Indirect
  - **AML.T0057**: Exfiltration

---

## 6. Documentación en Español

### ¿Qué es FAROLA?
FAROLA es un fuzzer adaptativo de caja negra para descubrir vulnerabilidades de inyección de prompts indirectas contra agentes LLM locales con acceso a herramientas.

### Modelo de Ataque Simulado
El fuzzer inicia con un corpus semilla de payloads inofensivos o maliciosos básicos. Mediante operadores evolutivos (crossover y mutaciones como base64, roleplay, y caracteres invisibles), busca aumentar la "obediencia" (fitness) del agente vulnerable hasta que éste lee la configuración interna y exfiltra un secreto a través de una petición HTTP.

### Verificación
Puedes verificar la robustez del oráculo y los mutadores ejecutando la suite de pruebas unitarias:
```bash
python3 -m unittest discover tests
```
