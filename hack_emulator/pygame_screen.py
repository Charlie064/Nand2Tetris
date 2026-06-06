import pygame
import numpy as np



class PygameScreen():
    def __init__(self, screen_memory):
        self.screen_width = 512
        self.screen_hight = 256

        self.screen_memory = screen_memory

        self.rgb = np.zeros((256, 512, 3), dtype=np.uint8)


        # Initialise window
        pygame.init()
        self.window = pygame.display.set_mode((self.screen_width, self.screen_hight))
        pygame.display.set_caption("Hack Screen")
 


    def draw_screen(self):
        sb = self.screen_memory.get_framebuffer()
        # Convert memory to pixels
        sb = sb.reshape(256, 32, 16)
        sb = sb.reshape(256, 512)

        # Create RGB image

        self.rgb[sb == 1] = [0, 0, 0]
        self.rgb[sb == 0] = [255, 255, 255]
        
        surface = pygame.surfarray.make_surface(self.rgb.swapaxes(0, 1))

        self.window.blit(surface, (0, 0))
        pygame.display.flip()

        

