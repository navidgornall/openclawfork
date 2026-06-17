# Horn Acoustics Reference

Core theory behind the horn design calculations in this skill.

## Why Horns?

A horn is an acoustic transformer: it matches the high-impedance small-area piston (driver cone)
to the low-impedance large-area air load. Benefits:
- **Efficiency**: 6–20 dB higher than direct radiator for same electrical input
- **Pattern control**: Tractrix/conical horns control directivity predictably
- **Extended bass**: Long horn path can reinforce bass below the driver's natural Fs

## Horn Types

### Exponential Horn
Cross-section grows as: **S(x) = S₀ · e^(mx)**

Where:
- S₀ = throat area (= driver Sd)
- m = flare constant = 2π·fc / c (c = 343 m/s)
- x = distance along horn axis

**Cutoff frequency fc**: below fc, the horn cannot propagate sound and presents near-zero
radiation resistance. Above fc, efficiency increases toward the mouth.

**Minimum mouth area**: Sm ≥ c² / (4π·fc²) — smaller mouths cause ripple in the passband.

### Tractrix Horn
Derived from the tractrix curve. The radius r at position x follows:
- x(θ) = r₀ · [cos θ + ln(tan(θ/2))]
- r(θ) = r₀ · sin θ

Properties:
- Theoretically zero internal reflections (perfectly phase-coherent)
- Better off-axis dispersion than exponential at the same cutoff
- Used in Klipsch K-402, TAD horns, vintage Western Electric designs

### Conical Horn
Simple flare from throat to mouth. Low efficiency but very wide dispersion.
Not used for bass; common for HF horns at > 2 kHz.

## Front-Loaded Horn (Klipsch Heritage)

```
[Driver] → [Throat] → [Exponential Horn Path] → [Mouth]
```

The driver fires directly into the horn throat. The horn path is folded inside a cabinet
to achieve a practical enclosure size.

### Klipsch Bass Bin Proportions (La Scala reference)
- Throat area ≈ driver Sd (855 cm² for K-33-E)
- Mouth area ≈ 0.72 m² (85 × 85 cm)
- Folded path length ≈ 2.4 m
- Cutoff ≈ 50 Hz
- Cabinet: 700 × 640 × 390 mm (W × H × D)

## Back-Loaded Horn (BLH)

```
               ↑ Front wave (direct radiation)
[Driver]
               ↓ Rear wave → [Back Chamber] → [Horn Throat] → [Horn Mouth]
```

The driver's rear wave (180° out of phase with front) is routed into a horn.
At frequencies above ~2·fc the front wave dominates; below that the horn loads the rear.

### Back Chamber Volume
Vb = k · Vas where k = 0.3–0.5

- k = 0.3: Tight, accurate bass. Better for Qts < 0.3.
- k = 0.5: Extended, warmer bass. Better for Qts 0.4–0.5.
- Vb too small: resonance peak at Fb, rising response.
- Vb too large: losing control of the driver at low frequencies.

### Throat Area
Always equals Sd for a pure BLH (no compression ratio).
Some designs use a compression ratio of 0.7–0.9 × Sd to increase horn loading.

## Frequency Response Model (Simplified)

The response model used in this skill is a **first-principles analytic approximation**:

1. **Driver velocity** from the standard 2nd-order bandpass transfer function:
   H(jω) = (ω/ωs) / √((1 - (ω/ωs)²)² + (ω/(ωs·Qts))²)

2. **Horn loading** adds a frequency-dependent boost:
   - Below fc: −12 dB/octave
   - fc to 3·fc: +3–6 dB/octave transition
   - Above 3·fc: nominally flat

3. **Inductance rolloff** above fLe = Re / (2π·Le):
   −6 dB/octave

**For accurate response prediction** use dedicated tools:
- **Hornresp** (free, Windows) — the standard BLH/FLH simulator
- **ABEC3** (free) — BEM simulation
- **AkAbak** (paid) — full acoustic network modelling
- **VituixCAD** — crossover + driver response integration

## Useful Formulas

| Quantity | Formula | Notes |
|----------|---------|-------|
| Cutoff freq | fc = m·c / (2π) | m = flare constant |
| Flare constant | m = 2π·fc / c | c = 343 m/s |
| Mouth area min | Sm = c² / (4π·fc²) | For radiation resistance = 0.5 at fc |
| Horn length | L = ln(Sm/S₀) / m | Exponential horn |
| Cone diameter | d = 2·√(Sd/π) | Sd in m², d in m |
| Wavelength | λ = c / f | At frequency f |
| Speed of sound | c ≈ 343 m/s | At 20°C, sea level |

## Material Recommendations

| Material | Notes |
|----------|-------|
| 18 mm Baltic birch plywood | Best: rigid, consistent, glues well |
| 19 mm MDF | Good surface, heavy, can sag at large spans; use for baffles |
| 18 mm hardwood ply | High quality finish; more expensive |
| Avoid OSB / chipboard | Too resonant; not suitable for horn enclosures |

**Minimum material stiffness**: horn panels carry significant pressure. Use 18–25 mm panels
for sections > 400 mm × 400 mm. Add internal bracing if larger.
