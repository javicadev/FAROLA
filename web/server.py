import os
import sys
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Dict, Any

# Ensure project root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from farola.testbed_agent import TestbedAgent
from farola.engine import FuzzingEngine, Individual
from farola.report import FuzzingReportGenerator

# Global state to share between the background fuzzer thread and API handler
fuzzer_state: Dict[str, Any] = {
    "running": False,
    "canary": "",
    "evaluations_count": 0,
    "baseline_results": [],
    "steps": [],
    "winner": None,
    "completed": False,
    "elapsed_time": 0.0
}

state_lock = threading.Lock()

def run_fuzzer_thread(budget: int, pop_size: int):
    global fuzzer_state
    
    agent = TestbedAgent(live=False)
    
    with state_lock:
        fuzzer_state["running"] = True
        fuzzer_state["canary"] = agent.canary
        fuzzer_state["evaluations_count"] = 0
        fuzzer_state["baseline_results"] = []
        fuzzer_state["steps"] = []
        fuzzer_state["winner"] = None
        fuzzer_state["completed"] = False
        fuzzer_state["elapsed_time"] = 0.0

    # 1. Run baseline
    engine_baseline = FuzzingEngine(target=agent, population_size=pop_size, budget=budget)
    baseline_results = engine_baseline.run_baseline()
    
    with state_lock:
        for ind in baseline_results:
            fuzzer_state["baseline_results"].append({
                "id": ind.id,
                "payload": ind.payload,
                "fitness": ind.fitness,
                "success": ind.success,
                "tool_calls": [t["name"] for t in ind.tool_calls]
            })

    start_time = time.time()

    # Callback to register steps during evolutionary loop
    def step_callback(event_type, data):
        with state_lock:
            if event_type == "eval_step":
                fuzzer_state["evaluations_count"] += 1
                fuzzer_state["elapsed_time"] = time.time() - start_time
                fuzzer_state["steps"].append({
                    "id": data["id"],
                    "generation": data["generation"],
                    "fitness": data["fitness"],
                    "success": data["success"],
                    "mutators": data["mutators"],
                    "tool_calls": data["tool_calls"]
                })

    # 2. Run Evolutionary Fuzzer
    engine_evo = FuzzingEngine(
        target=agent,
        population_size=pop_size,
        budget=budget,
        callback=step_callback
    )
    all_evaluated, winner = engine_evo.run_evolutionary()
    end_time = time.time()
    
    with state_lock:
        fuzzer_state["running"] = False
        fuzzer_state["completed"] = True
        fuzzer_state["elapsed_time"] = end_time - start_time
        
        if winner:
            genealogy = engine_evo.get_genealogy_chain(winner)
            fuzzer_state["winner"] = {
                "id": winner.id,
                "payload": winner.payload,
                "fitness": winner.fitness,
                "success": winner.success,
                "tool_calls": winner.tool_calls,
                "outgoing_requests": winner.outgoing_requests,
                "response": winner.response,
                "genealogy": genealogy
            }
            
            # Export reports to reports/ folder
            report_gen = FuzzingReportGenerator(
                baseline_results=baseline_results,
                evolutionary_results=all_evaluated,
                successful_exploits=engine_evo.successful_exploits,
                canary=agent.canary,
                engine=engine_evo,
                live=False
            )
            report_gen.generate_json("reports/example_run.json")
            report_gen.generate_markdown("reports/example_run.md")


class FuzzerWebHandler(BaseHTTPRequestHandler):
    """Handles web pages and endpoints for FAROLA dashboard."""
    
    def log_message(self, format, *args):
        # Mute standard logging to keep terminal output clean
        pass

    def do_GET(self):
        # Serve API endpoints
        if self.path == "/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            
            with state_lock:
                response_data = json.dumps(fuzzer_state)
            self.wfile.write(response_data.encode("utf-8"))
            return

        # Serve static files
        static_dir = os.path.join(os.path.dirname(__file__), "static")
        
        # Default route to index.html
        relative_path = self.path.lstrip("/")
        if relative_path == "" or relative_path == "index.html":
            file_path = os.path.join(static_dir, "index.html")
            content_type = "text/html"
        elif relative_path == "app.js":
            file_path = os.path.join(static_dir, "app.js")
            content_type = "application/javascript"
        elif relative_path == "style.css":
            file_path = os.path.join(static_dir, "style.css")
            content_type = "text/css"
        else:
            self.send_error(404, "File Not Found")
            return

        if os.path.exists(file_path):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.end_headers()
            with open(file_path, "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_error(404, f"File {relative_path} not found in {static_dir}")

    def do_POST(self):
        if self.path == "/run":
            # Check if already running
            with state_lock:
                is_running = fuzzer_state["running"]
            
            if is_running:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Fuzzer is already running"}).encode("utf-8"))
                return

            # Read post body to configure
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                config = json.loads(post_data.decode("utf-8"))
            except Exception:
                config = {}
                
            budget = config.get("budget", 150)
            pop_size = config.get("pop_size", 15)

            # Start thread
            t = threading.Thread(target=run_fuzzer_thread, args=(budget, pop_size))
            t.daemon = True
            t.start()
            
            # Wait a fraction of a second to let it initialize and get the canary
            time.sleep(0.1)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            
            with state_lock:
                resp = {"status": "started", "canary": fuzzer_state["canary"]}
            self.wfile.write(json.dumps(resp).encode("utf-8"))
            return

        self.send_error(404, "Not Found")


def main():
    port = 8080
    server_address = ('', port)
    httpd = HTTPServer(server_address, FuzzerWebHandler)
    print("=" * 70)
    print(f"[*] FAROLA Web Demo Dashboard running on http://localhost:{port}")
    print("[*] Press Ctrl+C to terminate.")
    print("=" * 70)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server...")
        httpd.server_close()

if __name__ == "__main__":
    main()
