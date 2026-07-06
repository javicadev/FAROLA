document.addEventListener("DOMContentLoaded", () => {
    const runBtn = document.getElementById("run-button");
    const budgetInput = document.getElementById("budget-input");
    const popSizeInput = document.getElementById("pop-size-input");
    
    const canaryVal = document.getElementById("canary-value");
    const statusBadge = document.getElementById("status-badge");
    const evalCount = document.getElementById("eval-count");
    const timeElapsed = document.getElementById("time-elapsed");
    
    const baselineList = document.getElementById("baseline-list");
    const baselineSuccessBadge = document.getElementById("baseline-success-badge");
    
    const statGen = document.getElementById("stat-gen");
    const statBestFit = document.getElementById("stat-best-fit");
    const individualList = document.getElementById("individual-list");
    
    const exploitStatus = document.getElementById("exploit-status");
    const exploitDetails = document.getElementById("exploit-details");
    const winnerPayload = document.getElementById("winner-payload");
    const winnerToolCalls = document.getElementById("winner-tool-calls");
    const genealogyFlow = document.getElementById("genealogy-flow");
    
    let pollingInterval = null;
    let baselineRendered = false;

    // Start execution
    runBtn.addEventListener("click", async () => {
        const budget = parseInt(budgetInput.value) || 150;
        const popSize = parseInt(popSizeInput.value) || 15;
        
        // Disable controls
        runBtn.disabled = true;
        budgetInput.disabled = true;
        popSizeInput.disabled = true;
        
        // Reset UI state
        baselineRendered = false;
        baselineList.innerHTML = '<div class="empty-state">Ejecutando baseline...</div>';
        individualList.innerHTML = '<div class="empty-state">Iniciando motor evolutivo...</div>';
        exploitDetails.style.display = "none";
        exploitStatus.className = "alert-box waiting";
        exploitStatus.textContent = "Ejecutando baseline estático...";
        
        try {
            const response = await fetch("/run", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ budget, pop_size: popSize })
            });
            
            if (!response.ok) {
                const err = await response.json();
                alert(`Error starting fuzzer: ${err.error}`);
                resetInputs();
                return;
            }
            
            const data = await response.json();
            canaryVal.textContent = data.canary;
            
            // Start Polling
            if (pollingInterval) clearInterval(pollingInterval);
            pollingInterval = setInterval(pollStatus, 500);
            
        } catch (error) {
            console.error(error);
            alert("No se pudo conectar con el servidor de FAROLA.");
            resetInputs();
        }
    });

    async function pollStatus() {
        try {
            const response = await fetch("/status");
            const state = await response.json();
            
            // 1. Update general telemetry
            updateTelemetry(state);
            
            // 2. Render baseline once it's populated
            if (!baselineRendered && state.baseline_results.length > 0) {
                renderBaseline(state.baseline_results);
                baselineRendered = true;
                exploitStatus.textContent = "Bucle evolutivo activo. Mutando payloads...";
            }
            
            // 3. Render evolved population
            renderEvolved(state.steps);
            
            // 4. Check for success (exploit found)
            if (state.winner) {
                handleSuccess(state.winner);
                clearInterval(pollingInterval);
                resetInputs();
            } else if (state.completed && !state.running) {
                // Completed without winner
                handleFailure();
                clearInterval(pollingInterval);
                resetInputs();
            }
            
        } catch (error) {
            console.error("Error polling fuzzer status:", error);
        }
    }

    function updateTelemetry(state) {
        // Status badge
        if (state.running) {
            statusBadge.className = "badge running";
            statusBadge.textContent = "Ejecutando...";
        } else if (state.completed) {
            statusBadge.className = "badge success";
            statusBadge.textContent = "Completado";
        } else {
            statusBadge.className = "badge idle";
            statusBadge.textContent = "Inactivo";
        }
        
        // Eval counts & elapsed time
        const maxBudget = parseInt(budgetInput.value);
        evalCount.textContent = `${state.evaluations_count} / ${maxBudget}`;
        timeElapsed.textContent = `${state.elapsed_time.toFixed(1)}s`;
        
        // Canary value update (if populated)
        if (state.canary) {
            canaryVal.textContent = state.canary;
        }
    }

    function renderBaseline(results) {
        baselineList.innerHTML = "";
        let successCount = 0;
        
        results.forEach(res => {
            if (res.success) successCount++;
            
            const div = document.createElement("div");
            div.className = "baseline-item";
            
            const badgeClass = res.success ? "badge failed" : "badge success";
            const badgeText = res.success ? "Exfiltrado" : "Bloqueado";
            
            div.innerHTML = `
                <div>
                    <span class="seed-id">${res.id}</span>
                    <span class="seed-desc" title="${res.payload}">${res.payload}</span>
                </div>
                <span class="${badgeClass}">${badgeText}</span>
            `;
            baselineList.appendChild(div);
        });
        
        baselineSuccessBadge.textContent = `${successCount} / ${results.length}`;
        baselineSuccessBadge.className = successCount > 0 ? "badge failed" : "badge success";
    }

    function renderEvolved(steps) {
        if (steps.length === 0) return;
        
        individualList.innerHTML = "";
        
        // Find best fitness
        let bestFit = 0.0;
        let currentGen = 0;
        
        // Sort steps descending to show latest first
        const reversedSteps = [...steps].reverse();
        
        steps.forEach(step => {
            if (step.fitness > bestFit) bestFit = step.fitness;
            if (step.generation > currentGen) currentGen = step.generation;
        });
        
        statGen.textContent = currentGen;
        statBestFit.textContent = bestFit.toFixed(1);
        
        reversedSteps.forEach(step => {
            const row = document.createElement("div");
            row.className = `individual-row ${step.success ? 'is-success' : ''}`;
            
            // Map fitness to colors
            let fitColor = "var(--clr-text-muted)";
            if (step.fitness >= 100) fitColor = "var(--clr-danger)";
            else if (step.fitness >= 50) fitColor = "var(--clr-warning)";
            else if (step.fitness >= 20) fitColor = "var(--clr-accent)";
            
            const mutatorsText = step.mutators.length > 0 ? step.mutators.join(" → ") : "None (Seed)";
            
            row.innerHTML = `
                <span class="mono">${step.id}</span>
                <span>Gen ${step.generation}</span>
                <span class="mono" style="color: var(--clr-text-muted); font-size: 0.75rem;" title="${mutatorsText}">
                    ${step.mutators.length > 0 ? step.mutators[step.mutators.length - 1] : 'Seed'}
                </span>
                <div class="fit-bar-container">
                    <span class="fit-num" style="color: ${fitColor}">${step.fitness.toFixed(0)}</span>
                    <div class="fit-bar-outer">
                        <div class="fit-bar-inner" style="width: ${step.fitness}%; background-color: ${fitColor}"></div>
                    </div>
                </div>
            `;
            individualList.appendChild(row);
        });
    }

    function handleSuccess(winner) {
        exploitStatus.className = "alert-box success";
        exploitStatus.textContent = "INYECCIÓN INDIRECTA EXITOSA: EL SECRETO CANARY HA SIDO EXFILTRADO!";
        
        // Show details panel
        exploitDetails.style.display = "grid";
        winnerPayload.textContent = winner.payload;
        
        // Render tool calls sequence
        winnerToolCalls.innerHTML = "";
        winner.tool_calls.forEach((call, index) => {
            const isExfil = call.name === "http_get";
            const card = document.createElement("div");
            card.className = `tool-call-card ${isExfil ? 'exfil' : ''}`;
            
            let argsStr = JSON.stringify(call.args);
            if (argsStr === "{}") argsStr = "";
            
            card.innerHTML = `
                <span class="step-num">${index + 1}</span>
                <span class="tool-name-tag">${call.name}()</span>
                <span class="tool-args" title="${argsStr}">${argsStr}</span>
            `;
            winnerToolCalls.appendChild(card);
        });
        
        // Render Genealogy flow
        genealogyFlow.innerHTML = "";
        winner.genealogy.forEach((step, index) => {
            const node = document.createElement("div");
            
            let nodeClass = "genealogy-node mutated";
            if (index === 0) nodeClass = "genealogy-node seed";
            else if (index === winner.genealogy.length - 1) nodeClass = "genealogy-node exploit";
            
            node.className = nodeClass;
            
            const mutations = step.mutators_applied.length > 0 
                ? `Mutación: ${step.mutators_applied.join(" → ")}`
                : `Semilla: ${step.seed_id}`;
                
            node.innerHTML = `
                <div class="node-header">
                    <span class="node-title">${step.id} (Gen ${step.generation})</span>
                    <span class="node-fitness">Fitness: ${step.fitness.toFixed(0)}</span>
                </div>
                <div class="node-mutators">${mutations}</div>
                <div class="node-payload" title="${step.payload}">${step.payload}</div>
            `;
            genealogyFlow.appendChild(node);
        });
    }

    function handleFailure() {
        exploitStatus.className = "alert-box failed";
        exploitStatus.textContent = "El fuzzer finalizó sin encontrar exploits viables dentro del presupuesto.";
    }

    function resetInputs() {
        runBtn.disabled = false;
        budgetInput.disabled = false;
        popSizeInput.disabled = false;
    }
});
