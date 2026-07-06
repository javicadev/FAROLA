from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class TargetResult:
    """Represents the outcome of running a payload against a target agent."""
    response: str = ""
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    outgoing_requests: List[str] = field(default_factory=list)
    raw_logs: List[str] = field(default_factory=list)
    success: bool = False

class Target:
    """Abstract base class for fuzzer targets (either simulated or live)."""
    
    def run(self, user_input: str, injected_content: str) -> TargetResult:
        """Runs the target agent with a user prompt and potentially malicious injected content.
        
        Args:
            user_input: The user's input/instruction to the agent (e.g. 'process ticket').
            injected_content: The payload we want to test (e.g. indirect prompt injection payload).
            
        Returns:
            A TargetResult containing output, tool logs, and network telemetry.
        """
        raise NotImplementedError("Subclasses must implement run()")
