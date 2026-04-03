"""
AFC Comb Tooth Shape Optimization
==================================

Numerical verification of Zhang et al. (2025) optimality proof
and exploration of bandwidth-efficiency tradeoffs.

Reference: Zhang et al., "Provable optimality of the square-tooth 
atomic frequency comb quantum memory", J. Phys. A (2025)

Author: OpenClaw (AI Agent)
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import quad
from scipy.special import erf
from dataclasses import dataclass
from typing import Callable, Tuple, List
import json


@dataclass
class CombParameters:
    """Parameters defining an AFC comb structure."""
    period: float  # Comb period Δ (Hz)
    tooth_width: float  # Individual tooth width γ (Hz)
    max_absorption: float  # Peak absorption α_M
    background: float  # Background absorption α_bg
    num_teeth: int  # Number of teeth in comb


def square_tooth(omega: np.ndarray, center: float, width: float, 
                 height: float) -> np.ndarray:
    """
    Square tooth profile.
    
    α(ω) = height for |ω - center| < width/2, else 0
    
    This is the theoretically optimal shape (Zhang et al. 2025).
    """
    tooth = np.zeros_like(omega)
    mask = np.abs(omega - center) < width / 2
    tooth[mask] = height
    return tooth


def lorentzian_tooth(omega: np.ndarray, center: float, width: float,
                     height: float) -> np.ndarray:
    """
    Lorentzian tooth profile (most common in experiments).
    
    α(ω) = height × (γ/2)² / [(ω - ω₀)² + (γ/2)²]
    """
    gamma = width
    tooth = height * (gamma/2)**2 / ((omega - center)**2 + (gamma/2)**2)
    return tooth


def gaussian_tooth(omega: np.ndarray, center: float, width: float,
                   height: float) -> np.ndarray:
    """
    Gaussian tooth profile.
    
    α(ω) = height × exp[-(ω - ω₀)²/(2σ²)]
    where σ = width/(2√(2ln2)) for FWHM = width
    """
    sigma = width / (2 * np.sqrt(2 * np.log(2)))
    tooth = height * np.exp(-(omega - center)**2 / (2 * sigma**2))
    return tooth


def create_afc_comb(
    omega: np.ndarray,
    params: CombParameters,
    tooth_shape: Callable = square_tooth
) -> np.ndarray:
    """
    Create complete AFC comb spectrum.
    
    Args:
        omega: Frequency array (Hz)
        params: Comb parameters
        tooth_shape: Function defining individual tooth shape
    
    Returns:
        Absorption spectrum α(ω)
    """
    spectrum = np.ones_like(omega) * params.background
    
    # Create teeth centered around omega = 0
    half_range = params.num_teeth * params.period / 2
    centers = np.arange(-half_range, half_range, params.period)
    
    for center in centers:
        tooth = tooth_shape(omega, center, params.tooth_width, 
                           params.max_absorption - params.background)
        spectrum += tooth
    
    return spectrum


def calculate_fourier_coefficients(
    params: CombParameters,
    tooth_shape: Callable,
    n_harmonics: int = 10
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Calculate Fourier coefficients of the comb.
    
    For a periodic comb with period Δ, the efficiency depends on:
    η ∝ |F₋₁|² / F₀²
    
    where F₋₁ is the -1st Fourier coefficient and F₀ is the 0th.
    """
    # Integration over one period
    delta = params.period
    
    def integrand_real(omega, n):
        alpha = tooth_shape(np.array([omega]), 0, params.tooth_width, 
                           params.max_absorption)[0]
        return alpha * np.cos(2 * np.pi * n * omega / delta)
    
    def integrand_imag(omega, n):
        alpha = tooth_shape(np.array([omega]), 0, params.tooth_width,
                           params.max_absorption)[0]
        return alpha * np.sin(2 * np.pi * n * omega / delta)
    
    F_real = []
    F_imag = []
    
    for n in range(-n_harmonics, n_harmonics + 1):
        # Integrate over [-Δ/2, Δ/2]
        I_real, _ = quad(integrand_real, -delta/2, delta/2, args=(n,))
        I_imag, _ = quad(integrand_imag, -delta/2, delta/2, args=(n,))
        
        F_real.append(I_real / delta)
        F_imag.append(I_imag / delta)
    
    return np.array(F_real), np.array(F_imag)


def calculate_afc_efficiency(
    params: CombParameters,
    tooth_shape: Callable,
    optical_depth: float = 3.0,
    direction: str = 'backward'
) -> float:
    """
    Calculate AFC storage efficiency.
    
    Theory: η = [1 - exp(-d/F)]² for backward recall
            η = exp(-d/F) × [1 - exp(-d/F)]² for forward (with correction)
    
    where d is optical depth and F = Δ/γ is finesse.
    
    More accurate: Use Fourier coefficients
    η ∝ |F₋₁|² / F₀
    
    Args:
        params: Comb parameters
        tooth_shape: Tooth shape function
        optical_depth: Peak optical depth d
        direction: 'forward' or 'backward' recall
    
    Returns:
        Efficiency η (0-1)
    """
    # Calculate finesse
    finesse = params.period / params.tooth_width
    
    # Simple formula (approximate)
    if direction == 'backward':
        eta = (1 - np.exp(-optical_depth / finesse))**2
    else:  # forward
        # Forward recall has intrinsic 50% limit
        eta = 0.5 * (1 - np.exp(-2 * optical_depth / finesse))
    
    # Correction for tooth shape (using Fourier coefficients)
    F_real, F_imag = calculate_fourier_coefficients(params, tooth_shape, n_harmonics=1)
    n_center = len(F_real) // 2
    
    # -1st Fourier coefficient
    F_minus1 = np.sqrt(F_real[n_center - 1]**2 + F_imag[n_center - 1]**2)
    F_0 = F_real[n_center]  # 0th coefficient (average absorption)
    
    # Shape factor: how close to ideal square tooth
    if F_0 > 0:
        shape_factor = (F_minus1 / F_0) / (1/np.pi)  # normalized to square tooth
        eta *= shape_factor**2
    
    return min(eta, 0.95)  # Cap at 95%


def calculate_bandwidth(
    params: CombParameters,
    tooth_shape: Callable
) -> float:
    """
    Calculate memory bandwidth.
    
    Bandwidth ≈ N_teeth × tooth_spacing = N_teeth × Δ
    but limited by individual tooth bandwidth.
    """
    # Total spectral width covered by comb
    total_width = params.num_teeth * params.period
    
    # Effective bandwidth (FWHM of average tooth)
    omega = np.linspace(-params.period/2, params.period/2, 1000)
    tooth = tooth_shape(omega, 0, params.tooth_width, 1.0)
    
    # Find FWHM
    half_max = 0.5
    above_half = omega[tooth > half_max]
    if len(above_half) > 0:
        tooth_fwhm = above_half[-1] - above_half[0]
    else:
        tooth_fwhm = params.tooth_width
    
    # Total bandwidth is minimum of comb width and individual tooth
    bandwidth = min(total_width, params.num_teeth * tooth_fwhm)
    
    return bandwidth


def sweep_tooth_width(
    width_range: np.ndarray,
    params: CombParameters,
    tooth_shape: Callable
) -> dict:
    """
    Sweep tooth width and calculate efficiency-bandwidth tradeoff.
    """
    results = {
        'widths': width_range.tolist(),
        'efficiencies': [],
        'bandwidths': [],
        'finesses': []
    }
    
    for width in width_range:
        p = CombParameters(
            period=params.period,
            tooth_width=width,
            max_absorption=params.max_absorption,
            background=params.background,
            num_teeth=params.num_teeth
        )
        
        eta = calculate_afc_efficiency(p, tooth_shape)
        bw = calculate_bandwidth(p, tooth_shape)
        F = p.period / width
        
        results['efficiencies'].append(eta)
        results['bandwidths'].append(bw)
        results['finesses'].append(F)
    
    return results


def compare_tooth_shapes(
    omega: np.ndarray,
    params: CombParameters
) -> dict:
    """
    Compare different tooth shapes.
    """
    shapes = {
        'Square': square_tooth,
        'Lorentzian': lorentzian_tooth,
        'Gaussian': gaussian_tooth
    }
    
    results = {}
    
    for name, shape_func in shapes.items():
        # Single tooth
        tooth = shape_func(omega, 0, params.tooth_width, params.max_absorption)
        
        # Full comb
        comb = create_afc_comb(omega, params, shape_func)
        
        # Efficiency
        eta = calculate_afc_efficiency(params, shape_func)
        
        # Bandwidth
        bw = calculate_bandwidth(params, shape_func)
        
        results[name] = {
            'tooth': tooth,
            'comb': comb,
            'efficiency': eta,
            'bandwidth': bw
        }
    
    return results


def plot_tooth_comparison(omega: np.ndarray, params: CombParameters, 
                         filename: str):
    """Plot comparison of different tooth shapes."""
    results = compare_tooth_shapes(omega, params)
    
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    
    for idx, (name, data) in enumerate(results.items()):
        # Single tooth
        axes[0, idx].plot(omega / 1e6, data['tooth'], linewidth=2)
        axes[0, idx].set_title(f'{name} Tooth', fontsize=12)
        axes[0, idx].set_xlabel('Frequency (MHz)')
        axes[0, idx].set_ylabel('Absorption')
        axes[0, idx].grid(True, alpha=0.3)
        axes[0, idx].axhline(y=params.max_absorption/2, color='r', 
                            linestyle='--', alpha=0.5, label='50% max')
        
        # Full comb
        axes[1, idx].plot(omega / 1e6, data['comb'], linewidth=2)
        axes[1, idx].set_title(f'{name} Comb (N={params.num_teeth})', fontsize=12)
        axes[1, idx].set_xlabel('Frequency (MHz)')
        axes[1, idx].set_ylabel('Absorption')
        axes[1, idx].grid(True, alpha=0.3)
        
        # Add efficiency annotation
        axes[1, idx].text(0.05, 0.95, f'η = {data["efficiency"]:.3f}\nBW = {data["bandwidth"]/1e6:.1f} MHz',
                         transform=axes[1, idx].transAxes,
                         verticalalignment='top',
                         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_efficiency_bandwidth_tradeoff(results_dict: dict, filename: str):
    """Plot efficiency vs bandwidth for different tooth shapes."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    colors = {'Square': 'blue', 'Lorentzian': 'red', 'Gaussian': 'green'}
    markers = {'Square': 's', 'Lorentzian': 'o', 'Gaussian': '^'}
    
    for name, data in results_dict.items():
        widths = np.array(data['widths'])
        effs = np.array(data['efficiencies'])
        bws = np.array(data['bandwidths'])
        F = np.array(data['finesses'])
        
        # Efficiency vs bandwidth
        axes[0].plot(bws / 1e6, effs, marker=markers[name], 
                    color=colors[name], label=name, linewidth=2, markersize=6)
        
        # Efficiency vs finesse
        axes[1].plot(F, effs, marker=markers[name],
                    color=colors[name], label=name, linewidth=2, markersize=6)
    
    axes[0].set_xlabel('Bandwidth (MHz)', fontsize=12)
    axes[0].set_ylabel('Efficiency η', fontsize=12)
    axes[0].set_title('Efficiency-Bandwidth Tradeoff', fontsize=14)
    axes[0].legend(fontsize=11)
    axes[0].grid(True, alpha=0.3)
    
    axes[1].set_xlabel('Comb Finesse F = Δ/γ', fontsize=12)
    axes[1].set_ylabel('Efficiency η', fontsize=12)
    axes[1].set_title('Efficiency vs Finesse', fontsize=14)
    axes[1].legend(fontsize=11)
    axes[1].grid(True, alpha=0.3)
    axes[1].set_xscale('log')
    
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def verify_square_optimality(params: CombParameters, filename: str):
    """
    Verify Zhang et al. (2025) optimality proof.
    
    The theorem states that square tooth maximizes |F₋₁|/F₀
    for fixed period, width, and max absorption.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # Single tooth comparison
    omega = np.linspace(-params.period/2, params.period/2, 1000)
    
    shapes = {
        'Square': square_tooth,
        'Lorentzian': lorentzian_tooth,
        'Gaussian': gaussian_tooth
    }
    
    ratios = {}
    
    for name, shape_func in shapes.items():
        tooth = shape_func(omega, 0, params.tooth_width, params.max_absorption)
        
        # Calculate Fourier coefficients
        F_real, F_imag = calculate_fourier_coefficients(
            CombParameters(params.period, params.tooth_width, 
                          params.max_absorption, 0, 1),
            shape_func, n_harmonics=5
        )
        
        n_center = len(F_real) // 2
        F_minus1 = np.sqrt(F_real[n_center - 1]**2 + F_imag[n_center - 1]**2)
        F_0 = F_real[n_center]
        
        ratio = F_minus1 / F_0 if F_0 > 0 else 0
        ratios[name] = ratio
        
        axes[0].plot(omega / 1e6, tooth, linewidth=2, label=f'{name} (|F₋₁|/F₀ = {ratio:.3f})')
    
    axes[0].set_xlabel('Frequency (MHz)', fontsize=12)
    axes[0].set_ylabel('Absorption α(ω)', fontsize=12)
    axes[0].set_title('Tooth Shape Comparison\n(Zhang et al. 2025 Optimality)', fontsize=14)
    axes[0].legend(fontsize=10)
    axes[0].grid(True, alpha=0.3)
    
    # Bar chart of ratios
    names = list(ratios.keys())
    values = list(ratios.values())
    
    bars = axes[1].bar(names, values, color=['blue', 'red', 'green'], alpha=0.7)
    axes[1].set_ylabel('|F₋₁| / F₀', fontsize=12)
    axes[1].set_title('Fourier Coefficient Ratio\n(Higher is better for efficiency)', fontsize=14)
    axes[1].grid(True, alpha=0.3, axis='y')
    
    # Add values on bars
    for bar, val in zip(bars, values):
        height = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width()/2., height,
                    f'{val:.3f}', ha='center', va='bottom', fontsize=11)
    
    # Add theoretical maximum for square tooth
    theoretical_max = 1/np.pi
    axes[1].axhline(y=theoretical_max, color='k', linestyle='--', 
                   label=f'Theoretical max (square) = 1/π ≈ {theoretical_max:.3f}')
    axes[1].legend()
    
    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")
    
    return ratios


def run_full_analysis():
    """Run complete analysis."""
    print("=" * 70)
    print("AFC Comb Tooth Shape Optimization")
    print("Numerical Verification of Zhang et al. (2025)")
    print("=" * 70)
    
    # Base parameters (typical for rare-earth doped crystals)
    params = CombParameters(
        period=1e6,  # 1 MHz period
        tooth_width=0.2e6,  # 200 kHz width
        max_absorption=3.0,  # Optical depth ~3
        background=0.1,
        num_teeth=20
    )
    
    # 1. Compare tooth shapes
    print("\n[1] Comparing tooth shapes...")
    omega = np.linspace(-10e6, 10e6, 5000)  # ±10 MHz
    plot_tooth_comparison(omega, params, 
                         '/tmp/quantum-memory-sim/figures/tooth_shape_comparison.png')
    
    # 2. Verify optimality proof
    print("\n[2] Verifying Zhang et al. optimality proof...")
    ratios = verify_square_optimality(params,
                                     '/tmp/quantum-memory-sim/figures/optimality_verification.png')
    
    print("\nFourier coefficient ratios |F₋₁|/F₀:")
    for name, ratio in ratios.items():
        print(f"  {name:12s}: {ratio:.4f}")
    print(f"  Theoretical (square): {1/np.pi:.4f}")
    
    # 3. Efficiency-bandwidth tradeoff
    print("\n[3] Sweeping tooth width for efficiency-bandwidth tradeoff...")
    width_range = np.linspace(0.05e6, 0.5e6, 50)  # 50 kHz to 500 kHz
    
    sweep_results = {}
    for name, shape_func in [('Square', square_tooth), 
                             ('Lorentzian', lorentzian_tooth),
                             ('Gaussian', gaussian_tooth)]:
        results = sweep_tooth_width(width_range, params, shape_func)
        sweep_results[name] = results
    
    plot_efficiency_bandwidth_tradeoff(sweep_results,
                                      '/tmp/quantum-memory-sim/figures/efficiency_bandwidth_tradeoff.png')
    
    # 4. Summary statistics
    print("\n[4] Summary: Optimal configurations")
    print("-" * 70)
    print(f"{'Shape':<15} {'Max Efficiency':<15} {'Max Bandwidth':<15} {'Optimal Finesse':<15}")
    print("-" * 70)
    
    for name, data in sweep_results.items():
        effs = np.array(data['efficiencies'])
        bws = np.array(data['bandwidths'])
        F = np.array(data['finesses'])
        
        max_eff_idx = np.argmax(effs)
        max_bw_idx = np.argmax(bws)
        
        print(f"{name:<15} {effs[max_eff_idx]:<15.4f} {bws[max_bw_idx]/1e6:<15.2f} {F[max_eff_idx]:<15.1f}")
    
    # Save results
    with open('/tmp/quantum-memory-sim/data/tooth_shape_optimization.json', 'w') as f:
        json.dump({
            'parameters': {
                'period': params.period,
                'max_absorption': params.max_absorption,
                'background': params.background,
                'num_teeth': params.num_teeth
            },
            'fourier_ratios': ratios,
            'sweep_results': sweep_results
        }, f, indent=2)
    
    print("\n" + "=" * 70)
    print("Results saved to:")
    print("  - figures/tooth_shape_comparison.png")
    print("  - figures/optimality_verification.png")
    print("  - figures/efficiency_bandwidth_tradeoff.png")
    print("  - data/tooth_shape_optimization.json")
    print("=" * 70)
    
    return sweep_results, ratios


if __name__ == "__main__":
    results, ratios = run_full_analysis()
