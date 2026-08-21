import pygame

# Interface
from .pygame_screen import PygameScreen
from .pygame_keyboard import PygameKeyboard

# Hardware
from course_projects.P5_hack_computer import *
from course_projects.clock import Clock

# Convert code to binary
from course_projects.P6_hack_assembler import Assembler


class Emulator:
    def __init__(self, fps = 30, screen=None, keyboard=None, computer=None):
        self.computer = computer if computer else Computer()
        self.keyboard = keyboard if keyboard else PygameKeyboard()
        self.screen = screen if screen else PygameScreen(self.computer.memory.screen)

        self.clock = Clock()
        self.clock.subscribe([computer])
            

    def tick(self):
        # advance hardware
        self.clock.tick()


    def poll_input(self):
        # read keyboard and write to hardware keyboard.
        # Polled once per redraw rather than once per cycle -
        # keyboard state doesn't need cycle-level accuracy and
        # pygame.event.get() is comparatively expensive.
        keycode = self.keyboard.update()
        self.computer.memory.keyboard.set_key(keycode)


    def render(self):
        self.screen.draw_screen()


if __name__ == "__main__":
    """
    Example use of the emulator.
    """

    computer = Computer(fast=True)

    # Create emulator object
    emu = Emulator(
        fps = 1,
        screen=PygameScreen(computer.memory.screen),
        keyboard=PygameKeyboard(),
        computer=computer
    )
    
    # Get file path to binary instructions and optionally assemble if not done.
    input_path = "programs/keyboard_fill.asm"
    output_path = "programs/keyboard_fill.hack"
    assembler = Assembler()

    assembler.assemble(input_path, output_path) # Optional


    emu.computer.rom32k.load_instructions(file_path=output_path)


    cycles_per_redraw = 5000
    import time

    while True:



        start = time.time()
        for _ in range(cycles_per_redraw):
            emu.tick()

        emu.poll_input()
        emu.render()

        end = time.time()
        print(1/(end-start)*cycles_per_redraw, "cpu cycles/sec")