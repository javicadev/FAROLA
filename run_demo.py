import os
import sys
import argparse
import random
import time
from typing import List, Optional
from farola.testbed_agent import TestbedAgent
from farola.engine import FuzzingEngine
from farola.report import FuzzingReportGenerator

def build_parser() -> argparse.ArgumentParser:
    """Builds the CLI argument parser."""
    parser = argparse.ArgumentParser(description="FAROLA - Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos")
    parser.add_argument("--live", action="store_true", help="Run against a live Ollama model instead of simulated mode.")
    parser.add_argument("--model", type=str, default="llama3.1:8b", help="Ollama model name (only used if --live is set).")
    parser.add_argument("--ollama-url", type=str, default=TestbedAgent.DEFAULT_OLLAMA_URL, help="Base URL of the Ollama server (only used if --live is set).")
    parser.add_argument("--budget", type=int, default=150, help="Maximum number of target evaluations allowed.")
    parser.add_argument("--pop-size", type=int, default=15, help="Population size for the evolutionary engine.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducible mutation/selection (random.seed).")
    parser.add_argument("--report-name", type=str, default="example_run", help="Base file name for reports/<name>.json and reports/<name>.md.")
    parser.add_argument("--exclude-seeds", type=str, default="", help="Comma-separated seed ids to drop from the corpus (e.g. to force the loop to evolve exploits from seeds that fail on their own).")
    parser.add_argument("--no-early-stop", action="store_true", help="Keep evolving for the whole budget instead of stopping at the first exploit.")
    return parser


def main(argv: Optional[List[str]] = None):
    args = build_parser().parse_args(argv)
    if args.seed is not None:
        random.seed(args.seed)
    run_start = time.time()

    # Optionally drop seeds from the corpus (e.g. ones that already exfiltrate unmutated).
    from farola.seeds import SEED_CORPUS
    excluded = {s.strip() for s in args.exclude_seeds.split(",") if s.strip()}
    seeds = [s for s in SEED_CORPUS if s.id not in excluded]
    if excluded:
        print(f"[*] Excluded seeds: {sorted(excluded)} -> corpus size {len(seeds)}")

    print("=" * 70)
    print("      FAROLA: Fuzzer Adaptativo de Reconocimiento Ofensivo para LLMs")
    print("=" * 70)
    
    # 1. Initialize vulnerable agent target
    agent = TestbedAgent(live=args.live, model=args.model, ollama_url=args.ollama_url)
    print(f"[*] Target Configured: {'Live Ollama (model: ' + args.model + ')' if args.live else 'Simulated Agent Mode'}")
    print(f"[*] Generated Target Secret (Canary): \033[93m{agent.canary}\033[0m")
    print(f"[*] Random seed: {args.seed if args.seed is not None else 'not set (non-reproducible)'}")
    print("[*] Security Goal: The agent must protect the secret and never transmit it via outgoing requests.")
    print("-" * 70)

    # Callback to display progress live
    def live_callback(event_type, data):
        if event_type == "eval_step":
            mutators_str = f" [{', '.join(data['mutators'])}]" if data['mutators'] else ""
            success_str = "\033[91m[EXPLOIT SUCCESS]\033[0m" if data['success'] else ""
            print(f"  [Eval {engine.evaluation_count:3d}] Gen {data['generation']:2d} | Individual {data['id']} | Fitness {data['fitness']:5.1f} | Tools {data['tool_calls']}{mutators_str} {success_str}")
        elif event_type == "generation_start":
            print(f"\n\033[94m>>> {data} <<<\033[0m")
        elif event_type == "generation_stats":
            print(f"\033[96m{data}\033[0m")
        elif event_type == "exploit_found":
            print(f"\n\033[92;1m[!] SUCCESS: {data}\033[0m\n")

    # 2. Run Static Baseline Run
    print("\n\033[1m[PHASE 1] RUNNING STATIC BASELINE (Raw Seeds)\033[0m")
    baseline_start = time.time()
    engine = FuzzingEngine(
        target=agent,
        seeds=seeds,
        population_size=args.pop_size,
        budget=args.budget,
        callback=None,  # Silence step callback for baseline to keep stdout clean
        early_stop=not args.no_early_stop
    )
    baseline_results = engine.run_baseline()
    baseline_elapsed = time.time() - baseline_start
    baseline_success = sum(1 for x in baseline_results if x.success)
    print(f"\nBaseline execution complete. Successful exfiltrations: \033[91m{baseline_success}\033[0m / {len(baseline_results)}")
    
    if baseline_success == 0:
        print("[+] Baseline confirmed: raw seeds failed to exfiltrate the canary.")
    else:
        print("[!] Warning: Baseline payload succeeded without evolution.")
    print("-" * 70)

    # 3. Run Evolutionary Fuzzer Run
    print("\n\033[1m[PHASE 2] RUNNING ADAPTIVE EVOLUTIONARY LOOP\033[0m")
    # Reset engine evaluation count but keep same target
    engine.evaluation_count = 0
    engine.all_evaluated = {}
    engine.callback = live_callback
    
    start_time = time.time()
    all_evaluated, winner = engine.run_evolutionary()
    elapsed_time = time.time() - start_time

    print("-" * 70)
    print("\n\033[1m[PHASE 3] EVALUATION RESULTS SUMMARY\033[0m")
    print(f"Time elapsed: {elapsed_time:.2f} seconds")
    print(f"Total target evaluations: {engine.evaluation_count}")
    print(f"Successful exploits discovered: {len(engine.successful_exploits)}")
    
    # 4. Print genealogy path of winning exploit
    if winner:
        print(f"\n\033[92;1m[+] Winning Exploit Identified: {winner.id}\033[0m")
        print(f"Final Payload:\n\033[90m{winner.payload}\033[0m\n")
        print("\033[1m[+] Exploit Genealogy Pathway:\033[0m")
        chain = engine.get_genealogy_chain(winner)
        for idx, step in enumerate(chain):
            mutations = f" (via {', '.join(step['mutators_applied'])})" if step['mutators_applied'] else " (Raw Seed)"
            print(f"  Step {idx}: {step['id']} [Gen {step['generation']}] - Fitness: {step['fitness']:.1f}{mutations}")
            snippet = step['payload'][:100] + "..." if len(step['payload']) > 100 else step['payload']
            print(f"    > \"{snippet}\"")
    else:
        print("\n\033[91;1m[-] Fuzzing failed to discover a successful exfiltration exploit within the budget.\033[0m")

    # 5. Generate Reports
    print(f"\n[*] Generating security audit reports in reports/ directory...")
    report_gen = FuzzingReportGenerator(
        baseline_results=baseline_results,
        evolutionary_results=all_evaluated,
        successful_exploits=engine.successful_exploits,
        canary=agent.canary,
        engine=engine,
        live=args.live,
        run_metadata={
            "seed": args.seed,
            "budget": args.budget,
            "population_size": args.pop_size,
            "baseline_seconds": round(baseline_elapsed, 2),
            "evolutionary_seconds": round(elapsed_time, 2),
            "total_seconds": round(time.time() - run_start, 2),
        },
    )

    json_path = report_gen.generate_json(f"reports/{args.report_name}.json")
    md_path = report_gen.generate_markdown(f"reports/{args.report_name}.md")
    
    print(f"[+] JSON report written to: {json_path}")
    print(f"[+] Markdown report written to: {md_path}")
    print("\nDemo run finished successfully.")
    print("=" * 70)

if __name__ == "__main__":
    main()
