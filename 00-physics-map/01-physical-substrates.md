# Physical Substrates and Limits of Computation

> Before asking which layers of modern computer science can be deleted, we have to establish what cannot be deleted: the physical laws governing state, transport, interaction, dissipation, noise, and measurement.

This document maps computation from first principles in physics, stripped of silicon CMOS, Boolean logic gates, global clocks, instruction set architectures, and von Neumann memory hierarchies. Its purpose is to separate **physical reality** from **theoretical models** and **historical engineering conventions** so downstream work in this project does not accidentally fight laws of nature - or mistake 1950s architectural conventions for laws of nature.

**Notation convention for numbers:** Throughout this map, directly measured laboratory or published chip figures are tagged `(cited)` with primary source context, while cross-architecture scaling ranges and back-of-the-envelope calculations are tagged `(est.)` for rough order-of-magnitude estimates.

---

## 1. Physical Primitives of Computation

Stripped of human software abstractions, **computation is a controlled physical evolution that maps a prepared initial physical configuration (or probability distribution over configurations) into a final measurable configuration (or distribution), such that the mapping embodies a desired mathematical relation.**

A physical system does not "execute instructions." It evolves under a Hamiltonian $H(t)$ while coupled to an environment (thermal bath, electromagnetic field, chemical reservoir, or measurement apparatus). Every computational substrate - whether a 3 nm FinFET processor, a photonic waveguide mesh, a reaction-diffusion soup, or a superconducting quantum chip - decomposes into six physical primitives.

### 1.1 State

**State** is the set of physical degrees of freedom capable of holding distinguishable configurations over the timescale required by the computation.

- **Microstate vs. macrostate:** Microscopic coordinates (individual electron positions, phonon modes) fluctuate uncontrollably at nonzero temperature. Computation almost always encodes information in *coarse-grained macrostates* (collective charge on a capacitor, magnetic domain orientation, optical mode amplitude/phase, molecular concentration) or in *protected quantum subspaces* (superconducting phase states, hyperfine atomic levels).
- **State stability mechanisms:**
  - *Metastable potential wells* (double-well potentials separated by an energy barrier $\Delta E \gg k_B T$, as in SRAM latches, ferromagnets, or phase-change chalcogenides).
  - *Dynamic attractors* (limit cycles, persistent currents in superconducting loops, self-sustaining chemical oscillations).
  - *Propagating wavepackets* (photons in waveguides, spin waves, acoustic pulses - here state and transport are fused; storage requires delay lines or resonators).
  - *Coherent superpositions* (amplitudes and relative phases in Hilbert space, valid only for times shorter than the decoherence time $T_2$).
- **Discrete vs. continuous manifolds:** Physics does not force binary states. A physical variable is naturally continuous (voltage, flux, field amplitude, concentration) or quantized on a discrete ladder (photon number, spin, charge quanta). Rounding a continuous variable into `{0, 1}` is an error-suppression strategy, not a physical primitive.

### 1.2 Transport

**Transport** is the spatial propagation of state or interaction influence from one physical locus to another.

- **Locality of physical law:** Fundamental interactions are local in spacetime (mediated by fields propagating at $v \le c$). For two distant degrees of freedom to interact conditionally, energy, charge, momentum, or field excitations must physically travel between them.
- **Transport regimes:**
  - *Diffusive / dissipative transport* (electrons in resistive metal interconnects, molecules diffusing in solution): propagation delay scales quadratically with distance ($\tau \propto L^2 / D$ or $\tau \propto R C \propto L^2$).
  - *Ballistic / wave transport* (photons in optical fibers, electromagnetic waves on impedance-matched transmission lines, ballistic electrons): delay scales linearly with distance ($\tau = n L / c$), limited by dispersion, attenuation, and diffraction.
- **The geometry and wiring tax:** In any 3D physical volume of radius $R$, the number of computational elements can scale as volume ($R^3$), whereas communication bandwidth out of that volume scales only as surface area ($R^2$, or cross-sectional area in a waveguide bundle). Planar 2D chips suffer an even steeper routing bottleneck (empirically captured by Rent's rule). Across almost all modern electronic hardware, **moving state across space costs $10^2\text{-}10^4\times$ more energy and latency than transforming it locally.**

### 1.3 Transformation and Nonlinear Interaction

**Transformation** is the physical coupling by which one or more state variables conditionally alter other state variables.

- **Why linear physics alone cannot perform universal computation:** Suppose a substrate only implements linear operators (such as passive optical beam splitters, linear resistors/capacitors, or free wave propagation). By superposition, any composition of linear transformations $L_k \cdots L_2 L_1 x$ collapses into a single linear map $M x$. Linear systems can execute massive parallelism (e.g., matrix-vector multiplication or Fourier transforms in a single pass), but they cannot:
  1. Perform conditional branching or logical completeness (e.g., NAND/AND/XOR cannot be realized by linear maps without nonlinear readout or thresholding).
  2. Restore degraded signals (noise accumulates additively through cascaded stages instead of being compressed back onto valid state manifolds).
  3. Implement nontrivial iterative feedback without blowing up or decaying exponentially.
- **Physical origins of nonlinearity:** Universal computation requires either *intrinsic material/dynamical nonlinearity* or *measurement-induced nonlinearity* (e.g., square-law photodetection $I \propto |E|^2$ or projective quantum measurement):
  - *Semiconductors:* Exponential carrier injection over a potential barrier ($I \propto e^{q V / k_B T}$ via Fermi-Dirac / Boltzmann statistics) and channel pinch-off.
  - *Superconductors:* Josephson sinusoidal current-phase relation ($I = I_c \sin \phi$).
  - *Photonics:* Kerr effect ($\chi^{(3)}$ refractive index shift $\Delta n = n_2 I$), saturable absorbers, electro-optic modulation, or optical-electrical-optical (O-E-O) conversion. Weak intrinsic optical nonlinearities at low photon counts remain the core bottleneck of all-optical computing.
  - *Chemistry / Biology:* Law of mass action (bimolecular reaction rate $r = k [A][B]$), cooperative binding (Hill functions), and enzyme saturation (Michaelis-Menten kinetics).
  - *Magnetism:* Exchange interactions, magnetic anisotropy energy barriers, and Landau-Lifshitz-Gilbert spin precession.
  - *Quantum mechanics:* Anharmonic potentials (e.g., Josephson junctions isolating two levels in a transmon), dipolar/Coulomb interactions between qubits, and non-unitary measurement backaction.

### 1.4 Energy, Work, Heat, and Reversibility

Computing systems are open thermodynamic machines operating far from equilibrium.

- **Free energy, not energy, drives computation:** Energy is conserved; what gets consumed is *free energy* ($F = U - T S$), converting low-entropy ordered work (from a power supply, laser, or chemical fuel like ATP) into high-entropy heat dumped into a thermal bath at temperature $T$.
- **Logical vs. physical reversibility:**
  - *Microscopic reversibility:* Underlying Hamiltonian dynamics (classical Liouville's theorem and quantum unitarity) preserve phase-space volume and von Neumann entropy.
  - *Logical irreversibility:* Mapping two distinct input macrostates to one output macrostate (e.g., `RESET` to 0, or two-input `AND`) contracts the logical state space. Because microscopic phase-space volume is conserved, the compressed logical entropy must be exported into microscopic bath degrees of freedom as heat ($\Delta Q \ge T \Delta S_{\text{env}}$).
  - *Physical irreversibility (finite-time dissipation):* Even a logically reversible operation dissipates heat if driven rapidly against friction/resistance. Charging a capacitor $C$ to voltage $V$ abruptly through resistance $R$ dissipates $\frac{1}{2} C V^2$ regardless of $R$. Ramping the supply adiabatically over time $\tau \gg R C$ reduces dissipation to:
    $$E_{\text{diss}} \approx \left(\frac{R C}{\tau}\right) C V^2$$
    illustrating a deep physical trade-off: **speed costs entropy.**
- **Intrinsic vs. wall-plug energy:** Evaluating a physical substrate solely by device-level switching energy is misleading whenever the substrate requires a cold bath. By the Carnot bound, extracting heat $Q_C$ from a cold stage at $T_C$ into room temperature $T_H$ requires a minimum thermodynamic work multiplier of $(T_H - T_C)/T_C$ ($\approx 70\times$ at $4.2\text{ K}$; $\approx 2 \times 10^4\times$ at $15\text{ mK}$). Real cryocoolers operate far below Carnot efficiency, imposing practical wall-plug multipliers of $\sim 500\text{-}1000\times$ at $4.2\text{ K}$ (est.) and $\sim 10^8\text{-}10^9\times$ at $10\text{-}20\text{ mK}$ (est.).

### 1.5 Noise and Fluctuations

No real physical system is noiseless. Fluctuations arise from thermal agitation (Johnson-Nyquist noise, Brownian motion), discrete carrier statistics (electronic and optical shot noise), material defects ($1/f$ flicker noise, charge traps, conductance drift), and quantum zero-point fluctuations / decoherence.

- **Noise as an enemy (deterministic paradigm):** If computation is defined as following a single exact state trajectory, noise causes bit flips or analog drift. Suppressing error rate $p_{\text{err}} \propto \exp(-\Delta E / k_B T)$ to digital reliability levels ($< 10^{-15}$ per gate-second) forces energy barriers $\Delta E \gtrsim 35\text{-}100\,k_B T$ even before accounting for fan-out, device mismatch, and timing margins.
- **Noise as a computational resource (stochastic/thermodynamic paradigm):** Many hard computational problems (Bayesian inference, Boltzmann/Gibbs sampling, combinatorial optimization, generative diffusion, reinforcement exploration) *require* entropy injection. In CMOS, we spend huge energy first suppressing physical noise to build deterministic bits, and then burn thousands of deterministic instructions running pseudo-random number generators (PRNGs) to re-synthesize fake noise. Thermodynamic and stochastic substrates instead harvest native thermal or quantum fluctuations directly as the sampling engine.

### 1.6 Readout and Measurement

A computation does not finish when the internal physical state settles; it finishes when a **macroscopically stable, copyable, downstream-usable record** is extracted.

- **Measurement is an amplification and transduction problem:** Microscopic or low-energy physical states (a single photon, a millivolt analog current, a flux quantum, a transmon microwave phase shift) must be amplified to cross a macroscopic threshold (e.g., digital memory, actuator, or human-readable output) without backaction destroying the signal.
- **The peripheral/transduction wall:** Across nearly every post-CMOS analog, photonic, memristive, and quantum architecture, **readout and input transduction dominate the total energy, area, and latency budget.** An analog crossbar or photonic mesh can execute matrix-vector multiplication at femtojoules per MAC, only to spend picojoules per sample converting digital inputs to analog signals (DAC) and analog outputs back to digital bits (ADC). Any substrate map that omits readout cost produces fantasy benchmarks.

---

## 2. Taxonomy of Physical Computational Substrates

The table below compares digital silicon CMOS against nine distinct physical computational paradigms (splitting quantum gate-model and quantum annealing because their physics, noise sensitivity, and computational power differ fundamentally).

**Reading the energy column carefully:** Where possible, *intrinsic core energy* (at the physical device) is separated from *system/wall-plug energy* (including memory movement, ADC/DAC, lasers, or cryogenics).

| Paradigm | State Carrier | Energy per Op / Move | Speed / Latency | Intrinsic Parallelism | Role of Noise | Maturity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Digital Silicon CMOS** (baseline) | Charge on gate/wire capacitance (voltage basins) | **Op:** 8b int mult ~0.2 pJ at 45 nm (cited: Horowitz 2014); ~10-50 fJ at 3-5 nm (est.). **Move:** SRAM ~0.1-1 pJ/bit (est.); DRAM ~20 pJ/bit at 45 nm (cited: Horowitz 2014), HBM3 ~3-7 pJ/bit (est.) | ~10-100 ps gate delay; 1-5 GHz clock; ~10-100 ns DRAM latency (est.) | Moderate (spatial SIMD/systolic grids; constrained by 2D wiring & power density) | Pure enemy (suppressed by $10^3\text{-}10^5\,k_B T$ barriers & voltage margins) | Industrial hegemony (trillion-transistor scale) |
| **2. Photonic / Wave-Interference** (MZI meshes, micro-rings, diffractive) | Optical field amplitude, phase, polarization, wavelength | **Core:** ~0.1-10 fJ/MAC optical domain at high fan-out (est.). **System:** dominated by laser efficiency (~10-30%) + DAC/ADC (~0.1-10 pJ/sample, est.) | Speed of light in medium (~5-12 ps/mm); multi-GHz modulation (est.) | Extreme for linear ops (wavelength-division multiplexing + spatial modes + 3D free-space diffraction) | Enemy (shot noise, phase drift, thermal detuning limit effective precision to ~4-8 bits, est.) | Commercial prototypes & niche optical interconnects / AI accelerators |
| **3. Analog / Memristive Crossbars** (RRAM, PCM, Flash, capacitive IMC) | Nonvolatile conductance state / trapped charge; current sum via Kirchhoff's law | **Core:** ~1-100 fJ/MAC in-array (est.). **Move:** weight stationary (near-zero weight fetch). **System:** ADC/DAC dominates (~0.5-5 pJ/sample, est.); NVM writes ~1-100 pJ (est.) | ~10-100 ns array settle time; slow NVM write (ns-us) (est.) | High spatial 2D matrix-vector parallelism ($O(N^2)$ ops in $O(1)$ array pass) | Enemy for exact math (conductance drift, cycle variability, IR drop cap precision ~4-8b); tolerable in ML inference | Research chips & early edge-AI commercial silicon |
| **4. Thermodynamic / Stochastic / p-bit** (low-barrier s-MTJ, analog Langevin/Ising) | Fluctuating magnetization, coupled oscillator phase, or noisy capacitor voltage | **Core:** ~1-100 fJ per stochastic flip/update (est.). **System:** depends on coupling network (crossbar/CMOS routing) | ~1 ns - 1 ms natural fluctuation time (tunable by barrier height; Borders et al. 2019 demonstrated ms-scale s-MTJs, cited; ns-scale s-MTJs demonstrated in lab, est.) | High (asynchronous massively parallel sampling of coupled energy landscapes) | **Primary computational resource** ($k_B T$ drives Markov-chain / Langevin exploration) | Lab demonstrations (8-p-bit to ~10^3-spin prototypes) & early startups |
| **5a. Superconducting: Dissipative (RSFQ / SFQ)** | Quantized magnetic fluxon ($\Phi_0 = h/2e \approx 2.07 \times 10^{-15}\text{ Wb}$) in Josephson junctions | **Core:** ~0.1-1 aJ ($10^{-19}\text{-}10^{-18}\text{ J}$) per JJ switch at 4.2 K (cited: Likharev & Semenov 1991 / SFQ reviews). **Wall-plug:** multiply by ~500-1000x cryocooler factor -> ~0.1-1 fJ/op (est.) | ~1-5 ps JJ switching; 20-100+ GHz practical clocks (up to ~770 GHz T-flip-flop, cited: Chen et al. 1999) | Low-to-moderate (large device footprint ~um scale, sparse RAM density, flux trapping limits integration) | Enemy (thermal activation & flux noise at 4.2 K; requires magnetic shielding) | Niche prototypes (cryogenic digital processors, quantum control interfaces) |
| **5b. Superconducting: Adiabatic (AQFP)** | Direction of superconducting current / magnetic flux in double-well Josephson parametron | **Core:** ~10-100 zJ ($10^{-20}\text{-}10^{-19}\text{ J}$) per gate at 4.2 K (cited: Takeuchi et al. 2013/2019). **Wall-plug:** ~10-100 aJ/op after ~500-1000x cryocooling (est.) | ~1-10 GHz AC clock (slower than RSFQ because switching must remain adiabatic, est.) | Low-to-moderate (large inductor footprints, low memory density) | Enemy (must maintain barrier > thermal energy at 4.2 K during hold) | Research prototypes (~10^4-10^5 JJ scale demonstrated) |
| **6. Spintronic / Magnonic** (STT/SOT-MRAM, domain wall, spin waves) | Electron spin polarization, magnetization vector, or collective magnon phase/amplitude | **Core:** ~10-500 fJ per MTJ switch (est.); magnon wave propagation ~aJ-fJ (est.). **Move:** spin diffusion length is short (nm-um), limiting long-range pure spin transport | ~0.5-10 ns magnetic switching; GHz magnon frequencies (est.) | High in nonvolatile memory arrays; wave-interference parallelism in magnonics | Dual: enemy in deterministic MRAM; resource in low-barrier stochastic p-bits | MRAM in commercial production; all-spin logic & magnonics remain early lab |
| **7. Molecular / DNA / Chemical Reaction Networks (CRNs)** | Molecular species concentrations, base-pair sequences, conformational states | **Core:** ~10-100 $k_B T$ ($\sim 10^{-19}\text{ J}$) per reaction event (est., chemical free energy). **System:** synthesis, pipetting, and fluorescence/sequencing readout dominate by many orders of magnitude | Seconds to hours per logic layer (diffusion & hybridization limited; e.g., Qian & Winfree 2011, cited) | Astronomical ($10^{12}\text{-}10^{18}$ molecules reacting concurrently in microliters) | Dual: enemy for deterministic circuits (leak reactions); resource for stochastic CRNs & biological evolution | Lab demonstrations (DNA strand displacement, molecular storage, biosensors) |
| **8. Neuromorphic Event-Driven** (asynchronous digital & mixed-signal analog) | Discrete spikes (timing/rate) + analog membrane voltages/conductances or local digital SRAM weights | **Core:** ~1-30 pJ per synaptic event (TrueNorth ~26 pJ/SOP cited: Merolla et al. 2014; Loihi 2 & analog cores ~0.1-10 pJ/SOP, est.). Near-zero idle power when sparse | ~us-ms biological timescales (or 10^3-10^4x accelerated in analog BrainScaleS, cited/est.); ns local routing | High sparse asynchronous event-driven parallelism (no global clock needed) | Tolerated or exploited (analog mismatch, stochastic spiking, sparse coding) | Research & early commercial edge chips (Loihi 2, BrainScaleS, SpiNNaker, SynSense) |
| **9a. Quantum: Gate-Model** (transmons, trapped ions, neutral atoms, photonics) | Complex probability amplitudes in $2^n$-dimensional Hilbert space | **Core:** meaningless in isolation. **Wall-plug:** ~10-50 kW per system (cryo/lasers/RF control, est.); logical ops require $10^2\text{-}10^4\times$ QEC physical overhead (est.) | ~10-100 ns gates (superconducting) to ~1-100 us (ions/atoms) (est.); ms-s coherence windows | Exponential Hilbert-space amplitude interference (useful *only* for structured interference algorithms, not brute-force parallel search) | Fatal enemy (decoherence $T_1, T_2$, gate infidelity, leakage; requires active QEC below threshold) | NISQ & early fault-tolerant demonstrations (~10^2-10^3 physical qubits, first logical qubit error-suppression demos) |
| **9b. Quantum: Annealing / Adiabatic** (coupled flux qubits) | Ground state of a programmable transverse-field Ising Hamiltonian | **Wall-plug:** ~10-25 kW cryogenics + control per chassis (est.) | ~1 us - 10 ms per anneal schedule (est.) | Collective quantum tunneling + thermal relaxation across coupled spin graphs (sparse physical connectivity) | Hybrid: thermal bath breaks strict adiabaticity, creating a coupled quantum-thermal sampler | Commercial cloud systems (~5,000+ sparse physical qubits); quantum speedup over tuned classical heuristics remains problem-dependent and contested |

### 2.1 Four Structural Lessons from the Taxonomy

1. **No substrate beats CMOS simultaneously on density, nonlinearity, memory integration, and room-temperature maturity.** Post-CMOS devices win only on *specific physical primitives* (e.g., photonics on linear transport + WDM; crossbars on weight-stationary matrix products; p-bits on thermal sampling; AQFP on cryogenic switching energy; gate-model quantum on structured interference problems like factoring or Hamiltonian simulation).
2. **Every analog or non-electronic substrate hits the transduction wall.** The moment you insert a photonic chip or memristive array inside a digital von Neumann loop, ADC/DAC and host memory transfers can erase 90-99% of the core advantage. To unlock non-CMOS physics, the *representation and algorithm* must stay inside the native physical medium across many computational steps.
3. **Cold substrates must pay Carnot rent.** Any sub-$k_B T_{\text{300K}}$ energy claim measured at $4.2\text{ K}$ or $15\text{ mK}$ must be multiplied by practical refrigeration overhead before comparing against room-temperature substrates for energy efficiency (cryogenics can still win if the goal is raw speed, quantum coherence, or extreme cooling-stage efficiency at massive scale).
4. **CMOS's real bottleneck is not switching physics - it is spatial separation.** A 3 nm transistor switch uses tens of femtojoules; fetching its operands from off-package DRAM costs tens of picojoules. Modern computing is thermodynamically dominated by *wire charging and architectural data shuffling*, not computation itself.

---

## 3. Catalog of "Hard" Physical Limits - With Epistemic Certainty Tags

Discussions of fundamental computing limits routinely mix experimentally confirmed laws of physics, model-dependent theoretical bounds, and silicon engineering heuristics. Below, every major limit is assigned an explicit epistemic tag:

- **`[EMPIRICAL]`** - Directly observed and quantitatively verified in controlled physical experiments.
- **`[THEORY-MODEL]`** - Deduced mathematically from current physical theory, contingent on explicit modeling assumptions that may not hold outside the model's domain.
- **`[ENGINEERING-CONVENTION]`** - An architectural or fabrication heuristic routinely misquoted as a law of physics.

Where a famous "limit" is `[EMPIRICAL]` in one narrow regime but `[THEORY-MODEL]` or `[ENGINEERING-CONVENTION]` when extrapolated to all computation, both components are explicitly separated.

### 3.1 Landauer's Principle

- **Statement & Formula:** Logically erasing one bit of information (resetting a system with two equally probable states to a single known state) in contact with a single thermal reservoir at temperature $T$ dissipates a minimum average heat:
  $$E_{\text{erase}} \ge k_B T \ln 2 \approx 2.87 \times 10^{-21}\text{ J} \approx 2.87\text{ zJ} \quad (\text{at } T = 300\text{ K})$$
- **Epistemic Tag:**
  - **`[EMPIRICAL]`** for quasi-static erasure of a single physical bit in a canonical thermal bath. Directly confirmed in colloidal optical traps (Bérut et al., *Nature* 2012; Jun, Gavrilov & Bechhoefer, *PRL* 2014) and room-temperature single-domain nanomagnets (Hong et al., *Science Advances* 2016).
  - **`[THEORY-MODEL]`** when generalized as a universal lower bound on *all computation*.
- **Hidden Assumptions of the Model:**
  1. The computation is *logically irreversible* (performs state-space merging / bit erasure).
  2. The erased bit is initially uncorrelated with the rest of the universe (if correlated with a reference memory, conditional entropy $H(X|Y) < 1$ bit allows erasure at lower or even negative net work cost via information-to-work extraction).
  3. The system exchanges entropy exclusively as *heat* with a single equilibrium thermal bath at fixed $T$ (rather than dumping entropy into another conserved quantity like angular momentum / spin reservoir, or using a non-equilibrium bath).
  4. Erasure is quasi-static ($\tau \to \infty$); finite-time erasure incurs additional protocol-dependent dissipation scaling roughly as $O(1/\tau)$.

### 3.2 Thermal Noise Floor ($k_B T$)

- **Statement & Formula:** In thermal equilibrium at temperature $T$, each quadratic classical degree of freedom holds average thermal energy $\frac{1}{2} k_B T$ ($k_B T \approx 4.14 \times 10^{-21}\text{ J} \approx 25.9\text{ meV}$ at $300\text{ K}$). A resistor $R$ generates Johnson-Nyquist voltage noise power spectral density:
  $$S_V(f) = 4 k_B T R \quad (\text{for } h f \ll k_B T)$$
  Over a capacitance $C$, the integrated RMS thermal voltage noise is $\sqrt{k_B T / C}$, independent of $R$.
- **Epistemic Tag:**
  - **`[EMPIRICAL]`** for equilibrium thermal agitation and Johnson-Nyquist / $k_B T / C$ noise across electronic, mechanical, and chemical systems.
  - **`[ENGINEERING-CONVENTION]`** for the frequently cited corollary that "room-temperature logic requires $\sim 10^3\text{-}10^5\,k_B T$ per switching event."
- **Hidden Assumptions / Convention Breakdown:**
  - The $10^3\text{-}10^5\,k_B T$ figure assumes deterministic bit-exact switching with error probabilities $< 10^{-15}$, steep fan-out noise margins, fixed global $V_{dd}$, and thermionic transistor operation at $300\text{ K}$ (where the Boltzmann subthreshold swing is $S = (k_B T / q) \ln 10 \approx 60\text{ mV/decade}$). None of those constraints are forced by $k_B T$ alone if the system tolerates stochasticity, operates adiabatically, or abandons thermionic barriers.

### 3.3 Causal Propagation Limit ($c$) vs. Diffusive RC Interconnect Delay

These two limits are routinely conflated in computer architecture discussions, yet they sit in opposite epistemic categories.

- **3.3a Causal Speed Limit ($v \le c/n$)**
  - **Formula:** Information cannot propagate faster than $c \approx 2.998 \times 10^8\text{ m/s}$ in vacuum ($\approx 3.34\text{ ps/mm}$), or $c/n$ in a medium of refractive index $n$ ($\approx 4.8\text{ ps/mm}$ in silica, $\approx 11.6\text{ ps/mm}$ in silicon at $1550\text{ nm}$).
  - **Epistemic Tag:** **`[EMPIRICAL]`** (special relativity and electrodynamics; verified across particle physics, astronomy, and high-speed metrology).
- **3.3b Planar RC Wire Delay ($\tau_{RC} \propto L^2$)**
  - **Formula:** For a distributed resistive-capacitive interconnect of length $L$, resistance per unit length $r$, and capacitance per unit length $c_w$:
    $$\tau_{RC} \approx \frac{1}{2} r c_w L^2$$
    As wire cross-section shrinks in advanced CMOS nodes, $r$ rises sharply (compounded by grain-boundary and surface electron scattering), causing wire latency to dominate gate delay.
  - **Epistemic Tag:** **`[ENGINEERING-CONVENTION]`** (often disguised as fundamental physics!).
  - **Why it is convention, not fundamental law:** Quadratic $L^2$ scaling is a property of *thin, lossy, diffusive metallic wires*. Optical waveguides, free-space beams, impedance-matched low-loss transmission lines, and superconducting microstrips propagate signals ballistically with linear delay $\tau \propto L$.

### 3.4 Quantum Speed Limits: Bremermann, Margolus-Levitin, and Mandelstam-Tamm

- **Statement & Formula:** A closed quantum system evolving unitarily under a time-independent Hamiltonian with mean energy above ground state $E = \langle H \rangle - E_0$ and energy standard deviation $\Delta E$ requires a minimum time $\tau_{\perp}$ to evolve from an initial state $|\psi(0)\rangle$ to an *orthogonal* (perfectly distinguishable) state $|\psi(\tau_{\perp})\rangle$:
  $$\tau_{\perp} \ge \max\left(\frac{\pi \hbar}{2 E}, \; \frac{\pi \hbar}{2 \Delta E}\right)$$
  The first term is the **Margolus-Levitin (1998)** bound; the second is the **Mandelstam-Tamm (1945)** bound. This gives a maximum orthogonal transition rate $\nu_{\max} \le \frac{2 E}{\pi \hbar} = \frac{4 E}{h} \approx 6.04 \times 10^{33}\text{ ops/s}$ per joule of dynamical excitation energy. Setting $E = m c^2$ for 1 kg of matter gives Lloyd's "ultimate laptop" ceiling $\approx 5.4 \times 10^{50}\text{ ops/s}$ (4x higher than **Bremermann's 1962** estimate $m c^2 / h \approx 1.36 \times 10^{50}\text{ bits/(s}\cdot\text{kg)}$).
- **Epistemic Tag:** **`[THEORY-MODEL]`** (mathematically proven within unitary non-relativistic quantum mechanics; Bremermann's mass-energy extrapolation additionally imports $E = m c^2$ without specifying how rest mass becomes accessible excitation energy).
- **Hidden Assumptions of the Model:**
  1. Computation is counted strictly as transitions between *mutually orthogonal* quantum states (ignoring continuous, non-orthogonal state evolution).
  2. The system is isolated and evolves under a time-independent Hamiltonian (driven open systems can exchange energy with external fields).
  3. For the Bremermann/Lloyd mass ceiling, 100% of rest-mass energy $m c^2$ is assumed convertible into accessible dynamical excitation energy $\langle H \rangle - E_0$ (in ordinary condensed matter, nuclear rest mass is frozen out; only eV-scale electronic/vibrational excitations participate, reducing the practical excitation budget by $\sim 10^{-9}\text{-}10^{-10}$).
  4. Ignores spatial locality: concentrating enough energy in a small radius triggers gravitational collapse (black hole formation).

### 3.5 Bekenstein Bound (and Holographic Entropy Bound)

- **Statement & Formula:** The maximum thermodynamic or information entropy $S$ (in bits, $I = S / (k_B \ln 2)$) that can be contained inside a spherical region of radius $R$ with total mass-energy $E$ is bounded by:
  $$S \le \frac{2 \pi k_B R E}{\hbar c} \implies I \le \frac{2 \pi R E}{\hbar c \ln 2} \approx 2.58 \times 10^{43} \cdot M[\text{kg}] \cdot R[\text{m}] \text{ bits}$$
  Combined with gravitational stability ($R \ge 2 G M / c^2$, the Schwarzschild radius), the maximum information scales not with volume ($R^3$) but with boundary surface area $A = 4\pi R^2$: $I \le \frac{A}{4 \ell_P^2 \ln 2}$ (the holographic bound, where $\ell_P \approx 1.62 \times 10^{-35}\text{ m}$ is the Planck length).
- **Epistemic Tag:** **`[THEORY-MODEL]`** (derived by Bekenstein 1981 from black hole thermodynamics and the generalized second law, later refined via Casini's QFT proof and Bousso's covariant entropy bound; zero direct experimental tests near saturation).
- **Hidden Assumptions of the Model:**
  1. Semiclassical gravity and the generalized second law of black hole thermodynamics hold across all scales.
  2. Weakly self-gravitating, isolated, bounded spherical system in asymptotically flat spacetime.
  3. No breakdown of unitarity or ultraviolet quantum-gravity anomalies that alter state counting.
  - *Practical calibration:* Ordinary solid matter sits roughly 20+ orders of magnitude below the Bekenstein bound; this is an absolute cosmological horizon, not a near-term engineering wall.

### 3.6 Shot Noise and the Standard Quantum Limit (SQL)

- **Statement & Formula:** Counting $N$ independent, uncorrelated discrete quanta (electrons or coherent-state photons) obeys Poisson statistics with standard deviation $\sigma_N = \sqrt{N}$, yielding a signal-to-noise ratio:
  $$\text{SNR}_{\text{SQL}} = \sqrt{N}$$
  Thus achieving $B$ bits of effective analog precision ($\text{SNR} \gtrsim 2^B$) with uncorrelated quanta requires $N \gtrsim 4^B$ quanta per sample - an **exponential energy cost in bit precision.**
- **Epistemic Tag:**
  - **`[EMPIRICAL]`** for Poissonian shot noise in uncorrelated electron currents and coherent laser beams (Schottky 1918; routinely measured in photodetectors, CMOS image sensors, and mesoscopic junctions).
  - **`[THEORY-MODEL]`** when treated as an unbreakable quantum precision floor.
- **Hidden Assumptions of the Model:**
  1. Quanta arrive independently and without quantum correlations (coherent/classical states).
  2. Using squeezed states or multipartite entanglement breaks the $1/\sqrt{N}$ SQL down toward the **Heisenberg limit** ($\sigma \propto 1/N$, reducing quanta needed for $B$ bits from $4^B$ to $2^B$), already demonstrated empirically in squeezed-light gravitational-wave interferometers (LIGO) and atomic clocks. However, quantum squeezing degrades rapidly under optical/thermal loss, making it fragile inside high-loss computing hardware.

### 3.7 Thermodynamic Cost of Precision and Clocking

- **Statement & Formula:** Maintaining regular timekeeping or precise currents in an autonomous microscopic system requires continuous entropy production. Two closely related theoretical results formalize this:
  - **Thermodynamic Uncertainty Relation (TUR)** (Barato & Seifert, *PRL* 2015): For any time-integrated current $J$ in a continuous-time Markovian non-equilibrium steady state with total entropy production $\Sigma$:
    $$\frac{\text{Var}(J)}{\langle J \rangle^2} \ge \frac{2 k_B}{\Sigma}$$
  - **Thermodynamic Clock Bound** (Erker et al., *PRX* 2017): For an autonomous thermal clock, the accuracy $\mathcal{N}$ (expected number of ticks before drifting by one tick period) is bounded linearly by the entropy dissipated per tick:
    $$\mathcal{N} \le \frac{\Delta S_{\text{tick}}}{2 k_B}$$
- **Epistemic Tag:**
  - **`[EMPIRICAL]`** in the classical mesoscopic autonomous regime: Pearson et al. (*PRX* 2021) directly measured a nanomechanical membrane clock and confirmed linear scaling between clock accuracy and heat dissipated per tick.
  - **`[THEORY-MODEL]`** as a universal bound across all possible timekeeping substrates.
  - **`[ENGINEERING-CONVENTION]`** for *chip-wide synchronous global clocking* (distributing a rigid H-tree phase reference across billions of transistors is a human design simplification for reasoning about timing closure, not a physical requirement of computation).
- **Hidden Assumptions of the Model:**
  1. Autonomous, time-homogeneous Markovian dynamics obeying local detailed balance.
  2. Incoherent classical tick transitions (coherent quantum oscillations and non-Markovian / periodically driven dynamics can violate the classical TUR bound, achieving higher precision per unit entropy at the cost of quantum coherence maintenance).

### 3.8 Bonus Audit: Two Famous "Walls" That Are Not Fundamental Physics

To keep the boundary razor-sharp, two constraints often treated like laws of nature deserve explicit demotion:

| Frequently Cited "Wall" | Epistemic Tag | Reality Check |
| :--- | :--- | :--- |
| **Boltzmann Tyranny** ($60\text{ mV/dec}$ subthreshold swing at $300\text{ K}$) | **`[THEORY-MODEL]`** (device-specific) | Applies strictly to *thermionic emission* of carriers over a single potential barrier in a MOSFET. Tunneling FETs, negative-capacitance gates, electromechanical relays, and superconducting switches bypass the $60\text{ mV/dec}$ slope entirely. |
| **Von Neumann Memory Wall** (bandwidth/energy gap between CPU and RAM) | **`[ENGINEERING-CONVENTION]`** | Pure artifact of physically separating compute logic from bulk storage across a narrow off-chip bus. In-memory analog crossbars, 3D-stacked compute-near-memory, neuromorphic local-synapse grids, and reaction-diffusion media dissolve this separation physically. |

---

## 4. Where Even Our Physics Map Might Be Wrong

A first-principles map is only honest if it attacks its own foundations. Below, for every major `[THEORY-MODEL]` limit (and for the structural framing of Section 1 itself), we ask:

> **What hidden assumption would have to fail or be sidestepped to route around this limit?**

### 4.1 Routing Around Landauer's Principle ($k_B T \ln 2$ per Bit)

- **Hidden assumption to sidestep:** That computation must be *logically irreversible* (erasing intermediate states into a single thermal bath at fixed $T$).
- **Physical routes around it:**
  1. **Reversible and adiabatic computation:** Using logically bijective primitives (Fredkin/Toffoli gates, Bennett uncomputation) driven adiabatically over time $\tau$, energy per operation can drop arbitrarily below $k_B T \ln 2$ in the $\tau \to \infty$ limit. The price shifts from *energy per op* to *spacetime volume* (holding garbage/ancilla states until uncomputed and running slower).
  2. **Entropy currency swapping (Vaccaro-Barnett trade-off):** Landauer's bound assumes entropy is paid in *energy* ($dQ = T dS$). In systems with multiple conserved quantities (e.g., spin / angular momentum reservoirs), entropy can in principle be exported into a non-energy conserved quantity, reducing heat dissipation below $k_B T \ln 2$ at the expense of depleting spin polarization.
  3. **Exploiting correlations / quantum conditional entropy:** If a subsystem is correlated or entangled with an ancilla memory, its conditional entropy can be less than 1 bit (or even negative in the quantum regime), allowing erasure with reduced or net-negative heat dissipation while consuming the correlation resource.

### 4.2 Routing Around the Deterministic Thermal Floor ($10^3\text{-}10^5\,k_B T$ per Op)

- **Hidden assumption to sidestep:** That "correct computation" means producing a **single deterministic, bit-exact trajectory** with near-zero failure probability at every micro-step.
- **Physical routes around it:**
  1. **Redefining the output as a probability distribution:** For inference, sampling, optimization, and generative modeling, the target mathematical object is a distribution $p(x)$ or a low-energy manifold, not an exact integer. Operating devices near $\Delta E \sim 1\text{-}10\,k_B T$ turns thermal agitation from an error source into the computational engine (thermodynamic computing, Langevin circuits, p-bits).
  2. **Non-equilibrium steady states (NESS) and noise-tolerant attractors:** Biological brains operate at $\sim 20\text{ W}$ despite unreliable, noisy synapses ($\sim 10\text{-}50\%$ failure rates at single vesicles) by encoding information in distributed population codes and fault-tolerant attractor dynamics rather than brittle single-wire voltages.
  3. **Probabilistic error-correcting representations:** Moving error correction out of individual transistor barriers and up into global representational redundancy (coding theory / expander graphs / continuous vector hyperdimensions) allows individual physical elements to operate far closer to $k_B T$.

### 4.3 Routing Around Planar $RC$ Delay and 2D Wiring Bottlenecks

- **Hidden assumption to sidestep:** That communication between computational nodes must travel through thin, resistive 2D metal wires.
- **Physical routes around it:**
  1. **3D volumetric integration + wave-based nonlocal coupling:** Free-space optical diffraction, multimode waveguides, and shared electromagnetic/acoustic cavities allow $O(N^2)$ all-to-all linear couplings in 3D space without physical point-to-point wires.
  2. **The real remaining constraint:** Even if you delete copper wires, 3D volumetric computing hits two harder physical walls: (a) the **diffraction limit** ($\sim \lambda / 2$ per spatial mode in optics), and (b) **thermal flux removal** - heat generated in a volume $R^3$ must escape through surface area $R^2$ (unless the computation is nearly reversible or sparse/intermittent).

### 4.4 Routing Around Bremermann / Margolus-Levitin Quantum Speed Limits

- **Hidden assumption to sidestep:** That one "computational operation" requires rotating a physical system all the way to a *mutually orthogonal* quantum state, and that speed is measured by discrete sequential steps.
- **Physical routes around it:**
  1. **Continuous non-orthogonal evolution:** Analog and continuous-variable quantum/classical systems compute along smooth phase-space trajectories where tiny, non-orthogonal displacements carry continuous information (bounded instead by signal-to-noise / Fisher information rather than discrete orthogonal flips).
  2. **Algorithmic leverage over Hilbert space:** Margolus-Levitin bounds the *rate of orthogonal state transitions*, not the *classical complexity class* of the mapping implemented by those transitions. A single coherent interference evolution (e.g., Shor's algorithm or quantum simulation) can solve a problem in polynomial orthogonal steps that would require exponential orthogonal steps on a classical computer - routing around the *effective* computational limit without violating the physical transition rate bound.
  3. **Open / driven dynamics:** Strongly coupled driven systems can transiently exceed closed-system energy bounds defined solely on the subsystem's bare Hamiltonian, because the driving field supplies interaction energy.

### 4.5 Routing Around Shot Noise and the Standard Quantum Limit ($N \propto 4^B$)

- **Hidden assumption to sidestep:** That computation requires high bit precision ($B = 32$ or $64$) encoded in a single analog channel of uncorrelated quanta.
- **Physical routes around it:**
  1. **Logarithmic / radix / residue encoding (why digital won in the first place):** Splitting one 32-bit number into 32 separate 1-bit channels drops the quanta cost from $O(4^{32}) \approx 10^{19}$ quanta to $O(32 \times 4^1) \approx 10^2$ quanta! This is a crucial reality check for analog enthusiasts: **for high precision, digital radix decomposition exponentially beats single-channel analog under shot noise.** Analog only wins in the *low-to-moderate precision regime* ($B \lesssim 4\text{-}8$ bits), where $4^B$ stays small and peripheral ADC/DAC overhead is amortized across massive fan-in.
  2. **Quantum squeezing / entanglement:** Pushing precision from $1/\sqrt{N}$ toward the Heisenberg $1/N$ limit via squeezed light or entangled spins (viable in low-loss metrology; still speculative for dense general computing).

### 4.6 Routing Around the Thermodynamic Cost of Clocking and Precision (TUR)

- **Hidden assumption to sidestep:** That computation requires a *global synchronous clock* or autonomous Markovian ticks with tight temporal variance.
- **Physical routes around it:**
  1. **Asynchronous, event-driven, and delay-insensitive computation:** Eliminating the global clock removes the massive entropy cost of synchronizing distant physical regions. Computation advances only when physical causal events arrive (neuromorphic spikes, self-timed pipelines, chemical reaction completions).
  2. **Coherent quantum / underdamped oscillators:** Systems with high quality factor $Q$ (quartz crystals, optical cavities, coherent quantum oscillators) store phase in coherent inertial/electromagnetic modes rather than overdamped Markovian hops, dramatically lowering entropy per tick compared to the classical overdamped TUR bound.

### 4.7 Routing Around the Bekenstein / Holographic Bound

- **Hidden assumption to sidestep:** Semiclassical gravity + local bounded equilibrium volume.
- **Honest verdict:** Unlike the limits above, there is **no known physical or engineering route around the Bekenstein/holographic bound** within accepted physics (short of radical new quantum-gravity phenomenology or non-standard spacetime topologies). However, because condensed matter operates $> 20$ orders of magnitude below this ceiling, it does not constrain any conceivable terrestrial or planetary computing architecture.

### 4.8 Meta-Critique: Where Our Own Section 1 Taxonomy Might Be Wrong

Section 1 decomposed computation into six neat boxes: *State, Transport, Transformation, Energy, Noise, Readout*. That decomposition is itself subtly biased by modular engineering thinking.

In genuinely non-von-Neumann physical media - **solitons, reaction-diffusion fields, active metamaterials, biological morphogenesis, and continuous physical reservoir computers** - those primitives refuse to stay separated:
- A traveling soliton *is simultaneously* state, transport, and nonlinear interaction.
- In a physical neural network or equilibrium propagation circuit (Scellier & Bengio 2017; Stern et al. 2021), local energy relaxation *is* both forward inference and gradient-based learning, eliminating the separation between "execution" and "training."
- If a post-human compiler targets raw coupled physical dynamics directly, forcing the substrate into discrete "memory," "wire," and "gate" abstractions may be the very human UX tax we are trying to dismantle.

---

## 5. Open Questions for Adversarial Critique

To test whether this map holds up under fire, here are the five sharpest, falsifiable questions a hostile physicist or hardware engineer should use to try to break it.

### Question 1: Is Analog / Continuous Computing Fundamentally Doomed Above ~8 Bits by Shot Noise + Thermal Noise?
- **Target in this map:** Sections 1.5, 2, 3.6, and 4.5 (the claim that binary rounding is human UX, tempered by the shot-noise scaling $N \propto 4^B$).
- **Adversarial challenge:** If achieving $B$ bits of precision in an analog physical variable requires energy scaling as $\Omega(4^B)$ (from $k_B T / C$ thermal noise and $\sqrt{N}$ shot noise), while digital radix representation scales as $O(B)$, then isn't **discretization into small-radix symbols (binary/ternary) a mathematical consequence of thermodynamics and information theory**, rather than "human UX"?
- **Falsification test:** Demonstrate either (a) a room-temperature analog or hybrid continuous-variable substrate that achieves $> 12\text{ ENOB}$ effective precision per scalar operation at lower total system energy (including readout) than a 3 nm digital CMOS equivalent on a nontrivial iterative workload, OR (b) prove that practically relevant workloads (e.g., neural reasoning, control, PDE solving) can be executed end-to-end with $\le 6\text{ bits}$ internal analog precision without ever triggering catastrophic error accumulation or digital re-normalization.

### Question 2: Does the Transduction Wall (ADC/DAC + Memory I/O) Kill Every Post-CMOS Co-Processor Unless the Whole Stack Leaves Digital?
- **Target in this map:** Sections 1.6 and 2.1.
- **Adversarial challenge:** Photonic, memristive, and thermodynamic accelerators routinely claim $10\text{-}1000\times$ core energy advantages, yet end-to-end system benchmarks often collapse to parity with tuned digital CMOS once DACs, ADCs, laser wall-plug efficiency, calibration, and SRAM/DRAM staging are counted.
- **Falsification test:** Measure wall-plug energy per *end-to-end solved problem instance* (not core fJ/MAC) for a photonic, memristive, or thermodynamic system against a state-of-the-art digital ASIC on the same accuracy/quality target. If no non-CMOS room-temperature system achieves $\ge 10\times$ wall-plug advantage without keeping $> 100$ consecutive nonlinear layers fully native (zero digital round-trips), then piecemeal hardware substitution fails and only full-stack native physics survives.

### Question 3: Can Computing *With* Thermal Noise Actually Beat Digital CMOS on Real-World Non-Synthetic Workloads?
- **Target in this map:** Sections 1.5, 2 (p-bit / thermodynamic row), and 4.2.
- **Adversarial challenge:** Native thermal noise produces cheap *unstructured* local fluctuations, whereas hard real-world inference and optimization problems require navigating rugged, frustrated energy landscapes with long-range couplings. In practice, building programmable, dense, low-noise *coupling networks* between p-bits costs far more energy and silicon area than generating the random bits themselves - and modern digital PRNGs (e.g., xoshiro/Philox) cost only a few picojoules.
- **Falsification test:** Build or simulate with realistic interconnect parasitics a programmable thermodynamic/p-bit solver with dense arbitrary couplings (not restricted to nearest-neighbor 2D grids) and benchmark wall-plug energy-to-solution against a custom digital CMOS ASIC running cluster Monte Carlo / parallel tempering on standard hard instances (e.g., MAX-SAT, Bayesian posterior sampling, or diffusion denoising).

### Question 4: Does Reversible / Adiabatic Computing Hit an Unbeatable Spacetime-Volume Wall Before It Matters?
- **Target in this map:** Sections 1.4 and 4.1.
- **Adversarial challenge:** Bypassing Landauer's $k_B T \ln 2$ limit via adiabatic/reversible logic requires slowing down switching ($E \propto 1/\tau$) and storing intermediate state history to uncompute garbage bits. Because real devices suffer *static leakage power* (subthreshold leakage in CMOS, cryocooler static heat load in AQFP), slowing down increases integrated leakage energy per operation, creating a strict minimum energy point far above $k_B T \ln 2$ - while exploding chip area and memory footprint.
- **Falsification test:** Derive and experimentally validate the total *active + static + uncomputation-memory* wall-plug energy-delay-area product ($E \cdot D \cdot A$) of a reversible/adiabatic processor versus an irreversible baseline across leakage rates. Identify the exact leakage/cooling threshold below which adiabaticity produces a net system-level win rather than a net loss.

### Question 5: When a Machine Compiler Targets Continuous Coupled Physics Directly (Deleting Gates, Clocks, and Wires), Is Verification Still Tractable?
- **Target in this map:** Section 4.8 and the overarching two-layer thesis (formal invariants on top, raw physics on bottom).
- **Adversarial challenge:** Digital abstraction (clean clocks, static timing analysis, Boolean state machines) did not exist *only* for human working memory; it also made **formal verification, composability, and fault isolation mathematically decidable or tractable**. Once you compile directly into continuous, noisy, nonlinear, non-separable physical fields (analog circuits, reaction-diffusion media, optical cavities), small manufacturing variations or temperature shifts can induce chaotic bifurcations. Checking invariants on arbitrary continuous nonlinear dynamical systems is undecidable in general (and PSPACE/EXPTIME-hard even for bounded approximations).
- **Falsification test:** Take a concrete non-trivial specification with hard safety invariants (e.g., a feedback controller or cryptographic/protocol filter), compile it directly to a noisy continuous analog or physical dynamical substrate without digital gate abstractions, and attempt to construct a **machine-checkable formal proof** (e.g., via Lyapunov/barrier certificates or verified interval reachability) that holds across realistic physical manufacturing tolerances and thermal noise. If proof complexity explodes faster than the physical efficiency gain, then discrete abstraction layers are load-bearing for *machines*, not just primates.
