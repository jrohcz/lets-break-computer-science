# The same single-cell errors can permit very different machines

**Conditional mathematics.** This is a deliberately controlled comparison between two channels constructed from [measured index histograms](../rram/README.md). Neither channel has been established as the law of either chip. In particular we have no evidence for independent errors, applicability of every write setting to every address, stable long-term behavior or the extra contamination probability below.

Take one of the two empirical tables. Each of the 60 possible write settings x has a conditional frequency distribution W(y|x) over the 65 read indices 0 through 64. Suppose a read returns a uniform index with probability δ and otherwise draws from W. Set δ = 1/100 for the main comparison.

**Independent replacements.** For either empirical table, use its contaminated channel independently across positions. There exists a common code and decoder storing the 98,304 bits of our world using 32,768 positions. The probability of *any* error in the whole restored state is at most **2⁻²⁶** for each input and either table. This is an existence result for a single snapshot. Decoding as specified below would involve an impractical number of alternatives.

**Shared replacement event.** Keep exactly the same conditional distribution at every position. With probability δ the entire snapshot is now replaced by independent uniform indices, unrelated to the stored input. Otherwise draw from the uncontaminated table. Even with unlimited positions, some input has failure probability at least **δ(1−2⁻⁹⁸³⁰⁴)** for restoring the full world. On the shared event, under a uniform input no decoder can guess it with probability above 2⁻⁹⁸³⁰⁴. Average failure lower-bounds the worst case. Even the much simpler job of answering just one prescribed yes/no property incurs at least δ/2 on some input if both answers are possible and no other information survives.

Marginal error curves alone therefore cannot establish a system's reliability. An experiment should measure *joint* faults in space and time, including common disruptions. Independent sampling of a measured histogram cannot answer that question.

## Finite proof for the independent model

The argument is a version of [Gallager's random coding bound](https://doi.org/10.1109/TIT.1965.1053730) with an unknown choice between two transition matrices, followed by expurgation.

Write V₁ and V₂ for the two contaminated channels. Pick a block of b positions. It carries 3b bits. First draw M = 2^(3b+1) independent candidate codewords, with each letter drawn uniformly from all 60 write targets. Use a decoder that maximizes the product likelihood over both the codeword and the two possible tables. It needs no device identifier. Count a tie with an incorrect message as a possible error.

For ρ = 1/r in (0,1] and s = 1/(1+ρ), define

    Aᵢ(y) = (1/60) Σₓ Vᵢ(y|x)^s
    Bᵢ = Σᵧ Aᵢ(y)^(1+ρ)
    B = max(B₁,B₂).

For the true message m and true device i, fix the candidate wrong device j, which can equal i. Use Vᵢ⁽ᵇ⁾ for a product likelihood. If some wrong message l would win with device j, its likelihood is at least the true one. Thus at received vector y the contribution of this event to the error is bounded by

    Vᵢ⁽ᵇ⁾(y|Xₘ)^s × [Σ_{l≠m} Vⱼ⁽ᵇ⁾(y|Xₗ)^s]^ρ.

On the event this is at least the true likelihood, since s(1+ρ)=1. Else the contribution is zero. Average over the random codewords. Independence of Xₘ from competitors and concavity of the ρ power upper-bound the sum over y by

    (M−1)^ρ [Σᵧ Aᵢ(y) Aⱼ(y)^ρ]^b ≤ (M−1)^ρ B^b.

The last step is Hölder with exponents 1+ρ and (1+ρ)/ρ. Sum the bound over the two possible true devices and the two rival devices. There is a codebook with message-average sum of errors at most 4(M−1)^ρ B^b. Discard at most half the candidates whose sum exceeds twice that value. Keep exactly 2^(3b) survivors. Restricting the decoder to survivors cannot increase the error event. Each surviving message, for either device, now has error at most 8 × 2^((3b+1)/r) × B^b.

Reuse this code over N/b groups and take a union bound for all groups. No independence across groups is needed for this last step. Inside a group the product transition law is essential. For N=32,768, b=2,048 and r=8 the result is below 2⁻²⁶. A full input-dependent codebook is excluded. The common, fixed codebook may be enormous. The calculation does not supply an efficient encoder, local updates or a physical error-correcting implementation. It also does not model writing over noisy prior state.

## Reproducible certificate

[certificate.py](certificate.py) uses integers to round each power and each sum upwards. The ceiling unit is 2⁻⁴⁰. For δ=1/100 the two upper numerators are 831,487,220,362 and 838,353,323,566. The final inequality is checked after raising both sides to the r-th power with integer arithmetic. The decimals in the [log](finite.txt) are only for display.

    python3 -B certificate.py

The other block sizes and contamination rates in the log show how quickly the conditional bound can weaken. A bound of one is inconclusive. The 1% in this section is a chosen contamination probability, distinct from the rate at which an eight-symbol read decoder fails or a target probability of an incorrect aggregate.
