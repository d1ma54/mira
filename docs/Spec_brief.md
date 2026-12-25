# MIRA: Brief Technical Specification

15 December 2026 · Full version with rationale: [ТЗ.md](ТЗ.md) (in Russian) · Russian original: [ТЗ_кратко.md](ТЗ_кратко.md)

New to electronics? Abbreviations and terms are explained in [section 7](#terms). Terms in the text link to their explanation.

## 1. What we are building

A benchtop instrument for studying [memristor](#t-memristor) [crossbars](#t-crossbar) of different types. It must:

- read and program cells;
- [form](#t-forming) cells;
- perform vector–matrix multiplication ([VMM](#t-vmm)) directly on the crossbar;
- run [spiking models](#t-spiking) and train the crossbar using the [STDP](#t-stdp) rule.

The crossbar sits on an interchangeable board. The rest of the electronics does not depend on the crossbar type.

## 2. Key requirements

| Parameter | Value |
|---|---|
| [Channels](#t-channel) | 64 identical channels: 4 cards of 16. The role of each channel ([BL, WL, NL](#t-line-groups)) is set by the interchangeable board and the software |
| Operating voltage | ±2.5 V * |
| Channel current | up to ±5 [mA](#t-amps), four ranges: 5 mA, 50 µA, 500 nA, 5 nA |
| Signals | arbitrary waveform on every channel, all channels synchronous, shortest feature 1 [µs](#t-us) |
| Precision current measurement | 16 [bits](#t-bits), at constant voltage * |
| [Current oscilloscope](#t-current-oscilloscope) | 12 bits, 20–40 [MSPS](#t-sps), on all 64 lines simultaneously |
| [Forming](#t-forming) | up to ±10 V with current limiting, one cell at a time * |
| PC connection | faster than 20 Gbit/s; the link type is being chosen |
| Power | 24 V; estimated 36 W typical and 71 W maximum * |
| Protection | in hardware, independent of [firmware](#t-firmware): the [crossbar](#t-crossbar) is powered only when the supplies are good, there are no faults and [STOP](#t-stop) is not pressed |
| Manufacturing | fabrication and assembly by [JLCPCB](#t-jlcpcb) (the [AFE](#t-afe) fab is still to be confirmed); parts from LCSC stock where possible |

\* Preliminary, subject to change.

## 3. Architecture

```
 PC ─────────── Zynq module ──┬── 4 × AFE (16 channels each) ──┐
                              └── Forming ─────────────────────┴── Crossbar

 24 V ── Power ── all boards
```

The [mainboard](#t-mainboard) connects everything together. The [AFE](#t-afe), power and [forming](#t-forming) cards plug into it vertically, like memory modules. The [Crossbar](#t-crossbar) board is in the centre, with the [Zynq](#t-zynq) module underneath it.

## 4. Boards

There are seven different boards, ten in total per instrument. **Exact data is available for the [AFE](#t-afe) and the power card.** For the others, the size, [layer](#t-layers) count and complexity are rough estimates made before [schematic](#t-schematic) design.

| Board | Qty | Function | Size, mm | Layers | Complexity |
|---|---|---|---|---|---|
| **AFE** | 4 | 16 [channels](#t-channel): applies voltage, measures current | 133 × 67 | 8, [HDI](#t-hdi) | Very high |
| **[Zynq](#t-zynq) module** | 1 | Controls the experiment, collects data, communicates with the PC | 60 × 113.5 | 8 | High |
| **[Mainboard](#t-mainboard)** | 1 | [Slots](#t-slots) and connections between boards | 181.5 × 166 | 6 | Medium / high |
| **[Forming](#t-forming)** | 1 | Pulses up to ±10 V with current limiting | 133 × ≈ 60 | 4 | Medium |
| **Power** | 1 | Converts 24 V to ±18, 5 and 3.3 V; power sequencing and protection | 133 × 40 | 4 | Medium |
| **[Crossbar](#t-crossbar)** | 1 per crossbar type | [Socket](#t-socket), line mapping, forming switches | ≈ 60 × 60 | 4 | Medium |
| **Indicator** | 1 | LEDs and [STOP](#t-stop) button | small | 2 | Low |

For details of each board, including functional blocks, currents and design rules, see [Board Specifications](Spec_boards.md).

### Where the difficulty lies

- **AFE.** About 1300 parts on two sides, an [FPGA](#t-fpga) in [BGA](#t-bga)-256, fast [ADCs](#t-adc) next to nanoampere-level current measurement. The hardest board in the project.
- **Zynq module.** A processor with FPGA fabric in a BGA package, [DDR3](#t-ddr3) memory, a PC link faster than 20 Gbit/s and more than 40 high-speed [differential pairs](#t-differential-pairs) on a small board.
- **Mainboard.** Few parts, but a large board: 6 slots, 64 sensitive low-[leakage](#t-leakage) lines, clock and trigger of equal length to all AFE cards.
- **Forming.** Accurate and fast current limiting, so that the cell is not burnt out.
- **Power.** [Switching converters](#t-switching-converters) rated at several amperes, heat and noise.
- **Crossbar.** A simple circuit, but very low leakage is required. Depends on the chosen socket.

## 5. Status and sequence

| Item | Status |
|---|---|
| [AFE](#t-afe) | [Schematic](#t-schematic) and [layout](#t-layout) complete |
| Power | Schematic and layout done; a fab for 70 µm copper is needed before ordering |
| Board-to-board interfaces | Agreed and checked on the mainboard and module schematics |
| [Mainboard](#t-mainboard) | Schematic and layout 0.1.0 done on 25 December, waiting for review |
| [Zynq](#t-zynq) module | Schematic and layout 0.1.0 done on 25 December, waiting for review |
| [Forming](#t-forming), [Crossbar](#t-crossbar), indicator | Schematics not started |
| [Firmware](#t-firmware) and PC software | Separate specification required |

Order of schematic and layout work: AFE → power → mainboard → the rest, forming last (decided 23 December). The mainboard comes right after power because it sets the connectors and contacts for the other boards. Space and contacts for the forming card are reserved on it from the start.

## 6. Open questions

- Required voltage and current accuracy.
- The actual [crossbar](#t-crossbar) and [socket](#t-socket). For now, an example is used for sizing: [32×8×8](#t-lines) in a [CQFP64](#t-cqfp) package.
- How many lines must have their voltage monitored simultaneously during a pulse.
- Cooling: fan size and card pitch need to be verified by thermal analysis.

<a id="terms"></a>

## 7. Abbreviations and terms

For readers who do not work with electronics. The explanations are simplified and are not requirements.

**In simple terms.** A crossbar is a grid of wires with a tiny memory cell at every crossing. Each cell remembers its resistance. The instrument applies voltages to the wires, measures the currents and so reads the cells, changes them, or uses the whole grid to compute.

### Instrument and crossbar

| Term | Meaning |
|---|---|
| <a id="t-crossbar"></a>**Crossbar** | A grid of crossing lines with a memory cell at each intersection. “Crossbar board” is the board that holds it |
| <a id="t-memristor"></a>**Memristor** | A component whose resistance can be changed by a voltage and is then remembered. The crossbar cells are made of memristors |
| <a id="t-lines"></a>**32×8×8** | Number of lines in the three groups: 32 + 8 + 8 = 48 lines |
| <a id="t-line-groups"></a>**BL, WL, NL** | The three groups of crossbar lines. BL is the bit line, WL is the word line, NL is the third group, whose purpose depends on the crossbar |
| <a id="t-channel"></a>**Channel** | The electronics for one line: applies a voltage to it and measures the current |
| <a id="t-forming"></a>**Forming** | The first switching of a new cell with an elevated voltage. After that the cell starts to work as memory |
| <a id="t-vmm"></a>**VMM** | Vector–matrix multiplication. The line voltages are the vector, the cells are the matrix, and the output currents are the result |
| <a id="t-spiking"></a>**Spiking models** | Neuron models that exchange short pulses (spikes), as in the brain |
| <a id="t-stdp"></a>**STDP** | Spike-timing-dependent plasticity: a learning rule in which a connection grows stronger or weaker depending on which pulse came first |
| <a id="t-current-oscilloscope"></a>**Current oscilloscope** | The part of the instrument that quickly records how the current changes over time |
| <a id="t-stop"></a>**STOP** | Emergency shutdown button |

### Boards and manufacturing

| Term | Meaning |
|---|---|
| <a id="t-afe"></a>**AFE** | Analog front end. The card that works directly with the crossbar lines |
| <a id="t-mainboard"></a>**Mainboard** | The main board that the others plug into |
| <a id="t-slots"></a>**Slots** | Long connectors that take the edge of a card. Computer memory connectors (DDR4 DIMM) are used here |
| <a id="t-socket"></a>**Socket** | A holder that takes a chip without soldering, so it can be replaced |
| <a id="t-layers"></a>**Layers** | A board is made of several layers of copper tracks. More layers make it more complex and expensive |
| <a id="t-hdi"></a>**HDI** | High-density interconnect: a board with very dense routing and tiny laser-drilled holes |
| <a id="t-schematic"></a>**Schematic** | A drawing that shows which parts are connected to which |
| <a id="t-layout"></a>**Layout** | Placing the parts and drawing the copper tracks on the board according to the schematic |
| <a id="t-bga"></a>**BGA** | A chip package with solder balls underneath instead of leads. The number after BGA is the number of balls |
| <a id="t-cqfp"></a>**CQFP64** | A ceramic package with 64 leads along four sides |
| <a id="t-jlcpcb"></a>**JLCPCB, LCSC** | A board fabrication and assembly company and its associated parts store |

### Electronics and communication

| Term | Meaning |
|---|---|
| <a id="t-adc"></a>**ADC** | Analogue-to-digital converter: measures a voltage and turns it into a number |
| <a id="t-fpga"></a>**FPGA** | A chip whose internal logic is defined by the developer. It performs many fast operations at the same time |
| <a id="t-zynq"></a>**Zynq** | A chip that combines a processor and an FPGA. The “brain” of the instrument |
| <a id="t-ddr3"></a>**DDR3** | Fast working memory |
| <a id="t-differential-pairs"></a>**Differential pairs** | Two tracks that carry one fast signal. This makes it less sensitive to noise |
| <a id="t-firmware"></a>**Firmware** | Programs that run inside the instrument itself |
| <a id="t-switching-converters"></a>**Switching converters** | Efficient circuits that convert one voltage to another. They generate noise |
| <a id="t-leakage"></a>**Leakage** | A tiny current that flows where it should not, for example through dirt on the board. It disturbs low-current measurement |

### Units and notation

| Term | Meaning |
|---|---|
| <a id="t-amps"></a>**mA, µA, nA** | One thousandth, one millionth and one billionth of an ampere |
| <a id="t-us"></a>**µs** | Microsecond, one millionth of a second |
| <a id="t-bits"></a>**Bits** | A measure of resolution: 12 bits is 4096 steps, 16 bits is 65,536 steps |
| <a id="t-sps"></a>**MSPS** | Million samples per second: how many times per second the signal is measured |
| <a id="t-approx"></a>**≈** | Approximate value |
