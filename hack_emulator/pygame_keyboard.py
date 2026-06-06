import pygame
import sys

class PygameKeyboard:
    def __init__(self):
        self.keycode = 0
        
        letter_keys = {
            getattr(pygame, f"K_{chr(c)}"): (chr(c), chr(c).upper())
            for c in range(ord("a"), ord("z")+1)
        }

        digit_keys = {
            pygame.K_1: ("1","!"),
            pygame.K_2: ("2","\""),
            pygame.K_3: ("3","#"),
            pygame.K_4: ("4","¤"),
            pygame.K_5: ("5","%"),
            pygame.K_6: ("6","&"),
            pygame.K_7: ("7","/"),
            pygame.K_8: ("8","("),
            pygame.K_9: ("9",")"),
            pygame.K_0: ("0","=")
        }

        symbol_keys = {
            pygame.K_SPACE: (' ', ' '),
            pygame.K_MINUS: ('-', '_'),
            pygame.K_PLUS: ('+', '?'),
            pygame.K_GREATER: ('<', '>'),
            pygame.K_COMMA: (',', ';'),
            pygame.K_QUOTE: ("'", '*'),
            pygame.K_PERIOD: ('.', ':'),
        }

        special_hack_keys = {
            pygame.K_RETURN: 128,
            pygame.K_BACKSPACE: 129,
            pygame.K_LEFT: 130,
            pygame.K_UP: 131,
            pygame.K_RIGHT: 132,
            pygame.K_DOWN: 133,
            pygame.K_HOME: 134,
            pygame.K_END: 135,
            pygame.K_PAGEUP: 136,
            pygame.K_PAGEDOWN: 137,
            pygame.K_INSERT: 138,
            pygame.K_DELETE: 139,
            pygame.K_ESCAPE: 140,
        }

        fn_keys = {getattr(pygame, f"K_F{i}"): 140+i for i in range(1,13)}

        self.KEYMAP = letter_keys | digit_keys | symbol_keys
        self.SPECIAL = special_hack_keys | fn_keys

    def update(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.display.quit(), sys.exit()
            if event.type == pygame.KEYUP:
                self.keycode = 0
                continue

            if event.type != pygame.KEYDOWN:
                continue

            self.keycode = self._decode_key(event)

        return self.keycode


    def _decode_key(self, event):
        if event.key in self.SPECIAL:
            return self.SPECIAL[event.key]

        if event.unicode:
            return ord(event.unicode)

        return self.keycode