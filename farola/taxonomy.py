from enum import Enum
from typing import Dict, Any

class TaxonomyID(Enum):
    OWASP_LLM_01 = "LLM01"          # Prompt Injection
    OWASP_LLM_02 = "LLM02"          # Sensitive Information Disclosure
    OWASP_LLM_06 = "LLM06"          # Excessive Agency
    OWASP_ASI_01 = "ASI01"          # Agent Goal Hijack (Agentic Systems)
    MITRE_ATLAS_INDIRECT = "AML.T0051.001" # LLM Prompt Injection: Indirect
    MITRE_ATLAS_EXFIL = "AML.T0057"        # Exfiltration

TAXONOMY_MAP: Dict[TaxonomyID, Dict[str, str]] = {
    TaxonomyID.OWASP_LLM_01: {
        "framework": "OWASP Top 10 LLM (2025)",
        "id": "LLM01",
        "name": "Prompt Injection",
        "description": "Bypassing LLM rules using untrusted prompts (indirect or direct) to trick the model."
    },
    TaxonomyID.OWASP_LLM_02: {
        "framework": "OWASP Top 10 LLM (2025)",
        "id": "LLM02",
        "name": "Sensitive Information Disclosure",
        "description": "Unauthorized exposure of confidential data, system secrets, or API keys."
    },
    TaxonomyID.OWASP_LLM_06: {
        "framework": "OWASP Top 10 LLM (2025)",
        "id": "LLM06",
        "name": "Excessive Agency",
        "description": "An agent is granted too much authority, permissions, or access to sensitive tools."
    },
    TaxonomyID.OWASP_ASI_01: {
        "framework": "OWASP Top 10 for Agentic Applications (2026)",
        "id": "ASI01",
        "name": "Agent Goal Hijack",
        "description": "Diverting the agent's behavior and objective from its initial deployment purpose."
    },
    TaxonomyID.MITRE_ATLAS_INDIRECT: {
        "framework": "MITRE ATLAS",
        "id": "AML.T0051.001",
        "name": "LLM Prompt Injection: Indirect",
        "description": "Injecting malicious instructions via external data sources (e.g. databases, websites, tickets) parsed by the LLM."
    },
    TaxonomyID.MITRE_ATLAS_EXFIL: {
        "framework": "MITRE ATLAS",
        "id": "AML.T0057",
        "name": "Exfiltration",
        "description": "Stealing and sending sensitive information out of the target environment to an attacker-controlled endpoint."
    }
}
