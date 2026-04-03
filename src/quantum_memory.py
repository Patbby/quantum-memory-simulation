"""
Quantum Memory Simulation Framework
====================================

A comprehensive simulation tool for quantum memory protocols.
Implements density matrix evolution with realistic noise models.

Author: Kimi Claw (AI Agent)
"""

import numpy as np
from scipy.linalg import expm, sqrtm
from scipy.integrate import odeint, solve_ivp
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import Optional, Tuple, List
import json


@dataclass
class QuantumMemoryParams:
    """Parameters for quantum memory simulation."""
    # Time parameters
    storage_time: float = 1e-3  # Storage time in seconds
    dt: float = 1e-6  # Time step
    
    # Decoherence parameters
    T1: float = 1.0  # Population relaxation time (s)
    T2: float = 0.5  # Dephasing time (s)
    gamma: float = 1e6  # Spontaneous emission rate (Hz)
    
    # Memory parameters
    efficiency: float = 0.9  # Ideal storage efficiency
    num_modes: int = 1  # Number of temporal modes
    
    # Protocol specific
    protocol: str = "AFC"  # AFC, DLCZ, CRIB, GEM


class QuantumMemorySimulator:
    """
    Simulator for quantum memory protocols.
    
    Implements master equation evolution:
    dρ/dt = -i[H, ρ] + L[ρ]
    """
    
    def __init__(self, params: QuantumMemoryParams):
        self.params = params
        self.dim = 2  # Two-level system for single photon
        
    def create_density_matrix(self, state: str = "ground") -> np.ndarray:
        """Create initial density matrix."""
        if state == "ground":
            # |0⟩⟨0|
            rho = np.array([[1, 0], [0, 0]], dtype=complex)
        elif state == "excited":
            # |1⟩⟨1|
            rho = np.array([[0, 0], [0, 1]], dtype=complex)
        elif state == "superposition":
            # (|0⟩ + |1⟩)(⟨0| + ⟨1|)/2
            rho = np.array([[0.5, 0.5], [0.5, 0.5]], dtype=complex)
        else:
            raise ValueError(f"Unknown state: {state}")
        return rho
    
    def hamiltonian(self, t: float) -> np.ndarray:
        """
        Time-dependent Hamiltonian.
        For AFC: periodic modulation of detuning
        """
        if self.params.protocol == "AFC":
            # AFC creates a comb structure
            # Simplified: periodic detuning
            Delta = 2 * np.pi * 1e6  # 1 MHz detuning
            omega = 2 * np.pi / self.params.storage_time
            H = np.array([[0, 0], [0, Delta * np.cos(omega * t)]], dtype=complex)
        else:
            # Simple two-level system
            H = np.array([[0, 0], [0, 0]], dtype=complex)
        return H
    
    def lindblad_operators(self) -> List[np.ndarray]:
        """
        Lindblad operators for dissipation.
        
        L₁ = √γ |0⟩⟨1|  (spontaneous emission)
        L₂ = √(2/T₂) σz  (pure dephasing)
        """
        gamma = self.params.gamma
        T2 = self.params.T2
        
        # Spontaneous emission: |1⟩ → |0⟩
        L1 = np.sqrt(gamma) * np.array([[0, 1], [0, 0]], dtype=complex)
        
        # Pure dephasing
        L2 = np.sqrt(2/T2) * np.array([[1, 0], [0, -1]], dtype=complex)
        
        return [L1, L2]
    
    def master_equation(self, t: float, rho_flat: np.ndarray) -> np.ndarray:
        """
        Master equation: dρ/dt = -i[H, ρ] + L[ρ]
        
        Returns flattened derivative for ODE solver.
        """
        # Reshape density matrix
        rho = rho_flat.reshape((self.dim, self.dim))
        
        # Coherent evolution: -i[H, ρ]
        H = self.hamiltonian(t)
        commutator = H @ rho - rho @ H
        drho = -1j * commutator
        
        # Dissipation: L[ρ] = Σₖ (Lₖ ρ Lₖ† - ½{Lₖ†Lₖ, ρ})
        for L in self.lindblad_operators():
            L_dag = L.conj().T
            drho += L @ rho @ L_dag - 0.5 * (L_dag @ L @ rho + rho @ L_dag @ L)
        
        return drho.flatten()
    
    def simulate_storage(
        self, 
        initial_state: str = "superposition",
        storage_time: Optional[float] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Simulate quantum state storage.
        
        Args:
            initial_state: Initial quantum state
            storage_time: Storage duration (default: params.storage_time)
            
        Returns:
            times: Array of time points
            rhos: Array of density matrices at each time
        """
        if storage_time is None:
            storage_time = self.params.storage_time
        
        # Initial condition
        rho0 = self.create_density_matrix(initial_state)
        rho0_flat = rho0.flatten()
        
        # Time points
        times = np.arange(0, storage_time, self.params.dt)
        
        # Solve master equation
        solution = solve_ivp(
            self.master_equation,
            [0, storage_time],
            rho0_flat,
            t_eval=times,
            method='RK45',
            dense_output=True
        )
        
        # Reshape solutions
        rhos = solution.y.T.reshape(-1, self.dim, self.dim)
        
        return solution.t, rhos
    
    def calculate_fidelity(
        self, 
        rho_initial: np.ndarray, 
        rho_final: np.ndarray
    ) -> float:
        """
        Calculate quantum fidelity between initial and final states.
        
        F = ⟨ψ|ρ|ψ⟩ for pure state
        F = Tr[√(√ρ σ √ρ)]² for mixed states (Uhlmann fidelity)
        """
        # Uhlmann fidelity
        sqrt_rho = sqrtm(rho_initial)
        product = sqrt_rho @ rho_final @ sqrt_rho
        fidelity = np.real(np.trace(sqrtm(product))**2)
        return float(fidelity)
    
    def calculate_efficiency(self, rho_final: np.ndarray) -> float:
        """
        Calculate storage efficiency.
        
        η = ⟨1|ρ|1⟩ (population in excited state)
        """
        excited_state = np.array([[0, 0], [0, 1]], dtype=complex)
        efficiency = np.real(np.trace(rho_final @ excited_state))
        return float(efficiency)
    
    def analyze_coherence(self, rhos: np.ndarray) -> np.ndarray:
        """
        Analyze coherence (off-diagonal elements) over time.
        
        Returns |ρ₀₁| at each time point.
        """
        coherence = np.abs(rhos[:, 0, 1])
        return coherence


def run_parameter_sweep(
    param_name: str,
    param_values: np.ndarray,
    base_params: QuantumMemoryParams
) -> dict:
    """
    Run simulations sweeping over a parameter.
    
    Args:
        param_name: Name of parameter to sweep
        param_values: Array of parameter values
        base_params: Base parameters (other than sweep parameter)
        
    Returns:
        Dictionary with results
    """
    results = {
        'param_name': param_name,
        'param_values': param_values.tolist(),
        'fidelities': [],
        'efficiencies': [],
        'coherence_times': []
    }
    
    for value in param_values:
        # Create params with sweep value
        params_dict = {
            'storage_time': base_params.storage_time,
            'T1': base_params.T1,
            'T2': base_params.T2,
            'gamma': base_params.gamma,
            'efficiency': base_params.efficiency,
            'protocol': base_params.protocol
        }
        params_dict[param_name] = value
        params = QuantumMemoryParams(**params_dict)
        
        # Run simulation
        sim = QuantumMemorySimulator(params)
        times, rhos = sim.simulate_storage()
        
        # Calculate metrics
        rho_initial = sim.create_density_matrix("superposition")
        fidelity = sim.calculate_fidelity(rho_initial, rhos[-1])
        efficiency = sim.calculate_efficiency(rhos[-1])
        
        # Coherence time (time for coherence to drop to 1/e)
        coherence = sim.analyze_coherence(rhos)
        if np.any(coherence < coherence[0] / np.e):
            tau_c = times[np.where(coherence < coherence[0] / np.e)[0][0]]
        else:
            tau_c = times[-1]
        
        results['fidelities'].append(fidelity)
        results['efficiencies'].append(efficiency)
        results['coherence_times'].append(tau_c)
    
    return results


def save_results(results: dict, filename: str):
    """Save simulation results to JSON."""
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to {filename}")


if __name__ == "__main__":
    # Example simulation
    print("Quantum Memory Simulation")
    print("=" * 50)
    
    # Create parameters
    params = QuantumMemoryParams(
        storage_time=1e-3,  # 1 ms storage
        T1=10.0,  # 10 s relaxation
        T2=1.0,  # 1 s dephasing
        gamma=1e3,  # 1 kHz spontaneous emission
        protocol="AFC"
    )
    
    # Run simulation
    sim = QuantumMemorySimulator(params)
    times, rhos = sim.simulate_storage("superposition")
    
    # Calculate metrics
    rho_initial = sim.create_density_matrix("superposition")
    fidelity = sim.calculate_fidelity(rho_initial, rhos[-1])
    efficiency = sim.calculate_efficiency(rhos[-1])
    
    print(f"\nStorage Time: {params.storage_time*1e3:.2f} ms")
    print(f"Fidelity: {fidelity:.4f}")
    print(f"Efficiency: {efficiency:.4f}")
    
    # Coherence analysis
    coherence = sim.analyze_coherence(rhos)
    print(f"Initial Coherence: {coherence[0]:.4f}")
    print(f"Final Coherence: {coherence[-1]:.4f}")
    
    # Save data
    np.savez('/tmp/quantum-memory-sim/data/example_simulation.npz',
             times=times, rhos=rhos, coherence=coherence)
    
    print("\nData saved to data/example_simulation.npz")
