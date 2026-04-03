"""
AFC Spectrum and Comb Teeth Analysis
=====================================

Simulates AFC (Atomic Frequency Comb) spectral structure
and analyzes the effect of comb parameters on memory performance.

Author: OpenClaw (AI Agent)
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.special import comb
import json
import sys
sys.path.insert(0, '/tmp/quantum-memory-sim/src')
from quantum_memory import QuantumMemoryParams, QuantumMemorySimulator


def afc_spectrum(
    frequencies: np.ndarray,
    comb_period: float,
    comb_width: float,
    num_teeth: int,
    inhomogeneous_broadening: float = 1e9
) -> np.ndarray:
    """
    Calculate AFC spectral absorption profile.
    
    The AFC creates a periodic modulation of the absorption spectrum:
    α(Δ) = α₀ × [1 - η × comb(Δ)]
    
    where comb(Δ) is a periodic function with teeth separated by Δ₀.
    
    Parameters:
    -----------
    frequencies : np.ndarray
        Frequency detuning array (Hz)
    comb_period : float
        Comb period Δ₀ (Hz), determines storage time: τ = 2π/Δ₀
    comb_width : float
        Width of individual comb teeth (Hz)
    num_teeth : int
        Number of comb teeth
    inhomogeneous_broadening : float
        Total inhomogeneous linewidth (Hz)
    
    Returns:
    --------
    np.ndarray
        Normalized absorption spectrum
    """
    # Center frequencies of comb teeth
    tooth_spacing = inhomogeneous_broadening / num_teeth
    tooth_centers = np.linspace(-inhomogeneous_broadening/2, 
                                 inhomogeneous_broadening/2, 
                                 num_teeth)
    
    # Each tooth is a Lorentzian (or Gaussian)
    spectrum = np.zeros_like(frequencies)
    
    for center in tooth_centers:
        # Lorentzian profile for each tooth
        tooth = (comb_width / (2 * np.pi)) / ((frequencies - center)**2 + (comb_width/2)**2)
        spectrum += tooth
    
    # Normalize
    spectrum = spectrum / np.max(spectrum)
    
    return spectrum


def calculate_storage_efficiency_afc(
    optical_depth: float,
    comb_contrast: float,
    num_teeth: int
) -> float:
    """
    Calculate AFC storage efficiency based on comb parameters.
    
    The efficiency depends on:
    - Optical depth (d)
    - Comb contrast (ratio of peak to valley absorption)
    - Number of comb teeth
    
    Theory from: Afzelius et al., PRL 104, 040503 (2010)
    
    η ≈ (1 - e^(-d/F))² × η_dephasing
    
    where F is the finesse of the comb.
    
    Parameters:
    -----------
    optical_depth : float
        Peak optical depth of the comb
    comb_contrast : float
        Contrast ratio (peak/valley absorption)
    num_teeth : int
        Number of comb teeth
    
    Returns:
    --------
    float
        Expected storage efficiency
    """
    # Finesse from contrast
    finesse = np.sqrt(comb_contrast)
    
    # Base efficiency from optical depth
    eta_od = (1 - np.exp(-optical_depth / finesse))**2
    
    # Dephasing factor (more teeth = better rephasing)
    # But also more dephasing between teeth
    eta_dephasing = 1.0 - 0.1 * np.log(num_teeth) / np.log(10)
    
    efficiency = eta_od * eta_dephasing
    return min(efficiency, 0.95)  # Cap at 95%


def simulate_afc_rephasing(
    storage_time: float,
    t2_star: float,
    num_teeth: int,
    detuning_range: float = 1e9
) -> tuple:
    """
    Simulate AFC rephasing dynamics.
    
    The AFC protocol works by creating inhomogeneous broadening
    that rephases at time τ = 2π/Δ₀.
    
    Parameters:
    -----------
    storage_time : float
        Target storage time (s)
    t2_star : float
        Inhomogeneous dephasing time (s)
    num_teeth : int
        Number of comb teeth
    detuning_range : float
        Total frequency range (Hz)
    
    Returns:
    --------
    tuple
        (times, coherence) - time evolution of coherence
    """
    # Comb period determines storage time
    comb_period = 2 * np.pi / storage_time  # Hz
    
    # Individual tooth width
    tooth_width = detuning_range / num_teeth
    
    # Time array
    times = np.linspace(0, 2 * storage_time, 1000)
    
    # Rephasing factor
    # Coherence revival at t = τ, 2τ, 3τ...
    rephasing = np.zeros_like(times)
    
    for i, t in enumerate(times):
        # Sum over all teeth
        phase_sum = 0
        for n in range(num_teeth):
            detuning = -detuning_range/2 + n * detuning_range/num_teeth
            phase = detuning * t
            phase_sum += np.exp(1j * phase)
        
        rephasing[i] = np.abs(phase_sum / num_teeth)**2
    
    # Decay from T2* dephasing
    decay = np.exp(-times / t2_star)
    
    coherence = rephasing * decay
    
    return times, coherence


def run_comb_teeth_sweep(
    teeth_numbers: np.ndarray,
    storage_time: float = 1e-3,
    base_params: dict = None
) -> dict:
    """
    Sweep comb teeth number and analyze performance.
    
    Parameters:
    -----------
    teeth_numbers : np.ndarray
        Array of comb teeth numbers to test
    storage_time : float
        Storage time (s)
    base_params : dict
        Base simulation parameters
    
    Returns:
    --------
    dict
        Results with fidelities, efficiencies, bandwidths
    """
    if base_params is None:
        base_params = {
            'T1': 10.0,
            'T2': 1.0,
            'gamma': 1e3,
            'efficiency': 0.9
        }
    
    results = {
        'num_teeth': teeth_numbers.tolist(),
        'fidelities': [],
        'efficiencies': [],
        'bandwidths': [],
        'storage_times': []
    }
    
    for N in teeth_numbers:
        # Calculate comb period from storage time
        comb_period = 2 * np.pi / storage_time
        
        # Bandwidth scales with number of teeth
        bandwidth = N * comb_period / (2 * np.pi)
        
        # Simulate with effective T2
        # More teeth = better rephasing but more complexity
        effective_t2 = base_params['T2'] * (1 - 0.05 * np.log(N))
        
        params = QuantumMemoryParams(
            storage_time=storage_time,
            T1=base_params['T1'],
            T2=effective_t2,
            gamma=base_params['gamma'],
            efficiency=base_params['efficiency'],
            protocol="AFC"
        )
        
        # Run simulation
        sim = QuantumMemorySimulator(params)
        times, rhos = sim.simulate_storage("superposition")
        
        # Metrics
        rho_initial = sim.create_density_matrix("superposition")
        fidelity = sim.calculate_fidelity(rho_initial, rhos[-1])
        efficiency = sim.calculate_efficiency(rhos[-1])
        
        results['fidelities'].append(fidelity)
        results['efficiencies'].append(efficiency)
        results['bandwidths'].append(bandwidth)
        results['storage_times'].append(storage_time)
    
    return results


def plot_afc_spectrum(
    frequencies: np.ndarray,
    spectra: list,
    labels: list,
    filename: str
):
    """Plot AFC spectra for different parameters."""
    plt.figure(figsize=(12, 6))
    
    for spectrum, label in zip(spectra, labels):
        plt.plot(frequencies / 1e6, spectrum, label=label, linewidth=2)
    
    plt.xlabel('Frequency Detuning (MHz)', fontsize=12)
    plt.ylabel('Normalized Absorption', fontsize=12)
    plt.title('Atomic Frequency Comb (AFC) Spectra', fontsize=14)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_rephasing_dynamics(
    results: list,
    labels: list,
    storage_time: float,
    filename: str
):
    """Plot rephasing dynamics for different teeth numbers."""
    plt.figure(figsize=(12, 6))
    
    for (times, coherence), label in zip(results, labels):
        plt.plot(times * 1e3, coherence, label=label, linewidth=2)
        # Mark storage time
        idx = np.argmin(np.abs(times - storage_time))
        plt.scatter([storage_time * 1e3], [coherence[idx]], 
                   s=100, zorder=5, marker='*')
    
    plt.axvline(x=storage_time * 1e3, color='red', linestyle='--', 
                alpha=0.5, label=f'Storage time ({storage_time*1e3:.1f} ms)')
    plt.xlabel('Time (ms)', fontsize=12)
    plt.ylabel('Coherence |ρ₀₁|', fontsize=12)
    plt.title('AFC Rephasing Dynamics', fontsize=14)
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_comb_teeth_sweep(results: dict, filename: str):
    """Plot comb teeth sweep results."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    teeth = np.array(results['num_teeth'])
    
    # Fidelity vs teeth
    axes[0, 0].plot(teeth, results['fidelities'], 'o-', linewidth=2, markersize=8)
    axes[0, 0].set_xlabel('Number of Comb Teeth', fontsize=11)
    axes[0, 0].set_ylabel('Storage Fidelity', fontsize=11)
    axes[0, 0].set_title('Fidelity vs Comb Teeth Number', fontsize=12)
    axes[0, 0].grid(True, alpha=0.3)
    
    # Efficiency vs teeth
    axes[0, 1].plot(teeth, results['efficiencies'], 's-', 
                    linewidth=2, markersize=8, color='orange')
    axes[0, 1].set_xlabel('Number of Comb Teeth', fontsize=11)
    axes[0, 1].set_ylabel('Storage Efficiency', fontsize=11)
    axes[0, 1].set_title('Efficiency vs Comb Teeth Number', fontsize=12)
    axes[0, 1].grid(True, alpha=0.3)
    
    # Bandwidth vs teeth
    axes[1, 0].plot(teeth, np.array(results['bandwidths']) / 1e6, '^-', 
                    linewidth=2, markersize=8, color='green')
    axes[1, 0].set_xlabel('Number of Comb Teeth', fontsize=11)
    axes[1, 0].set_ylabel('Bandwidth (MHz)', fontsize=11)
    axes[1, 0].set_title('Bandwidth vs Comb Teeth Number', fontsize=12)
    axes[1, 0].grid(True, alpha=0.3)
    
    # Fidelity vs Bandwidth tradeoff
    axes[1, 1].plot(np.array(results['bandwidths']) / 1e6, results['fidelities'], 
                    'D-', linewidth=2, markersize=8, color='purple')
    axes[1, 1].set_xlabel('Bandwidth (MHz)', fontsize=11)
    axes[1, 1].set_ylabel('Storage Fidelity', fontsize=11)
    axes[1, 1].set_title('Fidelity-Bandwidth Tradeoff', fontsize=12)
    axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


if __name__ == "__main__":
    print("=" * 60)
    print("AFC Spectrum and Comb Teeth Analysis")
    print("=" * 60)
    
    # 1. Generate AFC spectra for different teeth numbers
    print("\n[1] Generating AFC spectra...")
    frequencies = np.linspace(-500e6, 500e6, 10000)  # ±500 MHz
    storage_time = 1e-3  # 1 ms
    comb_width = 1e6  # 1 MHz tooth width
    
    teeth_numbers = [5, 10, 20, 50]
    spectra = []
    labels = []
    
    for N in teeth_numbers:
        spectrum = afc_spectrum(frequencies, 2*np.pi/storage_time, comb_width, N)
        spectra.append(spectrum)
        labels.append(f'{N} teeth')
    
    plot_afc_spectrum(frequencies, spectra, labels, 
                     '/tmp/quantum-memory-sim/figures/afc_spectra.png')
    
    # 2. Simulate rephasing dynamics
    print("\n[2] Simulating rephasing dynamics...")
    t2_star = 1.0  # 1 s
    rephasing_results = []
    rephasing_labels = []
    
    for N in [10, 20, 50]:
        times, coherence = simulate_afc_rephasing(storage_time, t2_star, N)
        rephasing_results.append((times, coherence))
        rephasing_labels.append(f'{N} teeth')
    
    plot_rephasing_dynamics(rephasing_results, rephasing_labels, storage_time,
                           '/tmp/quantum-memory-sim/figures/afc_rephasing.png')
    
    # 3. Run comb teeth sweep
    print("\n[3] Running comb teeth sweep...")
    teeth_sweep = np.array([5, 10, 15, 20, 30, 50, 100])
    sweep_results = run_comb_teeth_sweep(teeth_sweep, storage_time=1e-3)
    
    plot_comb_teeth_sweep(sweep_results, 
                         '/tmp/quantum-memory-sim/figures/sweep_comb_teeth.png')
    
    # Save results
    with open('/tmp/quantum-memory-sim/data/sweep_comb_teeth.json', 'w') as f:
        json.dump(sweep_results, f, indent=2)
    print("\nResults saved to data/sweep_comb_teeth.json")
    
    # Print summary
    print("\n" + "=" * 60)
    print("Summary: Comb Teeth Optimization")
    print("=" * 60)
    print(f"{'Teeth':<10} {'Fidelity':<12} {'Efficiency':<12} {'Bandwidth (MHz)':<15}")
    print("-" * 60)
    for i, N in enumerate(sweep_results['num_teeth']):
        print(f"{N:<10} {sweep_results['fidelities'][i]:<12.4f} "
              f"{sweep_results['efficiencies'][i]:<12.4f} "
              f"{sweep_results['bandwidths'][i]/1e6:<15.2f}")
    
    print("\n" + "=" * 60)
    print("Analysis complete!")
    print("=" * 60)
