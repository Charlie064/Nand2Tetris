# Hack Computer — Built From NAND Gates Up

A full 16-bit computer, simulated in Python, starting from a single `Nand` gate.

No CPU library, no `+` or `and` shortcuts for the hardware — every gate, adder, register, RAM chip, ALU, CPU, and the machine-code assembler that feeds it, is built from scratch and composed layer by layer into a working computer that runs real `.hack` binaries and draws to a live screen.

![Pong running on the simulated Hack computer](docs/pong.gif)

*Not a screen recording — sampled from simulated screen memory and played back at 62x (~5.4 min compressed to 5.2s).*

<!-- PLACEHOLDER: GIF of `python -m hack_emulator.emulator` running fill_screen.asm live -->

`programs/Pong.asm` is the real, unmodified compiled-Jack Pong from the Nand2Tetris course — it runs correctly on this computer, gates and all, but its `Sys.init` setup routine takes several million simulated cycles to construct its objects before the first pixel is drawn, so it's shown here sped up rather than as a live demo. `programs/fill_screen.asm` is a small hand-written program that's instant to run and is what `python -m hack_emulator.emulator` launches by default — a fast way to see the computer actually executing in real time.

## What's actually simulated

Every layer below is real gate/chip-level logic, not a shortcut:

- **Elementary gates** — `Nand` → `Not`, `And`, `Or`, `Xor`, `Mux`, `Dmux`, and their 16-bit / multi-way variants
- **Arithmetic** — half/full adders → 16-bit adder → the full ALU (18 instruction variants from 6 control bits)
- **Sequential logic** — `DFF` → `Bit` → `RegisterN` → `RAM8` → `RAM64` → `RAM512` → `RAM4K` → `RAM16K`, plus the program counter
- **The CPU** — instruction decode, ALU control, register load logic, jump logic — the full Hack instruction set
- **Memory-mapped I/O** — screen and keyboard wired directly into the address space, exactly like the real Hack platform
- **An assembler** — turns `.asm` source into the `.hack` binary the CPU actually executes
- **A live front end** — Pygame renders the memory-mapped screen and feeds keyboard input back into hardware, in real time

## Two ways to run it

- **Gate-level mode** — every tick walks the full chip hierarchy down to individual NAND gates. Slow, but it's the actual circuit, not an approximation of one. ~200 cycles/sec.
- **Fast mode** (`fast=True`) — same architecture, same instruction semantics, but skips gate-by-gate evaluation for direct boolean logic so it's actually usable for running programs in real time. ~17,000 cycles/sec.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m hack_emulator.emulator
```

## Project layout

```
course_projects/   gates → arithmetic → sequential chips → CPU → computer → assembler
hack_emulator/      Pygame screen/keyboard front end + emulator loop
programs/           example .asm/.hack programs
useful_tools/       misc dev tooling
```

## License
MIT
