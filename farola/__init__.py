# FAROLA: Fuzzer Adaptativo de Reconocimiento Ofensivo para LLM Agénticos

from farola.target import Target, TargetResult
from farola.testbed_agent import TestbedAgent
from farola.seeds import SEED_CORPUS, SeedCategory, SeedPayload
from farola.mutators import MUTATORS, apply_mutation, crossover
from farola.oracle import evaluate_target_result
from farola.engine import FuzzingEngine, Individual
from farola.taxonomy import TAXONOMY_MAP, TaxonomyID

__version__ = "1.0.0"
