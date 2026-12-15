# MIRA: Board Specifications

15 December 2026 · General description of the instrument: [Brief Technical Specification](Spec_brief.md) · Russian original: [ТЗ_платы.md](ТЗ_платы.md)

This document is intended to let a contractor decide whether to take on a board, and on what terms.

**Where the figures come from.** AFE: from the completed schematic and the current board layout. The other boards have not been designed yet. Their interfaces and currents are taken from the [interface document](Интерфейсы.md) and the [power budget](Бюджет%20мощности.md) (both in Russian). Values marked **≈**, as well as the layer counts and design rules of the other boards, are estimates to be refined during schematic design.

## 1. Summary

| Board | Size, mm | Layers | Parts | Most complex package | Min. track / gap, mm | Vias, mm |
|---|---|---|---|---|---|---|
| AFE | 133.4 × 61.8 | 8, HDI 1+6+1 | 1309, two-sided | BGA-256, 0.8 mm pitch | 0.09 / 0.1 | laser 0.10 / 0.25 and through-hole from 0.3 / 0.4 |
| Zynq module | ≈ 60 × 60 | ≈ 8–10 | ≈ 250–350, two-sided | BGA-400 or 484, 0.8 mm pitch | ≈ 0.09 / 0.09 | ≈ 0.2 / 0.4, possibly HDI |
| Mainboard | ≈ 182 × 166 | ≈ 6–8 | ≈ 80–150 | 288-contact slots | ≈ 0.1 / 0.1 | ≈ 0.3 / 0.5 |
| Forming | 133.4 × ≈ 60 | ≈ 4 | ≈ 100–200 | QFN / TSSOP | ≈ 0.15 / 0.15 | ≈ 0.3 / 0.6 |
| Power | 133.4 × ≈ 60 | ≈ 4, heavy power copper | ≈ 150–250 | QFN with thermal pad | ≈ 0.15 / 0.15 | ≈ 0.3 / 0.6 |
| Crossbar | ≈ 60 × 60 | ≈ 4 | ≈ 30–60 | crossbar socket | ≈ 0.15 / 0.15 | ≈ 0.3 / 0.6 |
| Indicator | small | 2 | ≈ 20–40 | SOIC / QFN | ≈ 0.2 / 0.2 | ≈ 0.3 / 0.6 |

Vias are given as hole / pad. One instrument needs 4 AFE cards and one of each of the other boards.

## 2. AFE card (qty 4)

**Purpose.** 16 identical channels. Each one applies a voltage to a crossbar line and measures the line current.

| Parameter | Value |
|---|---|
| Channel output | ±2.5 V, up to ±5 mA |
| Current ranges | 5 mA, 50 µA, 500 nA, 5 nA |
| Signal | 14 bits, 10 MSPS per channel |
| Precision measurement | 16 bits, all channels simultaneously, up to 800 kSPS |
| Current oscilloscope | 12 bits, 20–40 MSPS per channel |
| Power | ±18 V, 5 V, 3.3 V from the slot; 5 W typical, up to 10.5 W |
| Connector | gold-plated edge for a DDR4 DIMM slot, 288 contacts |

**Main ICs:**

- Lattice ECP5 FPGA (LFE5U-25F, BGA-256);
- 16 × MS9714 DACs, 2 × AD7606B ADCs, 2 × AD9637 ADCs;
- 64 × OPA197 op amps, 18 × TPH2502 dual op amps;
- 32 × TMUX6111 / TMUX6112 switch ICs, 16 × 74AHC594 registers.

**Layout scope:** 1094 nets, 5834 pads, passives down to 0201.

**Challenges:**

- **Low currents.** On the 5 nA range, single picoamperes matter. Low-current lines keep 0.5 mm clearance from other copper on the outer layers and at least 0.2 mm from power and ground on the inner layers. The board must be thoroughly cleaned after soldering.
- **Fast digital signals nearby.** Two parallel DAC buses and 22 LVDS pairs from two ADCs, 100 Ω.
- **Density.** Parts on both sides; copper-filled laser microvias in pads are needed under the FPGA and the channels.
- **Thickness 1.4 ± 0.1 mm**, as required by the slot. **No fab has been found yet:** on 1 December 2026 the JLCPCB calculator offered 1.2 and 1.6 mm for a 6-layer board, but not 1.4 mm.

**Status.** The schematic is complete and the board is partially routed: about 1000 connections remain.

## 3. Zynq module (qty 1)

**Purpose.** Controls the experiment, sets pulse timing, collects data from the cards and sends it to the PC.

**Main blocks:** Zynq-7020, DDR3 memory, USB 3 bridge (FX20 class), boot memory, on-board regulators, JTAG and UART.

| Parameter | Value |
|---|---|
| Power | 5 V, ≈ 3.5 W typical, up to ≈ 5.5 W |
| AFE connection | 24 LVDS pairs, 6 per card |
| PC connection | USB 3: 2 SuperSpeed pairs and one USB 2 pair |
| Other | ≈ 25 signals: SPI, I2C, UART, reset, protection |
| Connectors | 2 board-to-board connectors, 100 contacts each, 0.8 mm pitch |

**Challenges:**

- BGA fan-out and length-matched DDR3 routing;
- USB 3 through a board-to-board connector plus ≈ 90 mm across the mainboard;
- density on a 60 × 60 mm board and heat removal under the socket;
- the 400-ball package may not have enough FPGA pins; this must be checked before schematic design starts.

**Not yet defined:** DDR3 capacity, LVDS data rate, USB mode (5 or 10 Gbit/s).

## 4. Mainboard (qty 1)

**Purpose.** Connects all the cards, the module and the socket.

**Main blocks:**

- 6 DDR4 DIMM-288 slots: 4 for AFE cards, 1 for power, 1 for forming;
- Crossbar connectors: 2 with 80 contacts and 1 with 40;
- 2 Zynq module connectors, 100 contacts each;
- clock fan-out buffer, dual-channel bias DAC with buffer;
- 24 V input with fuse, USB 3, 4 fans, indicator cable.

| Parameter | Value |
|---|---|
| Channel lines | 64, each routed between grounds, ≈ 20–70 mm |
| LVDS | 24 pairs, 100 Ω, equal length to all AFE cards |
| USB 3 | ≈ 90 mm from the module to the board edge |
| Currents | 24 V up to 3.9 A, 5 V up to 5 A, 3.3 V up to 2.5 A, ±18 V up to 1.2 A |

**Challenges:**

- leakage of lines and connectors: connectors with LCP or PTFE insulators and board cleaning are required;
- high-speed pairs and sensitive lines converge at the centre of the board;
- the large board carries vertical cards, so it must be rigid.

**Not yet defined:** LVDS length-matching tolerance, board-to-board connector models.

## 5. Forming card (qty 1)

**Purpose.** Switches a crossbar cell on for the first time using an elevated voltage and prevents the current from burning it out.

**Main blocks:** DAC, output amplifier, fast current limiter, current-sensing ADC, three output buses, hardware shutdown.

| Parameter | Value |
|---|---|
| Output | up to ±10 V, one cell at a time |
| Current limit | set by software, enforced by hardware |
| Power | ±18 V up to 120 mA, 5 V up to 200 mA, 3.3 V up to 50 mA |
| Control | SPI, “pulse” and “limit tripped” signals |

**Challenges:** the short current overshoot before the limiter responds. This is the key parameter of the card and must be simulated before layout.

**Not yet defined:** current limit range, allowable overshoot, response time, pulse duration. Schematic design cannot start without them.

## 6. Power card (qty 1)

**Purpose.** Generates all common supply rails from 24 V, monitors them and shuts the instrument down in hardware in the event of a fault.

| Rail | Current |
|---|---|
| 24 V input (18–30 V) | up to 3.9 A |
| +18 V / −18 V | 1.2 A each |
| +5 V | 5 A |
| +3.3 V | 2.5 A |
| 3.3 V standby | 0.1 A |

**Main blocks:** switching converters, STM32G0 supervisor, reverse-polarity and overvoltage protection, fan control, global enable circuit.

**Challenges:**

- +18 V from an 18–30 V input: the converter must both step down and step up;
- −18 V at 1.2 A;
- converter noise must not reach the low-current measurement;
- shutdown on STOP and on faults must work without firmware;
- removal of ≈ 6–12 W of heat.

**Not yet defined:** allowable ripple on the rails.

## 7. Crossbar board (qty 1 per crossbar type)

**Purpose.** Holds the socket with the crossbar and maps the 64 channels to its lines.

**Main blocks:** socket, ±10 V forming switches, their supply derived from ±18 V, EEPROM with the board description, 3 connectors to the mainboard.

**Challenges:** line-to-line leakage at the picoampere level, low line capacitance, careful routing around the socket.

**Not yet defined:** the crossbar itself, the socket and the pinout. Example used for sizing: 32×8×8 in CQFP64, 48 lines. **The board cannot be started without the socket.**

## 8. Indicator board (qty 1)

**Purpose.** Status LEDs and a STOP button on the enclosure.

**Main blocks:** LED driver with I2C, STOP button with two independent normally closed circuits, 10-wire cable. No particular challenges; any fab will do.

## 9. General requirements

- Projects in KiCad 10, with manufacturer and part number specified for every part.
- Parts from LCSC stock where possible. Fabrication and assembly by JLCPCB, except for boards it cannot make.
- Before ordering: schematic check (ERC) and board check (DRC) with no errors, footprints verified against datasheets.
- Deliverables for each board: schematic, board layout, fabrication files (Gerber, drill), bill of materials, placement coordinates, test plan for the first prototype.

## 10. What we need from the contractor

For each board you are willing to take on:

1. What would you take on: schematic, layout, fabrication, assembly, testing?
2. Have you done similar work: 0.8 mm pitch BGA, HDI, DDR3, USB 3, currents below 1 nA?
3. Which requirements are not feasible or significantly increase the cost?
4. What information is missing for an accurate estimate?
5. Lead time and price for one prototype and for a batch of 5.

For the AFE separately: can you make an 8-layer HDI board 1.4 mm thick with a gold-plated, bevelled edge?
