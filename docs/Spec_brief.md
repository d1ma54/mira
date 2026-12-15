# MIRA: Brief Technical Specification

15 December 2026 · Full version with rationale: [ТЗ.md](ТЗ.md) (in Russian) · Russian original: [ТЗ_кратко.md](ТЗ_кратко.md)

## 1. What we are building

A benchtop instrument for studying memristor crossbars of different types. It must:

- read and program cells;
- form cells;
- perform vector–matrix multiplication (VMM) directly on the crossbar;
- run spiking models and train the crossbar using the STDP rule.

The crossbar sits on an interchangeable board. The rest of the electronics does not depend on the crossbar type.

## 2. Key requirements

| Parameter | Value |
|---|---|
| Channels | 64 identical channels: 4 cards of 16. The role of each channel (BL, WL, NL) is set by the interchangeable board and the software |
| Operating voltage | ±2.5 V * |
| Channel current | up to ±5 mA, four ranges: 5 mA, 50 µA, 500 nA, 5 nA |
| Signals | arbitrary waveform on every channel, all channels synchronous, shortest feature 1 µs |
| Precision current measurement | 16 bits, at constant voltage * |
| Current oscilloscope | 12 bits, 20–40 MSPS, on all 64 lines simultaneously |
| Forming | up to ±10 V with current limiting, one cell at a time * |
| PC connection | USB 3 * |
| Power | 24 V; estimated 36 W typical and 71 W maximum * |
| Protection | in hardware, independent of firmware: the crossbar is powered only when the supplies are good, there are no faults and STOP is not pressed |
| Manufacturing | fabrication and assembly by JLCPCB (the AFE fab is still to be confirmed); parts from LCSC stock where possible |

\* Preliminary, subject to change.

## 3. Architecture

```
 PC ── USB 3 ── Zynq module ──┬── 4 × AFE (16 channels each) ──┐
                              └── Forming ─────────────────────┴── Crossbar

 24 V ── Power ── all boards
```

The mainboard connects everything together. The AFE, power and forming cards plug into it vertically, like memory modules. The Crossbar board is in the centre, with the Zynq module underneath it.

## 4. Boards

There are seven different boards, ten in total per instrument. **Exact data is available only for the AFE.** For the others, the size, layer count and complexity are rough estimates made before schematic design.

| Board | Qty | Function | Size, mm | Layers | Complexity |
|---|---|---|---|---|---|
| **AFE** | 4 | 16 channels: applies voltage, measures current | 133 × 62 | 8, HDI | Very high |
| **Zynq module** | 1 | Controls the experiment, collects data, communicates with the PC | ≈ 60 × 60 | 8–10 | High |
| **Mainboard** | 1 | Slots and connections between boards | ≈ 182 × 166 | 6–8 | Medium / high |
| **Forming** | 1 | Pulses up to ±10 V with current limiting | 133 × ≈ 60 | 4 | Medium |
| **Power** | 1 | Converts 24 V to ±18, 5 and 3.3 V; power sequencing and protection | 133 × ≈ 60 | 4 | Medium |
| **Crossbar** | 1 per crossbar type | Socket, line mapping, forming switches | ≈ 60 × 60 | 4 | Medium |
| **Indicator** | 1 | LEDs and STOP button | small | 2 | Low |

For details of each board, including functional blocks, currents and design rules, see [Board Specifications](Spec_boards.md).

### Where the difficulty lies

- **AFE.** About 1300 parts on two sides, an FPGA in BGA-256, fast ADCs next to nanoampere-level current measurement. The hardest board in the project.
- **Zynq module.** A processor with FPGA fabric in a BGA package, DDR3 memory, USB 3 and 24 high-speed differential pairs on a small board.
- **Mainboard.** Few parts, but a large board: 6 slots, 64 sensitive low-leakage lines, length-matched pairs to all AFE cards.
- **Forming.** Accurate and fast current limiting, so that the cell is not burnt out.
- **Power.** Switching converters rated at several amperes, heat and noise.
- **Crossbar.** A simple circuit, but very low leakage is required. Depends on the chosen socket.

## 5. Status and sequence

| Item | Status |
|---|---|
| AFE | Schematic complete, layout in progress |
| Board-to-board interfaces | Agreed in draft |
| Mainboard, power, forming, Crossbar, indicator | Schematics not started |
| Zynq module | To be developed after the main boards |
| Firmware and PC software | Separate specification required |

Order of schematic and layout work: AFE → power → Crossbar → forming → mainboard. The mainboard comes last because it brings together the connectors of all the other boards.

## 6. Open questions

- Required voltage and current accuracy.
- The actual crossbar and socket. For now, an example is used for sizing: 32×8×8 in a CQFP64 package.
- How many lines must have their voltage monitored simultaneously during a pulse.
- Cooling: fan size and card pitch need to be verified by thermal analysis.
