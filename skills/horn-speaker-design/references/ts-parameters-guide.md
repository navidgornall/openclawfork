# Thiele-Small Parameters Guide

Quick reference for horn speaker design. Each parameter and how it affects the design.

## Required Parameters

| Symbol | Name | Unit | Horn relevance |
|--------|------|------|----------------|
| **Fs** | Resonant frequency | Hz | Sets natural horn cutoff. Lower = deeper bass extension. Target < 60 Hz for bass horns. |
| **Qts** | Total Q | – | Key suitability indicator. 0.25–0.5 = ideal for horn loading. > 0.7 = sealed/vented preferred. |
| **Qes** | Electrical Q | – | Damping from voice coil circuit. Lower = stronger motor. |
| **Qms** | Mechanical Q | – | Damping from suspension. Qts = (Qes × Qms) / (Qes + Qms). |
| **Vas** | Equivalent compliance volume | litres | Larger = more compliant suspension = typically better BLH match. Sets back-chamber size (Vb ≈ 0.3–0.5 × Vas). |
| **Sd** | Effective piston area | cm² | Directly sets horn throat area. Larger = easier horn coupling. |
| **Xmax** | Max linear excursion | mm | Limits maximum SPL at low frequencies. Doesn't affect horn shape but determines power handling. |
| **Re** | DC resistance | Ω | With Le, sets high-frequency rolloff. Used to compute Bl and Mms if not provided. |
| **SPL** | Sensitivity | dB/1W@1m | Critical for front-loaded horn efficiency. ≥ 97 dB = ideal for Klipsch-style. |

## Optional (Auto-Computed If Missing)

| Symbol | Name | Unit | Notes |
|--------|------|------|-------|
| **Le** | Voice coil inductance | mH | Determines HF rolloff onset. Default: 0.5 mH. |
| **Mms** | Moving mass | g | Includes air load. Auto-computed from Vas, Sd, Fs if omitted. |
| **Bl** | Force factor | T·m | Motor strength. Auto-computed from Re, Mms, Fs, Qes if omitted. |

## Ideal TS Parameters by Topology

### Front-Loaded Horn (Klipsch Heritage Style)
- **Fs**: 20–50 Hz (very low resonance for deep bass horn extension)
- **Qts**: 0.20–0.35 (critically damped, motor-controlled)
- **Vas**: > 50 L (large compliance)
- **Sd**: > 300 cm² (large cone for bass horn throat)
- **SPL**: ≥ 97 dB/W/m (high efficiency driver)

Example: Klipsch K-33-E (Fs=27Hz, Qts=0.28, Vas=290L, Sd=855cm², SPL=99dB)

### Back-Loaded Horn (BLH / Voigt Style)
- **Fs**: 40–100 Hz
- **Qts**: 0.25–0.50 (0.35 optimal for many BLH designs)
- **Vas**: 5–50 L
- **Sd**: 50–200 cm² (full-range or wideband drivers)
- **SPL**: 90–97 dB/W/m

Example: Fostex FE206En (Fs=82Hz, Qts=0.18, Vas=20L, Sd=213cm², SPL=96dB)

## Common Driver Databases

- **diyAudio Speaker Database**: https://www.diyaudio.com/community/forums/multi-way.97/
- **Speakerdata2**: A searchable TS parameter database
- **Manufacturer datasheets**: Fostex, Faital Pro, 18Sound, Beyma, B&C, Eminence, JBL

## Measuring TS Parameters Yourself

Use a free tool like **REW (Room EQ Wizard)** or **Limp** with a reference resistor
and impedance measurement. The added-mass method or closed-box method can extract Vas from
impedance curves.
