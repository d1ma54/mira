# MIRA: Board Specifications

15 December 2026 · General description of the instrument: [Brief Technical Specification](Spec_brief.md) · Russian original: [ТЗ_платы.md](ТЗ_платы.md)

This document is intended to let a contractor decide whether to take on a board, and on what terms.

**Where the figures come from.** AFE: from the completed schematic and the current board layout. The other boards have not been designed yet. Their interfaces and currents are taken from the [interface document](Интерфейсы.md) and the [power budget](Бюджет%20мощности.md) (both in Russian). Values marked **≈**, as well as the layer counts and design rules of the other boards, are estimates to be refined during schematic design.

New to electronics? Abbreviations and terms are explained in [section 11](#terms). Terms in the text link to their explanation.

## 1. Summary

| Board | Size, mm | [Layers](#t-layers) | Parts | Most complex package | Min. [track / gap](#t-track-gap), mm | [Vias](#t-vias), mm |
|---|---|---|---|---|---|---|
| [AFE](#t-afe) | 133.35 × 66.75 | 8, [HDI](#t-hdi) [1+6+1](#t-stack) | 1309, two-sided | [BGA](#t-bga)-256, 0.8 mm pitch | 0.09 / 0.1 | laser 0.10 / 0.25 and through-hole from 0.3 / 0.4 |
| [Zynq](#t-zynq) module | 60 × 113.5 | 8 | 334, two-sided | [BGA](#t-bga)-900, 1.0 mm pitch | 0.1 / 0.1 | 0.2 / 0.45 in the ball pads, 0.3 / 0.5 |
| [Mainboard](#t-mainboard) | 181.5 × 166 | 6, 1.6 mm thick | 156, two-sided (only the 2 module connectors at the bottom) | 288-contact [slots](#t-slots); QFN-16 | 0.11 / 0.15 | 0.3 / 0.45 |
| [Forming](#t-forming) | 133.4 × ≈ 60 | ≈ 4 | ≈ 100–200 | [QFN](#t-packages) / TSSOP | ≈ 0.15 / 0.15 | ≈ 0.3 / 0.6 |
| Power | 133.35 × 40 | 4, 70 µm copper on every layer | 210, two-sided | QFN with thermal pad | 0.2 / 0.2 | 0.3 / 0.6 |
| [Crossbar](#t-crossbar) | ≈ 60 × 60 | ≈ 4 | ≈ 30–60 | crossbar [socket](#t-socket) | ≈ 0.15 / 0.15 | ≈ 0.3 / 0.6 |
| Indicator | small | 2 | ≈ 20–40 | SOIC / QFN | ≈ 0.2 / 0.2 | ≈ 0.3 / 0.6 |

Vias are given as hole / pad. One instrument needs 4 AFE cards and one of each of the other boards.

## 2. AFE card (qty 4)

**Purpose.** 16 identical [channels](#t-channel). Each one applies a voltage to a [crossbar](#t-crossbar) line and measures the line current.

| Parameter | Value |
|---|---|
| Channel output | ±2.5 V, up to ±5 [mA](#t-amps) |
| Current ranges | 5 mA, 50 µA, 500 nA, 5 nA |
| Signal | 14 [bits](#t-bits), 10 [MSPS](#t-sps) per channel |
| Precision measurement | 16 bits, all channels simultaneously, up to 800 kSPS |
| [Current oscilloscope](#t-current-oscilloscope) | 12 bits, 20–40 MSPS per channel |
| Power | ±18 V, 5 V, 3.3 V from the [slot](#t-slots); 6.6 W typical, up to 11.2 W |
| Connector | gold-plated edge for a DDR4 DIMM slot, 288 contacts |

**Main ICs:**

- Lattice ECP5 [FPGA](#t-fpga) (LFE5U-25F, [BGA](#t-bga)-256);
- 16 × MS9714 [DACs](#t-dac), 2 × AD7606B [ADCs](#t-adc), 2 × AD9637 ADCs;
- 64 × OPA197 [op amps](#t-opamp), 18 × TPH2502 dual op amps;
- 32 × TMUX6111 / TMUX6112 [switch ICs](#t-switches), 16 × 74AHC594 [registers](#t-registers).

**[Layout](#t-layout) scope:** 851 [nets](#t-nets), 5834 [pads](#t-pads), passives down to [0201](#t-0201).

**Challenges:**

- **Low currents.** On the 5 nA range, single picoamperes matter. Low-current lines keep 0.5 mm clearance from other copper on the outer [layers](#t-layers) and at least 0.2 mm from power and ground on the inner layers. The board must be thoroughly cleaned after soldering.
- **Fast digital signals nearby.** Two parallel DAC [buses](#t-rails) and 22 [LVDS](#t-lvds) pairs from two ADCs, [100 Ω](#t-impedance).
- **Density.** Parts on both sides; copper-filled laser [microvias](#t-vias) in pads are needed under the FPGA and the channels.
- **Thickness 1.4 ± 0.1 mm**, as required by the slot. **No fab has been found yet:** on 1 December 2026 the [JLCPCB](#t-jlcpcb) calculator offered 1.2 and 1.6 mm for a 6-layer board, but not 1.4 mm.

**Status.** The [schematic](#t-schematic) and the board are complete in KiCad (version 1.0.0, December 2026). Open before ordering: a fab for 1.4 mm thickness and two ICs that are out of stock.

## 3. Zynq module (qty 1)

**Purpose.** Controls the experiment, sets pulse timing, collects data from the cards and sends it to the PC.

**Main blocks:** [Zynq](#t-zynq) XC7Z035-2FFG900I, 1 GB of [DDR3](#t-ddr3)L memory, a QSFP+ port, boot flash and microSD, on-board converters, [JTAG](#t-jtag) and [UART](#t-serial). Version 0.1.0 was laid out on 25 December 2026 and awaits the project manager's review.

| Parameter | Value |
|---|---|
| Power | 24 V from the mainboard, ≈ 11 W typical, up to ≈ 21 W (estimate) |
| [AFE](#t-afe) connection | 42 [LVDS](#t-lvds) pairs: 8 from each card and 2 to it, a common clock and trigger |
| PC connection | QSFP+ port on the module itself, 4 lanes of 10.3 Gbit/s, 40 Gbit/s in total |
| Other | 39 signals: SPI, I2C, UART, reset, protection, 8 of them spare |
| Connectors | 2 board-to-board connectors, 120 contacts each, 0.8 mm pitch, 8 mm between the boards |

**Challenges:**

- [BGA](#t-bga) fan-out and length-matched DDR3 routing;
- 10 Gbit/s lines to the QSFP+ port: losses and reflections at the vias have not been simulated;
- removing up to 21 W under the [socket](#t-socket): the heatsink and airflow are not designed yet;
- vias in the ball pads must be filled and capped.

**Not yet defined:** heatsink and airflow, power estimate with the logic design, delays inside the chip package.

## 4. Mainboard (qty 1)

**Purpose.** Connects all the cards, the module and the [socket](#t-socket).

**Main blocks:**

- 6 DDR4 DIMM-288 [slots](#t-slots): 4 for [AFE](#t-afe) cards, 1 for power, 1 for [forming](#t-forming);
- [Crossbar](#t-crossbar) connectors: 2 with 80 contacts and 1 with 40;
- 2 [Zynq](#t-zynq) module connectors with 120 contacts each, on the bottom side;
- clock and trigger fan-out buffers, ±10 V bias [DAC](#t-dac) for the crossbar body and substrate with amplifier and relay;
- 24 V input with fuse, 4 fans, indicator cable, header with the spare lines of the module.

| Parameter | Value |
|---|---|
| Channel lines | 64, on a layer of their own between two ground planes, 15–85 mm |
| [LVDS](#t-lvds) | 40 data pairs, 8 clock and trigger pairs to the cards, 2 pairs from the module to the fan-out buffers, [100 Ω](#t-impedance); clock and trigger have equal length to all cards |
| Currents | 24 V up to 3.7 A for the power card and the module together (up to 4.9 A at 18 V), 5 V up to 5 A, 3.3 V up to 2.5 A, ±18 V up to 1.2 A |

**Challenges:**

- [leakage](#t-leakage) of lines and connectors: connectors with [LCP](#t-plastics) or PTFE insulators and board cleaning are required;
- high-speed pairs and sensitive lines converge at the centre of the board;
- the large board carries vertical cards, so it must be rigid.

Contacts of every connector and the floor plan: [`Разъёмы_материнской.md`](Разъёмы_материнской.md) (in Russian).

**Status.** The [schematic](#t-schematic) and the [layout](#t-layout) are done in KiCad (version 0.1.0, December 2026). A review is needed before ordering.

**Not yet defined:** whether the data pairs of different cards are matched in length or the input delay is adjusted. At present the outer cards are 24–29 mm farther from the module.

## 5. Forming card (qty 1)

**Purpose.** Switches a [crossbar](#t-crossbar) cell on for the first time using an elevated voltage and prevents the current from burning it out.

**Main blocks:** [DAC](#t-dac), output amplifier, fast current limiter, current-sensing [ADC](#t-adc), three output [buses](#t-rails), hardware shutdown.

| Parameter | Value |
|---|---|
| Output | up to ±10 V, one cell at a time |
| Current limit | set by software, enforced by hardware |
| Power | ±18 V up to 120 [mA](#t-amps), 5 V up to 200 mA, 3.3 V up to 50 mA |
| Control | [SPI](#t-serial), “pulse” and “limit tripped” signals |

**Challenges:** the short current overshoot before the limiter responds. This is the key parameter of the card and must be simulated before [layout](#t-layout).

**Not yet defined:** current limit range, allowable overshoot, response time, pulse duration. [Schematic](#t-schematic) design cannot start without them.

## 6. Power card (qty 1)

**Purpose.** Generates all common supply [rails](#t-rails) from 24 V, monitors them and shuts the instrument down in hardware in the event of a fault.

| Rail | Current |
|---|---|
| 24 V input (18–30 V) | up to 4.1 A |
| +18 V / −18 V | 1.2 A each |
| +5 V | 5 A |
| +3.3 V | 2.5 A |
| 3.3 V standby | 0.1 A |

**Main blocks:** [switching converters](#t-switching-converters), STM32G0 [supervisor](#t-supervisor), reverse-polarity and overvoltage protection, fan control, global enable circuit.

**Challenges:**

- +18 V from an 18–30 V input: the converter must both step down and step up;
- −18 V at 1.2 A;
- converter noise must not reach the low-current measurement;
- shutdown on [STOP](#t-stop) and on faults must work without [firmware](#t-firmware);
- removal of ≈ 6–12 W of heat.

- 70 µm copper on a 1.4 mm board with a gold-plated edge: the fab is not chosen yet.

**Status.** Schematic and layout done (version 0.2.0, 24 December 2026). Calculated [ripple](#t-ripple) at the slot: +18 V 0.8 mV, −18 V 1.9 mV.

## 7. Crossbar board (qty 1 per crossbar type)

**Purpose.** Holds the [socket](#t-socket) with the [crossbar](#t-crossbar) and maps the 64 [channels](#t-channel) to its lines.

**Main blocks:** socket, ±10 V [forming](#t-forming) [switches](#t-switches), their supply derived from ±18 V, [EEPROM](#t-eeprom) with the board description, 3 connectors to the [mainboard](#t-mainboard).

**Challenges:** line-to-line [leakage](#t-leakage) at the [picoampere](#t-amps) level, low line capacitance, careful routing around the socket.

**Not yet defined:** the crossbar itself, the socket and the pinout. Example used for sizing: [32×8×8](#t-lines) in [CQFP64](#t-cqfp), 48 lines. **The board cannot be started without the socket.**

## 8. Indicator board (qty 1)

**Purpose.** Status LEDs and a [STOP](#t-stop) button on the enclosure.

**Main blocks:** LED driver with [I2C](#t-serial), STOP button with two independent normally closed circuits, 10-wire cable. No particular challenges; any fab will do.

## 9. General requirements

- Projects in [KiCad](#t-kicad) 10, with manufacturer and part number specified for every part.
- Parts from [LCSC](#t-jlcpcb) stock where possible. Fabrication and assembly by JLCPCB, except for boards it cannot make.
- Before ordering: [schematic](#t-schematic) check ([ERC](#t-checks)) and board check (DRC) with no errors, [footprints](#t-footprints) verified against datasheets.
- Deliverables for each board: schematic, board [layout](#t-layout), fabrication files ([Gerber](#t-gerber), drill), bill of materials, placement coordinates, test plan for the first prototype.

## 10. What we need from the contractor

For each board you are willing to take on:

1. What would you take on: [schematic](#t-schematic), [layout](#t-layout), fabrication, assembly, testing?
2. Have you done similar work: 0.8 mm pitch [BGA](#t-bga), [HDI](#t-hdi), [DDR3](#t-ddr3), USB 3, currents below 1 [nA](#t-amps)?
3. Which requirements are not feasible or significantly increase the cost?
4. What information is missing for an accurate estimate?
5. Lead time and price for one prototype and for a batch of 5.

For the [AFE](#t-afe) separately: can you make an 8-[layer](#t-layers) HDI board 1.4 mm thick with a gold-plated edge without a bevel? For the power card: 4 layers with 70 µm copper, the same thickness and the same edge?

<a id="terms"></a>

## 11. Abbreviations and terms

For readers who do not work with electronics. The explanations are simplified and are not requirements.

### Instrument and crossbar

| Term | Meaning |
|---|---|
| <a id="t-crossbar"></a>**Crossbar** | A grid of crossing lines with a memory cell at each intersection. “Crossbar board” is the board that holds it |
| <a id="t-lines"></a>**32×8×8** | Number of lines in the three groups: 32 + 8 + 8 = 48 lines |
| <a id="t-channel"></a>**Channel** | The electronics for one line: applies a voltage to it and measures the current |
| <a id="t-forming"></a>**Forming** | The first switching of a new cell with an elevated voltage. After that the cell starts to work as memory |
| <a id="t-current-oscilloscope"></a>**Current oscilloscope** | The part of the AFE card that quickly records how the current changes over time |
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
| <a id="t-stack"></a>**1+6+1** | HDI board structure: six inner layers plus one layer with laser-drilled holes on each side |
| <a id="t-vias"></a>**Vias** | Copper-plated holes that connect tracks on different layers. The smallest, laser-drilled ones are called microvias |
| <a id="t-track-gap"></a>**Track / gap** | The width of a copper line and the distance to the next one. The smaller they are, the harder the board is to make |
| <a id="t-pads"></a>**Pads** | Copper areas to which component leads are soldered |
| <a id="t-nets"></a>**Nets** | Electrical connections: everything joined together is one net |
| <a id="t-schematic"></a>**Schematic** | A drawing that shows which parts are connected to which |
| <a id="t-layout"></a>**Layout** | Placing the parts and drawing the copper tracks on the board according to the schematic |
| <a id="t-footprints"></a>**Footprints** | The pattern of pads on the board for a particular part |
| <a id="t-bga"></a>**BGA** | A chip package with solder balls underneath instead of leads. The number after BGA is the number of balls |
| <a id="t-cqfp"></a>**CQFP64** | A ceramic package with 64 leads along four sides |
| <a id="t-packages"></a>**QFN, TSSOP, SOIC** | Common small chip packages. They are easier to solder than BGA |
| <a id="t-0201"></a>**0201** | The size of a very small part: about 0.6 × 0.3 mm |
| <a id="t-plastics"></a>**LCP, PTFE** | Plastics that insulate very well. PTFE is also known as Teflon |
| <a id="t-kicad"></a>**KiCad** | The software used to draw schematics and boards |
| <a id="t-checks"></a>**ERC, DRC** | Automatic checks: ERC looks for errors in the schematic, DRC for rule violations on the board |
| <a id="t-gerber"></a>**Gerber** | The file format a fab uses to make the board |
| <a id="t-jlcpcb"></a>**JLCPCB, LCSC** | A board fabrication and assembly company and its associated parts store |

### Electronics and communication

| Term | Meaning |
|---|---|
| <a id="t-dac"></a>**DAC** | Digital-to-analogue converter: turns a number into a voltage |
| <a id="t-adc"></a>**ADC** | Analogue-to-digital converter: measures a voltage and turns it into a number |
| <a id="t-opamp"></a>**Op amp** | Operational amplifier: amplifies signals and helps to set voltages and measure currents accurately |
| <a id="t-switches"></a>**Switches** | Electronic switches with no moving parts. They connect and disconnect lines |
| <a id="t-registers"></a>**Registers** | Simple chips that store a few bits. Here they hold the switches in the required position |
| <a id="t-fpga"></a>**FPGA** | A chip whose internal logic is defined by the developer. It performs many fast operations at the same time |
| <a id="t-zynq"></a>**Zynq** | A chip that combines a processor and an FPGA. The “brain” of the instrument |
| <a id="t-ddr3"></a>**DDR3** | Fast working memory. DDR4 in this document refers only to the connector type |
| <a id="t-lvds"></a>**LVDS** | A way to send fast signals over two tracks at once (a differential pair). This makes them less sensitive to noise |
| <a id="t-impedance"></a>**100 Ω** | The impedance of the pair. It is set by the track width and gap so that the signal is not distorted |
| <a id="t-superspeed"></a>**SuperSpeed** | The fast mode of USB 3. It needs its own pairs of tracks |
| <a id="t-serial"></a>**SPI, I2C, UART** | Simple ways for chips to exchange data |
| <a id="t-jtag"></a>**JTAG** | An interface for programming and debugging chips |
| <a id="t-eeprom"></a>**EEPROM** | A small memory that keeps its data without power |
| <a id="t-firmware"></a>**Firmware** | Programs that run inside the instrument itself |
| <a id="t-rails"></a>**Rails and buses** | A rail is a common supply line with one voltage for all boards. A bus is a group of lines shared for signals or data |
| <a id="t-supervisor"></a>**Supervisor** | A chip that monitors the supplies and faults |
| <a id="t-ripple"></a>**Ripple** | Small fluctuations of the supply voltage that disturb precise measurements |
| <a id="t-switching-converters"></a>**Switching converters** | Efficient circuits that convert one voltage to another. They generate noise |
| <a id="t-leakage"></a>**Leakage** | A tiny current that flows where it should not, for example through dirt on the board. It disturbs low-current measurement |

### Units and notation

| Term | Meaning |
|---|---|
| <a id="t-amps"></a>**mA, µA, nA, picoampere** | One thousandth, millionth, billionth and trillionth of an ampere |
| <a id="t-bits"></a>**Bits** | A measure of resolution: 12 bits is 4096 steps, 16 bits is 65,536 steps |
| <a id="t-sps"></a>**MSPS, kSPS** | Million and thousand samples per second: how many times per second the signal is measured or updated |
