# Quantum Memory Simulation - Improvement Roadmap

Based on literature review from arXiv and leading journals (Nature, PRL, Quantum Science & Technology)

## Key References Found

### 1. Core AFC Theory
- **Afzelius et al. (2008)** - Original AFC protocol proposal
- **Taherizadegan et al. (2024)** - "Towards a Realistic Model for Cavity-Enhanced AFC" - *Quantum Sci. Technol.*
- **Zhang et al. (2025)** - "Provable optimality of the square-tooth AFC" - *J. Phys. A*

### 2. Experimental Benchmarks
- **Nature 2025** - "Solid-state temporally multiplexed quantum memory array" - 250 modes, 15.5 μs spin-wave storage
- **arXiv:2510.26870** - "Single-Photon-Level AFC Storage in Room Temperature Alkali Vapour" - 69% efficiency
- **arXiv:2508.01416** - "Erbium-doped fibre quantum memory" - Telecom wavelength

### 3. Advanced Theory
- **arXiv:2310.01205** - Non-Markovian master equations for quantum memory
- **arXiv:2406.00266** - MQME-D: Dissipation theory for quantum master equations

---

## Critical Gaps in Current Simulation

### ❌ Major Issues

1. **Two-level approximation insufficient**
   - Real AFC uses **three-level Lambda system**
   - Optical transition |g⟩ ↔ |e⟩ for absorption
   - Spin transition |e⟩ ↔ |s⟩ for long-term storage
   - Control π-pulses transfer between optical and spin states

2. **Missing photon wavepacket dynamics**
   - Current: Instantaneous state preparation
   - Reality: Photon wavepacket absorption with finite bandwidth
   - Need: Temporal/spectral mode matching with AFC structure

3. **No write-read cycle**
   - Current: Only "storage" phase simulated
   - Reality: Complete sequence is write → store → read
   - Write: Photon absorption creates collective excitation
   - Store: Transfer to spin state (AFC echo or spin-wave)
   - Read: Reverse process with control pulses

4. **Single atom vs ensemble**
   - Current: Single two-level system
   - Reality: Ensemble of ~10^6-10^12 atoms
   - Need: Collective enhancement, inhomogeneous broadening

5. **Missing cavity enhancement**
   - Reference: Taherizadegan (2024) shows cavity crucial for efficiency
   - Current model: Intrinsic efficiency only
   - Reality: Asymmetric optical cavity boosts efficiency

---

## Proposed Improvements

### Phase 1: Three-Level Lambda System (High Priority)

**New level structure:**
```
|e⟩ (excited state)     - short lifetime ~μs
   ↑ ↓ optical transition
|g⟩ (ground state)      - initial state
   ↑ ↓ spin transition (controlled)
|s⟩ (spin storage)      - long lifetime ~ms-s
```

**Master equation for 3-level system:**
```
dρ/dt = -i[H, ρ] + L_optical[ρ] + L_spin[ρ] + L_dephasing[ρ]
```

**Control pulses:**
- π-pulse on |e⟩ ↔ |s⟩ transfers excitation
- Enables on-demand readout beyond AFC echo time

### Phase 2: Photon Wavepacket Input (High Priority)

**Input field:**
- Gaussian temporal envelope: E(t) = E₀ exp(-t²/2τ²)
- Bandwidth Δω ~ 1/τ
- Must match AFC bandwidth (number of teeth × tooth spacing)

**Absorption dynamics:**
- Model as coupled atom-field system
- Or: Input-output theory with reflection/transmission

### Phase 3: Ensemble Model (Medium Priority)

**Inhomogeneous broadening:**
- Distribution of detunings: g(Δ)
- Creates AFC structure through spectral hole burning

**Collective enhancement:**
- OD = αL (optical depth)
- Efficiency η ~ 1 - exp(-OD/F) for forward recall
- η ~ [1 - exp(-OD/F)]² for backward recall

### Phase 4: Cavity Enhancement (Medium Priority)

**Cavity QED model:**
- Asymmetric cavity: R₁ ≈ 1, R₂ < 1
- Coupling g = d·E/ℏ
- Modified efficiency with Purcell enhancement

### Phase 5: Multi-Mode Extension (Lower Priority)

**Temporal multiplexing:**
- Multiple time bins in one AFC preparation
- Reference: Nature 2025 - 250 modes demonstrated

**Spectral multiplexing:**
- Multiple AFC structures with different storage times
- Requires broad inhomogeneous linewidth

---

## Implementation Priority

| Improvement | Difficulty | Impact | Priority |
|-------------|------------|--------|----------|
| 3-level Lambda system | Medium | High | 1 |
| Complete write-store-read cycle | Medium | High | 1 |
| Photon wavepacket input | High | High | 2 |
| Ensemble + inhomogeneous broadening | High | Medium | 3 |
| Cavity enhancement | High | Medium | 4 |
| Multi-mode | Very High | Medium | 5 |

---

## Expected Outcomes

After improvements:
- **More realistic efficiency predictions** (current: arbitrary; improved: OD-dependent)
- **Storage time extension** via spin-wave (current: μs; improved: ms-s)
- **Bandwidth analysis** matching experimental parameters
- **Quantitative comparison** with experimental papers

---

## Estimated Timeline

- Phase 1 (3-level + write-store-read): 1-2 weeks
- Phase 2 (photon wavepacket): 1-2 weeks
- Phase 3 (ensemble): 2-3 weeks
- Phase 4 (cavity): 1-2 weeks
- Total: 5-9 weeks for complete overhaul

---

## Alternative: Focused Narrow Contribution

Instead of full overhaul, could focus on:

**"Optimization of AFC comb structure for broadband photon storage"**
- Use existing code base
- Add parameter: tooth shape (square vs Lorentzian vs Gaussian)
- Reference: Zhang (2025) - square tooth optimality proof
- Novel contribution: numerical verification + bandwidth tradeoffs
- Timeline: 1-2 weeks
- Publication target: *Physical Review A* or *Quantum*
