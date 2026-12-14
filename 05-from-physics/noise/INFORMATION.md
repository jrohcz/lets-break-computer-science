# What if the machine keeps continuous state?

**Bound.** Do not assume a processor, a language, a storage medium, a symbol alphabet or a Gaussian channel. Assume a *classical* snapshot Z contains all input-dependent information that can still influence future answers. Past inputs are gone. The future observer can use fresh randomness independent of the original data. It can receive a prescribed assignment sequence and ask for the exact count. For **every** initial input and **every** such fixed sequence, require the final answer to be exact with probability at least 1−ε.

The starting input X consists of B=3N independent fair bits for the purpose of this lower bound. A system working for every input must work for this choice. No particular distribution is needed to specify the actual job.

## A count that reveals any original bit

Choose an original bit j at person i. Clear one property on every other person. Set the two other properties at i to one, leaving j alone. The sole possible qualifier is now i. The final count equals the original bit j. All N+1 assignments are independent of the original input. We are allowed to ask about any bit in a separate experiment starting from that snapshot. We never need to read them all in one experiment.

Thus Z supports a decoder of each bit with error at most ε. For any one bit the most likely answer given Z does at least as well as a randomized decoder. The error indicator and that answer determine the truth, so the conditional entropy of the bit is at most h₂(ε), where h₂ is binary entropy, for 0≤ε≤1/2. Subadditivity gives

    I(X;Z) = B − H(X|Z) ≥ B − Σⱼ H(Xⱼ|Z) ≥ B [1 − h₂(ε)].

For N=32,768 and ε=0.01 this is **90,361.7115… bits of mutual information**. It is not a statement that a physical device must have that many binary switches. All input-correlated auxiliary memory counts as part of Z. If future queries can take fresh measurements of the original material, a prior noisy readout alone is not a sufficient snapshot.

Even a horizon of just two assignments gives a related bound for a classical snapshot. For the same person, one hypothetical continuation sets two companions to one. Another clears a companion. The difference of the two answers is precisely the bit. There exist decoders of both answers from Z. A union bound gives bit error at most 2ε, yielding **84,399.8289…** at ε=0.01. This is a mathematical construction of a decoder from the assumed sufficient state. Physical cloning or two forcible resets of the device are unnecessary. This argument does not address unobserved quantum state.

## An explicit physical model changes the units

Take d real-valued signal modes U with average total squared amplitude at most dP. Read once through independent additive Gaussian noise of variance σ² per mode, independent of U and X, giving Z. Assume σ>0. Write K for the lower bound above. Data processing, maximum entropy of a Gaussian at fixed variance, subadditivity and concavity of the logarithm give

    K ≤ I(X;Z) ≤ I(U;Z) = h(Z)−h(noise) ≤ d/2 × log₂(1+P/σ²).

No quantization appears in the argument. Signal correlations cannot increase the upper bound. K in bits requires P/σ² ≥ 2^(2K/d)−1. For the long-horizon 99% case, one real coordinate would need roughly 544,032 dB of signal-to-noise ratio. With 32,768 coordinates the necessary average ratio is about 16.51 dB. These are necessary conditions under this read model. They are not sufficient designs. No finite signal power guarantees zero error on two or more alternatives under genuinely unbounded Gaussian noise.

The total squared signal divided by σ² is at least d(2^(2K/d)−1), exceeding 2K ln 2 for finite d and K>0. In an **illustrative** equal-capacitance voltage model with thermal noise variance kᵦT/C per sample, the stored mean signal energy Σ C E[Uᵢ²]/2 is therefore at least kᵦT K ln 2. At 300 K this gives about 2.59 × 10⁻¹⁶ joules. This number is conditional on the specified additive model. It is stored signal energy, unrelated to a measured energy per operation, an erasure cost or the efficiency of our FPGA. Different noise bandwidths, read times, repeated observations and correlated disturbances change the calculation.

## A second model uses the empirical tables directly

Treat each of the 60 write targets and its observed distribution of read indices as one row of a memoryless discrete channel. This is a fitted mathematical object. For the first table its Shannon capacity is between 3.54079646 and 3.54079648 bits per use. For the second it is between 3.51518362 and 3.51518363. These tiny intervals certify numerical precision for the tables. They provide no confidence interval for the underlying material. Finite sampling, address confounding, device variation and temporal correlations may matter much more.

To check the intervals, fix any positive input distribution p and form its output law q. Write Dᵢ = D(Wᵢ || q) for the relative entropy of a channel row to q in bits. Then

    Σᵢ pᵢDᵢ ≤ capacity ≤ maxᵢ Dᵢ.

The left side is achievable mutual information at p. For any other input distribution u, the average divergence from q equals I(u;W) plus the nonnegative divergence of its output law from q. That average is bounded by the maximum row divergence. [The program](information.py) finds approximate priors with a Blahut–Arimoto iteration and records rational [weights](weights.json). It verifies both sides independently of convergence, using integer lower bounds on logarithms and the negated lower bound for the reciprocal on the upper side. After exact power-of-two normalization each step squares the mantissa, truncating downward, extracts a binary digit, and renormalizes. Dropping the residual fractional logarithm can only reduce the lower bound.

There is no conflict with the [five-letter result](README.md). Arbitrarily small error on long independent blocks allows more information per use than zero error against **every** sequence of outputs in the support sets. See the [finite bound and a common-mode counterexample](RELIABILITY.md).

    python3 -B information.py
    python3 -B information.py --find > /tmp/observer-weights.json

The first command verifies the recorded prior and prints [the bounds](information.txt). The second is optional. Last digits of a newly optimized prior may vary across math libraries.

See [Shannon's 1948 paper](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x) for information-theoretic background. No recent change in an algebraic complexity exponent is needed for these conclusions.
