# Can an exact count survive in a wave response?

Keep [the population question](../PROTOCOL.md) with 32,768 triples. Study
a snapshot whose three independent controls per position persist during
a read. Control delivery and matching the positions are outside the wave
medium. Prior counts and re-reading the controls are unavailable to the
receiver. No training or hardware measurement is planned.

Freeze the following tests before running the wave simulation.

1. Model a passive chain of complex amplitudes with nearest-neighbour
   coupling. A missing property detunes a site by 16 in coupling units.
   Use uniform amplitude decay 0.1. Test whether the number of collective
   frequencies in the central band equals the answer under static disorder.
2. Try to break an end measurement. Compare a single change behind two
   slabs with one and three detunings, six sites per slab. Seek a bound over
   all observation times, including measurements on both sides. A mere
   finite frequency scan cannot establish invisibility.
3. Try distributed observation. Use unit excitations on residue classes
   modulo 48, measuring their own return. Sample at multiples of pi/32.
   Use a four-term coherent sum squared, then a degree-19 majority
   polynomial to isolate a band. Require an absolute error certificate
   below half a count with adversarial 10^-6 error per normalized sample.
   A single wrong integer vetoes this readout.
4. Include all-clean, all-detuned, mixed, nearly identical and disordered
   states. Cross-check propagation against an independent small dense
   calculation. Include a failed control with a single uniform excitation.
   Record code and bounded-error assumptions even if a test fails.

The desired separation concerns spatial access. Always charge preparation,
aperture, elapsed time, precision, reset and readout separately. No speed,
energy or material claim follows from this experiment.
