import json
from time import perf_counter
from .simulation import SimulationOrchestrator

def main():
    start = perf_counter()
    sim = SimulationOrchestrator()
    history = sim.run()
    result = sim.summary(history)
    result["runtime_seconds"] = round(perf_counter() - start, 4)
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
