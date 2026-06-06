(INIT)
    @COUNTER
    M=0

(WRITEWORD)
    // D = COUNTER - 8192
    @8192
    D=A
    @COUNTER
    D=M-D

    // Jump to END if D = 0 (if COUNTER = 8192)
    @END
    D;JEQ

    // Get the next pixel address
    @COUNTER
    D=M

    @SCREEN
    A=D+A

    // Write 
    M=-1

    // Increment the COUNTER
    @COUNTER
    M=M+1

    // Go to next word
    @WRITEWORD
    0;JMP


(END)
    @END
    0;JMP
