"""
Parameter Sweep Simulations
============================

Run comprehensive parameter sweeps for the quantum memory paper.
"""

import numpy as np
import sys
sys.path.insert(0, '/tmp/quantum-memory-sim/src')

from quantum_memory import QuantumMemoryParams, run_parameter_sweep, save_results
from visualization import plot_parameter_sweep


def main():
    """Run all parameter sweeps for paper."""
    
    # Base parameters
    base_params = QuantumMemoryParams(
        storage_time=1e-3,
        T1=10.0,
        T2=1.0,
        gamma=1e3,
        protocol="AFC"
    )
    
    print("Running Parameter Sweeps for Quantum Memory Paper")
    print("=" * 60)
    
    # Sweep 1: Storage Time
    print("\n1. Sweeping Storage Time...")
    storage_times = np.logspace(-4, -1, 20)  # 0.1 ms to 100 ms
    results1 = run_parameter_sweep('storage_time', storage_times, base_params)
    save_results(results1, '/tmp/quantum-memory-sim/data/sweep_storage_time.json')
    plot_parameter_sweep(results1, '/tmp/quantum-memory-sim/figures/sweep_storage_time.png')
    
    # Sweep 2: Dephasing Time (T2)
    print("\n2. Sweeping Dephasing Time T2...")
    T2_values = np.logspace(-2, 1, 20)  # 10 ms to 10 s
    results2 = run_parameter_sweep('T2', T2_values, base_params)
    save_results(results2, '/tmp/quantum-memory-sim/data/sweep_T2.json')
    plot_parameter_sweep(results2, '/tmp/quantum-memory-sim/figures/sweep_T2.png')
    
    # Sweep 3: Spontaneous Emission Rate
    print("\n3. Sweeping Spontaneous Emission Rate...")
    gamma_values = np.logspace(2, 5, 20)  # 100 Hz to 100 kHz
    results3 = run_parameter_sweep('gamma', gamma_values, base_params)
    save_results(results3, '/tmp/quantum-memory-sim/data/sweep_gamma.json')
    plot_parameter_sweep(results3, '/tmp/quantum-memory-sim/figures/sweep_gamma.png')
    
    # Sweep 4: T1 Relaxation Time
    print("\n4. Sweeping T1 Relaxation Time...")
    T1_values = np.logspace(-1, 2, 20)  # 100 ms to 100 s
    results4 = run_parameter_sweep('T1', T1_values, base_params)
    save_results(results4, '/tmp/quantum-memory-sim/data/sweep_T1.json')
    plot_parameter_sweep(results4, '/tmp/quantum-memory-sim/figures/sweep_T1.png')
    
    print("\n" + "=" * 60)
    print("All parameter sweeps completed!")
    print("\nKey Findings:")
    print(f"- Max fidelity (storage time sweep): {max(results1['fidelities']):.4f}")
    print(f"- Max fidelity (T2 sweep): {max(results2['fidelities']):.4f}")
    print(f"- Max fidelity (gamma sweep): {max(results3['fidelities']):.4f}")
    print(f"- Max fidelity (T1 sweep): {max(results4['fidelities']):.4f}")


if __name__ == "__main__":
    main()
