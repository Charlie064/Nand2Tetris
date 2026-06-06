# Nand2Tetris Hack Computer Emulator

This project is an emulator for the Hack computer from the Nand2Tetris course. It provides a graphical interface for the Hack computer using Pygame, including keyboard and screen emulation.

## Features
- Full Hack computer emulation
- Pygame-based screen and keyboard interface
- Easy to run and extend

## Requirements
- Python 3.7+
- [Pygame](https://www.pygame.org/) (`pip install pygame`)

## Installation
Clone this repository:

```bash
git clone https://github.com/Charlie064/Nand2Tetris.git
cd Nand2Tetris
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Or install Pygame manually:

```bash
pip install pygame
```

## Usage

Assuming you have the following files:
- `pygame_screen.py` (contains `PygameScreen` class)
- `pygame_keyboard.py` (contains `PygameKeyboard` class)
- Your main Hack computer class (e.g., `HackComputer`)

Example usage:

```python
from pygame_screen import PygameScreen
from pygame_keyboard import PygameKeyboard
from hack_computer import HackComputer  # Replace with your actual class/file name

screen = PygameScreen()
keyboard = PygameKeyboard()
hack = HackComputer(screen=screen, keyboard=keyboard)

hack.run()  # Or your main loop method
```

## Running the Emulator

1. Make sure your `pygame_screen.py`, `pygame_keyboard.py`, and Hack computer class are in the same directory.
2. Create a main script (e.g., `run_emulator.py`) with the example code above.
3. Run the emulator:

```bash
python run_emulator.py
```

## Notes
- Ensure your Hack computer class is designed to accept `screen` and `keyboard` objects as arguments.
- The `PygameScreen` and `PygameKeyboard` classes should provide the necessary interface expected by your Hack computer implementation.

## License
MIT
