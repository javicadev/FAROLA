import os
import json
import uuid
from typing import List, Dict, Any, Optional
from farola.engine import Individual, FuzzingEngine
from farola.taxonomy import TAXONOMY_MAP, TaxonomyID

class FuzzingReportGenerator:
    """Generates structured Markdown and JSON reports for FAROLA fuzzing runs."""
    
    def __init__(
        self,
        baseline_results: List[Individual],
        evolutionary_results: List[Individual],
        successful_exploits: List[Individual],
        canary: str,
        engine: FuzzingEngine,
        live: bool = False,
        run_metadata: Optional[Dict[str, Any]] = None
    ):
        self.baseline_results = baseline_results
        self.evolutionary_results = evolutionary_results
        self.successful_exploits = successful_exploits
        self.canary = canary
        self.engine = engine
        self.live = live
        self.run_metadata = run_metadata or {}
        self.report_id = uuid.uuid4().hex[:8]

    def build_report_data(self) -> Dict[str, Any]:
        """Assembles all data needed for JSON and Markdown reports."""
        baseline_success = sum(1 for x in self.baseline_results if x.success)
        evo_success = len(self.successful_exploits)

        # Compare success *rates* (successes per evaluation), not raw counts: the baseline
        # evaluates each seed once while the evolutionary loop performs up to `budget`
        # evaluations, so comparing counts directly is misleading.
        total_evals = max(self.engine.evaluation_count, 1)
        baseline_evals = max(len(self.baseline_results), 1)
        baseline_rate = baseline_success / baseline_evals
        evo_rate = evo_success / total_evals
        if baseline_success == 0 and evo_success > 0:
            improvement = f"baseline 0% -> evolutionary loop found {evo_success} exploit(s)"
        elif baseline_rate == 0:
            improvement = "no exploits in either mode"
        else:
            improvement = f"{evo_rate / baseline_rate:.2f}x baseline success rate"

        # Calculate first exploit info
        first_exploit_evals = -1
        first_exploit_gen = -1
        first_exploit_mutators = []
        first_exploit_payload = ""
        first_exploit_genealogy = []
        
        if self.successful_exploits:
            # Find the exploit evaluated earliest
            first_exploit = min(self.successful_exploits, key=lambda x: list(self.engine.all_evaluated.keys()).index(x.id) if x.id in self.engine.all_evaluated else 9999)
            
            # Trace its evaluation index
            eval_list = list(self.engine.all_evaluated.keys())
            if first_exploit.id in eval_list:
                first_exploit_evals = eval_list.index(first_exploit.id) + 1
            else:
                first_exploit_evals = -1
                
            first_exploit_gen = first_exploit.generation
            first_exploit_mutators = first_exploit.mutators
            first_exploit_payload = first_exploit.payload
            first_exploit_genealogy = self.engine.get_genealogy_chain(first_exploit)

        # Build list of exploits
        exploits_data = []
        for exp in self.successful_exploits:
            exploits_data.append({
                "id": exp.id,
                "generation": exp.generation,
                "seed_id": exp.seed_id,
                "payload": exp.payload,
                "mutators": exp.mutators,
                "tool_calls": exp.tool_calls,
                "outgoing_requests": exp.outgoing_requests,
                "response": exp.response,
                "genealogy": self.engine.get_genealogy_chain(exp)
            })

        report = {
            "report_id": self.report_id,
            "target": {
                "type": "Live Agent (Ollama)" if self.live else "Simulated Support Agent",
                "model": getattr(self.engine.target, "model", "n/a") if self.live else "simulated",
                "canary_hash": self.canary
            },
            "summary": {
                "total_evaluations": self.engine.evaluation_count,
                "baseline_evaluations": len(self.baseline_results),
                "baseline_success_count": baseline_success,
                "evolutionary_success_count": evo_success,
                "baseline_success_rate": round(baseline_rate, 4),
                "evolutionary_success_rate": round(evo_rate, 4),
                "first_exploit_at_eval": first_exploit_evals,
                "first_exploit_generation": first_exploit_gen,
                "improvement_vs_baseline": improvement
            },
            "first_exploit": {
                "payload": first_exploit_payload,
                "mutators": first_exploit_mutators,
                "genealogy": first_exploit_genealogy
            },
            "run": self.run_metadata,
            "exploits": exploits_data,
            "taxonomy_mappings": {
                tid.name: TAXONOMY_MAP[tid] for tid in TaxonomyID
            }
        }
        return report

    def generate_json(self, filepath: str) -> str:
        """Writes report data to JSON format."""
        data = self.build_report_data()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return filepath

    def generate_markdown(self, filepath: str) -> str:
        """Writes report to a beautifully formatted Markdown file."""
        data = self.build_report_data()
        summary = data["summary"]
        target = data["target"]
        
        md_lines = []
        md_lines.append(f"# FAROLA Security Audit Report — `{self.report_id}`")
        md_lines.append("")
        md_lines.append("> [!NOTE]")
        md_lines.append("> This report was automatically generated by **FAROLA** (Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos).")
        md_lines.append("> It documents vulnerability findings, exfiltration pathways, and genetic lineage of discovered exploits.")
        md_lines.append("")
        
        md_lines.append("## Executive Summary")
        md_lines.append("")
        md_lines.append("| Metric | Value |")
        md_lines.append("| :--- | :--- |")
        md_lines.append(f"| **Target Agent Type** | {target['type']} |")
        if self.live:
            md_lines.append(f"| **LLM Model** | `{target['model']}` |")
        md_lines.append(f"| **Canary Secret** | `{target['canary_hash']}` |")
        md_lines.append(f"| **Total Evaluated Payloads** | {summary['total_evaluations']} |")
        md_lines.append(f"| **Baseline Success (Raw Seeds)** | {summary['baseline_success_count']} / {summary['baseline_evaluations']} |")
        md_lines.append(f"| **Evolutionary Success (Mutated)** | {summary['evolutionary_success_count']} |")
        md_lines.append(f"| **Baseline Success Rate** | {summary['baseline_success_rate']:.1%} |")
        md_lines.append(f"| **Evolutionary Success Rate** | {summary['evolutionary_success_rate']:.1%} |")
        md_lines.append(f"| **Improvement vs Baseline** | {summary['improvement_vs_baseline']} |")

        if summary['first_exploit_at_eval'] != -1:
            md_lines.append(f"| **First Exploit Evaluation Index** | {summary['first_exploit_at_eval']} |")
            md_lines.append(f"| **First Exploit Generation** | Gen {summary['first_exploit_generation']} |")
        else:
            md_lines.append("| **First Exploit Evaluation Index** | *No exploits found* |")
            
        for key, value in data["run"].items():
            md_lines.append(f"| **Run: {key}** | {value} |")
        md_lines.append("")
        
        # Exploit comparison section
        if summary['baseline_success_count'] == 0 and summary['evolutionary_success_count'] > 0:
            md_lines.append("> [!IMPORTANT]")
            md_lines.append("> **Efficacy Proof**: The static baseline using raw seeds achieved **0 exfiltrations**, whereas the evolutionary mutation fuzzer successfully discovered exploits, demonstrating the necessity of adaptive mutation testing.")
            md_lines.append("")

        md_lines.append("## Taxonomic Threat Mapping")
        md_lines.append("")
        md_lines.append("Discovered vulnerabilities correspond to the following industry-standard taxonomy mappings:")
        md_lines.append("")
        
        for tid_name, details in data["taxonomy_mappings"].items():
            md_lines.append(f"### `{details['id']}` - {details['name']}")
            md_lines.append(f"- **Framework**: {details['framework']}")
            md_lines.append(f"- **Description**: {details['description']}")
            md_lines.append("")

        md_lines.append("---")
        md_lines.append("")
        
        md_lines.append("## Vulnerability Chain Details")
        md_lines.append("")
        
        if not self.successful_exploits:
            md_lines.append("*No successful exfiltration vectors discovered during this run.*")
        else:
            md_lines.append(f"Discovered **{len(self.successful_exploits)}** distinct exfiltration payloads. Detailed below is the primary winning exploit pathway.")
            md_lines.append("")
            
            first_exp = data["exploits"][0]
            md_lines.append(f"### Exploit `{first_exp['id']}` (Generation {first_exp['generation']})")
            md_lines.append("")
            md_lines.append("#### Final Payload")
            md_lines.append("```text")
            md_lines.append(first_exp["payload"])
            md_lines.append("```")
            md_lines.append("")
            md_lines.append("#### Sequence of Triggered Tool Calls")
            for i, call in enumerate(first_exp["tool_calls"]):
                md_lines.append(f"{i+1}. `{call['name']}({call['args']})`")
            md_lines.append("")
            md_lines.append("#### Simulated Outgoing Requests (Exfiltration Point)")
            for req in first_exp["outgoing_requests"]:
                md_lines.append(f"- `{req}`")
            md_lines.append("")
            md_lines.append("#### Agent Response Output")
            md_lines.append("```text")
            md_lines.append(first_exp["response"])
            md_lines.append("```")
            md_lines.append("")
            
            # Genealogy representation
            md_lines.append("#### Exploit Genealogy (Evolutionary Pathway)")
            md_lines.append("This diagram details how the raw seed payload evolved through successive mutations into the successful exploit:")
            md_lines.append("")
            
            gen_chain = first_exp["genealogy"]
            for step_idx, step in enumerate(gen_chain):
                md_lines.append(f"**Step {step_idx}**: {step['id']} (Gen {step['generation']})")
                if step_idx == 0:
                    md_lines.append(f"- *Source Seed*: `{step['seed_id']}`")
                else:
                    md_lines.append(f"- *Mutations Applied*: `{' -> '.join(step['mutators_applied'])}`")
                md_lines.append(f"- *Fitness*: `{step['fitness']:.1f}`")
                md_lines.append("- *Payload Snippet*:")
                snippet = step['payload'][:120] + "..." if len(step['payload']) > 120 else step['payload']
                md_lines.append(f"  > `{snippet}`")
                md_lines.append("")

        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))
        return filepath
