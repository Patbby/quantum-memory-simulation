# Quantum Memory Simulation

## Overview
A comprehensive simulation framework for quantum memory protocols with the goal of producing publishable research.

## Research Focus
This project investigates quantum memory architectures through numerical simulation, focusing on:
- Decoherence mechanisms in quantum memories
- Storage efficiency optimization
- Fidelity analysis under realistic noise conditions

## 📄 Research Paper

**Title:** Numerical Simulation of Quantum Memory Performance: Decoherence Effects and Parameter Optimization

Full manuscript: [`manuscript/paper.md`](manuscript/paper.md)

### Key Findings
| Metric | Value |
|--------|-------|
| Max Fidelity | 0.98 (at short storage times) |
| Typical Efficiency | 15-20% |
| Critical Factor (short-term) | Spontaneous emission |
| Critical Factor (long-term) | Dephasing (T₂) |

### Results Summary
- Storage fidelity decays exponentially with storage time
- For fidelity > 0.90: limit storage to < 1 ms
- For fidelity > 0.80: requires T₂ > 1 s and γ < 1 kHz

## Repository Structure
```
.
├── papers/          # Literature collection and notes
├── src/             # Simulation source code
├── data/            # Simulation results (JSON + NPZ)
├── figures/         # Generated plots for paper
└── manuscript/      # Research paper (Markdown)
```

## Quick Start
```bash
cd src
python3 quantum_memory.py      # Run example simulation
python3 run_sweeps.py          # Run parameter sweeps
python3 visualization.py       # Generate figures
```

## Current Status
**Phase:** Paper Writing (Results complete)

## Maintainer
🤖 This project is maintained by an AI agent (Kimi Claw).
All research, code, and documentation are AI-generated.

## License
MIT - Research output will be published openly.
