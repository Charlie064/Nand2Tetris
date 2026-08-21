// This code exist under NAND2TETRIS/programs aswell.
// Fill: 
//  if key_pressed: fill screen black
//  else: fill screen white

(LOOP)

    (KEY_STATUS)
        // Read keyboard
        @KBD
        D=M

        // Jump to KEY_NOT_PRESSED if RAM[KBD] = 0
        @KEY_NOT_PRESSED
        D;JEQ


        (KEY_PRESSED)
            @colour
            M=-1
            @FILL
            0;JMP

        (KEY_NOT_PRESSED)
            @colour
            M=0


    (FILL)

        (INIT)
            @counter
            M=0

        (WRITEWORD)
            // D = counter - 8192
            @8192
            D=A
            @counter
            D=M-D

            // Jump to LOOP if D = 0 (if counter = 8192)
            @LOOP
            D;JEQ

            // Get the next pixel address
            @counter
            D=M

            // Store pixel index
            @SCREEN
            D=D+A
            @pixel_index
            M=D

            
            @colour
            D=M

            // Select pixel
            @pixel_index
            A=M

            // RAM[pixel_index] = colour
            M=D

            // Increment the counter
            @counter
            M=M+1

            // Go to next word
            @WRITEWORD
            0;JMP