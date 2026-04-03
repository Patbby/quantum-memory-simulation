"""
Visualization and Analysis Tools for Quantum Memory Simulation
===============================================================

Generate publication-quality figures for research paper.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import json


def plot_coherence_decay(times: np.ndarray, coherence: np.ndarray, 
                         T2: float, output_file: str = None):
    """
    Plot coherence decay over time with exponential fit.
    
    Args:
        times: Time array (s)
        coherence: Coherence array |ρ₀₁|
        T2: Dephasing time for reference
        output_file: Path to save figure
    """
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Plot coherence
    ax.semilogy(times * 1e3, coherence, 'b-', linewidth=2, label='Simulation')
    
    # Exponential fit
    from scipy.optimize import curve_fit
    def exp_decay(t, A, tau):
        return A * np.exp(-t / tau)
    
    try:
        popt, _ = curve_fit(exp_decay, times, coherence, p0=[1, T2])
        fitted = exp_decay(times, *popt)
        ax.semilogy(times * 1e3, fitted, 'r--', linewidth=2, 
                    label=f'Fit: τ = {popt[1]*1e3:.2f} ms')
    except:
        pass
    
    # Reference lines
    ax.axhline(y=1/np.e, color='k', linestyle=':', alpha=0.5, label='1/e')
    
    ax.set_xlabel('Time (ms)', fontsize=12)
    ax.set_ylabel('Coherence |ρ₀₁|', fontsize=12)
    ax.set_title('Quantum Memory Coherence Decay', fontsize=14)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    if output_file:
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {output_file}")
    return fig


def plot_fidelity_vs_storage_time(storage_times: np.ndarray, 
                                  fidelities: np.ndarray,
                                  output_file: str = None):
    """
    Plot fidelity as function of storage time.
    
    Args:
        storage_times: Array of storage times (s)
        fidelities: Array of fidelities
        output_file: Path to save figure
    """
    fig, ax = plt.subplots(figsize=(8, 6))
    
    ax.semilogx(storage_times * 1e3, fidelities, 'bo-', markersize=8, linewidth=2)
    ax.axhline(y=0.9, color='r', linestyle='--', label='F = 0.9 threshold')
    
    ax.set_xlabel('Storage Time (ms)', fontsize=12)
    ax.set_ylabel('Fidelity', fontsize=12)
    ax.set_title('Storage Fidelity vs Storage Time', fontsize=14)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_ylim([0, 1.05])
    
    plt.tight_layout()
    if output_file:
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {output_file}")
    return fig


def plot_parameter_sweep(results: dict, output_file: str = None):
    """
    Create multi-panel plot for parameter sweep results.
    
    Args:
        results: Dictionary from run_parameter_sweep()
        output_file: Path to save figure
    """
    param_values = np.array(results['param_values'])
    fidelities = np.array(results['fidelities'])
    efficiencies = np.array(results['efficiencies'])
    
    fig = plt.figure(figsize=(12, 8))
    gs = GridSpec(2, 2, figure=fig)
    
    # Fidelity
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(param_values, fidelities, 'b-o', markersize=8, linewidth=2)
    ax1.set_xlabel(results['param_name'], fontsize=11)
    ax1.set_ylabel('Fidelity', fontsize=11)
    ax1.set_title('Fidelity vs Parameter', fontsize=12)
    ax1.grid(True, alpha=0.3)
    ax1.set_ylim([0, 1.05])
    
    # Efficiency
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.plot(param_values, efficiencies, 'g-s', markersize=8, linewidth=2)
    ax2.set_xlabel(results['param_name'], fontsize=11)
    ax2.set_ylabel('Efficiency', fontsize=11)
    ax2.set_title('Efficiency vs Parameter', fontsize=12)
    ax2.grid(True, alpha=0.3)
    ax2.set_ylim([0, 1.05])
    
    # Combined
    ax3 = fig.add_subplot(gs[1, :])
    ax3.plot(param_values, fidelities, 'b-o', markersize=8, linewidth=2, label='Fidelity')
    ax3.plot(param_values, efficiencies, 'g-s', markersize=8, linewidth=2, label='Efficiency')
    ax3.set_xlabel(results['param_name'], fontsize=11)
    ax3.set_ylabel('Metric Value', fontsize=11)
    ax3.set_title('Performance Metrics vs Parameter', fontsize=12)
    ax3.legend(fontsize=10)
    ax3.grid(True, alpha=0.3)
    ax3.set_ylim([0, 1.05])
    
    plt.suptitle(f'Parameter Sweep: {results["param_name"]}', fontsize=14, y=1.00)
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {output_file}")
    return fig


def plot_bloch_sphere_trajectory(rhos: np.ndarray, times: np.ndarray,
                                  output_file: str = None):
    """
    Plot quantum state trajectory on Bloch sphere (2D projection).
    
    Args:
        rhos: Density matrices
        times: Time array
        output_file: Path to save figure
    """
    # Calculate Bloch vector components
    sx = np.array([2 * np.real(rho[0, 1]) for rho in rhos])
    sy = np.array([2 * np.imag(rho[0, 1]) for rho in rhos])
    sz = np.array([rho[1, 1] - rho[0, 0] for rho in rhos])
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # 3D trajectory projection (x-z plane)
    ax1 = axes[0]
    scatter = ax1.scatter(sx, sz, c=times * 1e3, cmap='viridis', s=20)
    ax1.plot(sx, sz, 'k-', alpha=0.3, linewidth=1)
    ax1.set_xlabel('σx', fontsize=12)
    ax1.set_ylabel('σz', fontsize=12)
    ax1.set_title('Bloch Sphere Trajectory (x-z plane)', fontsize=12)
    ax1.set_xlim([-1.2, 1.2])
    ax1.set_ylim([-1.2, 1.2])
    ax1.axhline(y=0, color='k', linestyle='-', alpha=0.2)
    ax1.axvline(x=0, color='k', linestyle='-', alpha=0.2)
    circle = plt.Circle((0, 0), 1, fill=False, linestyle='--', color='gray')
    ax1.add_patch(circle)
    ax1.set_aspect('equal')
    plt.colorbar(scatter, ax=ax1, label='Time (ms)')
    
    # Components over time
    ax2 = axes[1]
    ax2.plot(times * 1e3, sx, 'r-', linewidth=2, label='⟨σx⟩')
    ax2.plot(times * 1e3, sy, 'g-', linewidth=2, label='⟨σy⟩')
    ax2.plot(times * 1e3, sz, 'b-', linewidth=2, label='⟨σz⟩')
    ax2.set_xlabel('Time (ms)', fontsize=12)
    ax2.set_ylabel('Expectation Value', fontsize=12)
    ax2.set_title('Bloch Vector Components', fontsize=12)
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    if output_file:
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {output_file}")
    return fig


def generate_summary_report(results_files: list, output_file: str = 'summary.txt'):
    """
    Generate a text summary report of all simulations.
    
    Args:
        results_files: List of JSON result files
        output_file: Path to save summary
    """
    with open(output_file, 'w') as f:
        f.write("Quantum Memory Simulation Summary Report\n")
        f.write("=" * 60 + "\n\n")
        
        for result_file in results_files:
            with open(result_file, 'r') as rf:
                data = json.load(rf)
            
            f.write(f"\nParameter Sweep: {data['param_name']}\n")
            f.write("-" * 40 + "\n")
            f.write(f"Parameter range: {min(data['param_values']):.2e} to {max(data['param_values']):.2e}\n")
            f.write(f"Max fidelity: {max(data['fidelities']):.4f}\n")
            f.write(f"Max efficiency: {max(data['efficiencies']):.4f}\n")
    
    print(f"Summary report saved to {output_file}")


if __name__ == "__main__":
    # Example: Load and plot simulation data
    try:
        data = np.load('/tmp/quantum-memory-sim/data/example_simulation.npz')
        times = data['times']
        rhos = data['rhos']
        coherence = data['coherence']
        
        # Generate plots
        plot_coherence_decay(times, coherence, T2=1.0,
                            output_file='/tmp/quantum-memory-sim/figures/coherence_decay.png')
        
        plot_bloch_sphere_trajectory(rhos, times,
                                     output_file='/tmp/quantum-memory-sim/figures/bloch_trajectory.png')
        
        print("\nFigures generated successfully!")
        
    except FileNotFoundError:
        print("Run quantum_memory.py first to generate simulation data.")
