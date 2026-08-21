import numpy as np

from .P1_elementary_logic_gates import *
from .P1_multi_way_logic_gates import Mux4Way16
from .P1_16bit_logic_gates import MuxN
from .P2_Adding import ALU
from .P3_sequential_chips import RegisterN, RegisterNFast, PC, RAMFast, RAM16K
from .chip import *
from .clock import Clock



class Computer(Chip):
    def __init__(
        self, 
        name=None, 
        num_inputs=1, 
        num_outputs=0, 
        input_names = None, 
        output_names=None,
        fast=False
        ):

        input_names = input_names or ["reset"]

        super().__init__(name, num_inputs, num_outputs, input_names, output_names)

        self.fast = fast

        self.reset = [False]

        self.rom32k = ROM32K()
        self.cpu = CPU(fast=fast)
        self.memory = Memory(fast=fast)




    def set_input(self):
        pc = self.cpu.pc_output
        # Setup memory using previous CPU values
        outM = self.cpu.outM
        writeM = self.cpu.writeM
        addressM = self.cpu.addressM
        self.memory.set_input(outM + addressM + [writeM])

        # Read previous memory
        inM = self.memory.get_output()

        # Setup CPU
        pc = to_index(pc)   # >:(
        instruction = self.rom32k[pc]

        reset = self.reset
        if self.fast:
            self.cpu.set_input_fast(instruction + inM + reset)
        else:
            self.cpu.set_input(instruction + inM + reset)

    
    def on_clock(self, clk):
        self.set_input()
        self.cpu.on_clock(clk)
        self.memory.on_clock(clk)


    def load_instructions(self, file_path):
        self.rom32k.load_instructions(file_path)



class CPU(Chip):
    """

    """

    def __init__(self, name=None, num_inputs=16 + 16 + 1, num_outputs=16 + 1 + 15 + 15, input_names = None, output_names=None, fast=False):
        input_names = input_names or [f"i_{i}" for i in range(16)] + [f"inM_{i}" for i in range(16)] + ["reset"]
        output_names = output_names or [f"outM_{i}" for i in range(16)] + ["WriteM"] + [f"addressM_{i}" for i in range(15)] + [f"PC_{i}" for i in range(15)]

        super().__init__(name, num_inputs, num_outputs, input_names, output_names)
        self.mux16 = MuxN(16)
        self.a_reg = RegisterNFast(16) if fast else RegisterN(16)
        self.d_reg = RegisterNFast(16) if fast else RegisterN(16)
        self.pc = PC(fast=fast)
        self.alu = ALU()

        self._and = And()
        self._or = Or()
        self._not = Not()

        # CPU inputs
        self.instruction = [False]*16
        self.inM = [False]*16
        self.reset = False

        # CPU outputs
        self.outM = [False]*16
        self.writeM = False
        self.addressM = [False]*15
        self.pc_output = [False]*15

        # ALU stuff
        self.zr = False
        self.ng = False


    def get_output(self):
        return self.outM + [self.writeM] + self.addressM + self.pc_output
    
    
    def set_input(self, inputs=None):
        """
        Sets up inputs for the D-register, A-register and PC. 
        """
        if inputs is not None:
            inputs = self.input_handling(inputs, self.num_inputs, "(16-bit instruction, 16-bit inM, 1-bit reset)")
            self.instruction = inputs[0:16]
            self.inM = inputs[16:32]
            self.reset = inputs[32]

        # Evaluate writeM output (=load signal to RAM)
        is_C_instruction = self.instruction[15]
        is_A_instruction = self._not.compute([is_C_instruction])[0]

        a_bit = self.instruction[12]

        # ALU control
        zx = self.instruction[11]
        nx = self.instruction[10]
        zy = self.instruction[9]
        ny = self.instruction[8]
        f  = self.instruction[7]
        no = self.instruction[6]

        is_dest_A = self.instruction[5]
        is_dest_D = self.instruction[4]
        is_dest_M = self.instruction[3]

        j1 = self.instruction[2]
        j2 = self.instruction[1]
        j3 = self.instruction[0]    

        # WriteM = T(d3)
        self.writeM = self._and.compute([is_C_instruction, is_dest_M])[0]


        # === Compute ALU ===
        
        # Set x
        x = self.d_reg.get_output()

        # Set y: y = inM if a-bit else a_reg_out
        sel = a_bit
        a_reg_output = self.a_reg.get_output()
        y = self.mux16.compute([sel] + a_reg_output + self.inM)

        # Compute ALU
        alu_output = self.alu.compute(x + y + [zx, nx, zy, ny, f, no])
        self.outM = alu_output[:16]
        self.zr = alu_output[16]
        self.ng = alu_output[17]


        # === Set D register ===

        # Load D register with outM if instruction is C-instruction AND desination = D (D2 == 1)
        # Load = T(d2)
        load_d_reg = self._and.compute([is_C_instruction, is_dest_D])
        self.d_reg.set_input(self.outM + load_d_reg)


        # === Set A register ===

        # Input outM  (to the A-register) if C-instruction else (A-instruction) input A-instruction.  
        sel = [is_C_instruction]
        a_reg_input = self.mux16.compute(sel + self.instruction + self.outM) 

        # Load A register if instruction is A-instruction or destination is A register. 
        # Load = ~T + d1
        load_a_reg = self._or.compute([is_A_instruction, is_dest_A])
        self.a_reg.set_input(a_reg_input + load_a_reg)

        # === Load PC ===

        # Load PC if instruction is A-instruction and jump condition matches ALU evaluation.
        # T & ((j2)(zr) + (j1)(ng) + (j1)(j2)(j3) + (j3)~(ng)~(zr))
        #        = 0         < 0          JMP            > 0
        alu_eq_0 = self._and.compute([j2, self.zr])
        alu_lt_0 = self._and.compute([j1, self.ng])
        
        not_ng = self._not.compute([self.ng])
        not_zr = self._not.compute([self.zr])
        not_ng_not_zr = self._and.compute(not_ng + not_zr)
        alu_gt_0 = self._and.compute(not_ng_not_zr + [j3])

        j1j2 = self._and.compute([j1, j2])
        unconditional_jmp = self._and.compute(j1j2 + [j3])

        eq_or_lt = self._or.compute(alu_eq_0 + alu_lt_0)
        jmp_or_gt = self._or.compute(unconditional_jmp + alu_gt_0)
        eq_or_lt_or_jmp_or_gt = self._or.compute(eq_or_lt + jmp_or_gt)

        load_pc = self._and.compute([is_C_instruction] + eq_or_lt_or_jmp_or_gt)
        a_reg_output = self.a_reg.get_output()
        self.pc.set_input(a_reg_output + load_pc + [True, self.reset])


    def set_input_fast(self, inputs=None):
        if inputs is not None:
            self.instruction = inputs[0:16]
            self.inM = inputs[16:32]
            self.reset = inputs[32]

        # Evaluate writeM output (=load signal to RAM)
        is_C_instruction = self.instruction[15]
        is_A_instruction = not is_C_instruction

        a_bit = self.instruction[12]

        # ALU control
        zx = self.instruction[11]
        nx = self.instruction[10]
        zy = self.instruction[9]
        ny = self.instruction[8]
        f  = self.instruction[7]
        no = self.instruction[6]

        is_dest_A = self.instruction[5]
        is_dest_D = self.instruction[4]
        is_dest_M = self.instruction[3]

        j1 = self.instruction[2]
        j2 = self.instruction[1]
        j3 = self.instruction[0]    

        # WriteM = T(d3)
        self.writeM = is_C_instruction and is_dest_M


        # === Compute ALU ===
        
        # Set x
        x = self.d_reg.get_output()

        # Set y: y = inM if a-bit else a_reg_out
        sel = a_bit
        a_reg_output = self.a_reg.get_output()
        y = self.mux16.fast_compute([sel] + a_reg_output + self.inM)

        # Compute ALU
        alu_output = self.alu.fast_compute(x + y + [zx, nx, zy, ny, f, no])
        self.outM = alu_output[:16]
        self.zr = alu_output[16]
        self.ng = alu_output[17]


        # === Set D register ===

        # Load D register with outM if instruction is C-instruction AND desination = D (D2 == 1)
        # Load = T(d2)
        load_d_reg = is_C_instruction and is_dest_D
        self.d_reg.set_input(self.outM + [load_d_reg])


        # === Set A register ===

        # Input outM  (to the A-register) if C-instruction else (A-instruction) input A-instruction.  
        sel = [is_C_instruction]
        a_reg_input = self.mux16.fast_compute(sel + self.instruction + self.outM) 

        # Load A register if instruction is A-instruction or destination is A register. 
        # Load = ~T + d1
        load_a_reg = is_A_instruction or is_dest_A
        self.a_reg.set_input(a_reg_input + [load_a_reg])

        # === Load PC ===

        # Load PC if instruction is A-instruction and jump condition matches ALU evaluation.
        # T & ((j2)(zr) + (j1)(ng) + (j1)(j2)(j3) + (j3)~(ng)~(zr))
        #        = 0         < 0          JMP            > 0
        alu_eq_0 = j2 and self.zr
        alu_lt_0 = j1 and self.ng
        
        not_ng = not self.ng
        not_zr = not self.zr
        not_ng_not_zr = not_ng and not_zr
        alu_gt_0 = not_ng_not_zr and j3

        j1j2 = j1 and j2
        unconditional_jmp = j1j2 and j3

        eq_or_lt = alu_eq_0 or alu_lt_0
        jmp_or_gt = unconditional_jmp or alu_gt_0
        eq_or_lt_or_jmp_or_gt = eq_or_lt or jmp_or_gt

        load_pc = is_C_instruction and eq_or_lt_or_jmp_or_gt
        a_reg_output = self.a_reg.get_output()
        self.pc.set_input_fast(a_reg_output + [load_pc] + [True, self.reset])



    def on_clock(self, clk):
        """
        Propagate the clock signal to the D-register, A-register and Program counter.

        Args:
            clk (bool | int): Current clock level
        """
        self.d_reg.on_clock(clk)
        self.a_reg.on_clock(clk)
        self.pc.on_clock(clk)
        
        self.addressM = self.a_reg.get_output()[:15]
        self.pc_output = self.pc.get_output()



class ROM32K(Chip):
    def __init__(self, name=None, num_inputs=15, num_outputs=16, input_names=None, output_names=None):
        input_names = input_names or [f"address_{i}" for i in range(num_inputs)]
        output_names = output_names or [f"out{i}" for i in range(num_outputs)]

        super().__init__(name, num_inputs, num_outputs, input_names, output_names)

        # Initialize memory
        self.memory = np.zeros((2**num_inputs, num_outputs), dtype=np.uint8)
        self.program_length = 0
        

    def load_instructions(self, rom_data=None, file_path=None):
        if rom_data is not None:
            self._load_rom_data(rom_data)
        elif file_path is not None:
            self._load_rom_from_file(file_path)
        # else memory stays zero


    def _load_rom_data(self, rom_data):
        """
        Supports list of lists or numpy array
        """
        rom_array = np.array(rom_data, dtype=np.uint8)  # convert to np array
        num_rows = rom_array.shape[0]

        # write each row to memory
        self.memory[:num_rows] = rom_array
        self.program_length = num_rows


    def _load_rom_from_file(self, file_path):
        self.program_length = 0
        with open(file_path, "r") as file:
            for line_num, line in enumerate(file):
                try:
                    instr = int(line.strip(), 2)
                except ValueError:
                    print(f"Invalid line {line_num}: {line}")
                    continue
                self[line_num] = instr  # uses __setitem__ and converts to bool automatically

    
    def __getitem__(self, address):
        idx = to_index(address)
        if idx >= self.program_length:
            return [False]*self.num_outputs
        return self.memory[idx].astype(bool).tolist()
    

    def __setitem__(self, address, value):
        idx = to_index(address)

        if isinstance(value, int):
            value = int_to_bool_list(value, self.num_outputs)
        if isinstance(value, np.ndarray):
            self.memory[idx] = value.astype(np.uint8)
        else:
            self.memory[idx] = np.array(value, dtype=np.uint8)

        if idx >= self.program_length:
            self.program_length = idx + 1




class Memory(Chip):
    RAM_SIZE = 2**14        # 16k
    SCREEN_SIZE = 2**13     # 8k
    SCREEN_BASE = RAM_SIZE
    KBD_ADDRESS = RAM_SIZE + SCREEN_SIZE  # single keyboard address

    def __init__(self, name=None, num_inputs=16 + 15 + 1, num_outputs=16, input_names = None, output_names=None, fast=False):
        input_names = input_names or [f"in_{i}" for i in range(16)] + [f"address{i}" for i in range(15)] + ["load"]
        output_names = output_names or [f"out{i}" for i in range(16)]
        super().__init__(name, num_inputs, num_outputs, input_names, output_names)

        self.fast = fast
        self.ram16k = RAMFast(14)
        self.screen = Screen()
        self.keyboard = Keyboard()
        self.dmux = Dmux()
        self.mux4way16 = Mux4Way16()

        self.input_val = [False]*16
        self.address = [False]*15
        self.load = False

        # Flat memory for fast access
        total_size = self.KBD_ADDRESS + 1


    def set_input(self, inputs=None):
        if inputs is not None:
            inputs = self.input_handling(inputs, self.num_inputs, "(16 inputs, 15 address, 1 load)")
            self.input_val = inputs[0:16]
            self.address = inputs[16:31]
            self.load = inputs[31]

        sel = self.address[14]

        # If address < 16384 (address < 2^14 = (address[14] == 1)): load ram
        if self.fast:
            load_ram, load_screen = self.dmux.fast_compute([self.load, sel])
        else:
            load_ram, load_screen = self.dmux.compute([sel, self.load])
        self.ram16k.set_input(self.input_val + self.address[:14] + [load_ram])
        self.screen.set_input(self.input_val + self.address[:13] + [load_screen])


    def get_output(self):
        # returns inM and uses mux to choose  
        sel0 = self.address[13]
        sel1 = self.address[14]

        outputs = []
        ram_out = self.ram16k.get_output(self.address[:14])

        outputs.extend(ram_out)
        outputs.extend(ram_out)  # Two of the mux inputs are RAM
        screen_out = self.screen.get_output(self.address[:13])
        outputs.extend(screen_out)
        kbd_out = self.keyboard.get_output()
        outputs.extend(kbd_out)

        if self.fast:
            inM = self.mux4way16.fast_compute([sel0, sel1] + outputs)
        else:
            inM = self.mux4way16.compute([sel0, sel1] + outputs)
        return inM


    def on_clock(self, clk):
        """
        Propagate the clock signal to all internal registers.

        On a rising clock edge:
        - Only the register whose load signal is asserted
          will latch the input value
        - All other registers retain their previous state

        Args:
            clk (bool | int): Current clock level
        """
        self.ram16k.on_clock(clk)
        self.screen.on_clock(clk)
        # Keyboard is combinational; no clock needed


    def __setitem__(self, address, value):
        if address == self.KBD_ADDRESS:
            return  # ignore writes to keyboard
        if isinstance(value, np.ndarray):
            value_list = value.astype(bool).tolist()
        else:
            value_list = value

        # Write back to the chip if address is in RAM/Screen
        if address < self.RAM_SIZE:
            addr_bits = int_to_bool_list(address, 14)
            self.ram16k[addr_bits] = value_list
        elif address < self.KBD_ADDRESS: 
            addr_bits = int_to_bool_list(address - self.SCREEN_BASE, 13)
            self.screen[addr_bits] = value_list
        # Do not write to keyboard (read-only)


    def __getitem__(self, address):

        if address < self.RAM_SIZE:
            return self.ram16k.memory[address].astype(bool).tolist()

        elif address < self.KBD_ADDRESS:
            idx = address - self.SCREEN_BASE
            return self.screen.ram8k.memory[idx].astype(bool).tolist()

        elif address == self.KBD_ADDRESS:
            return self.keyboard.get_output()

        return [False]*16



class Screen(Chip):
    def __init__(self, name=None, num_inputs=16 + 13 + 1, num_outputs=16, input_names = None, output_names=None):
        input_names = input_names or [f"in_{i}" for i in range(16)] + [f"adrs_{i}" for i in range(13)] + ["load"]
        output_names = output_names or [f"out_{i}" for i in range(16)]
        super().__init__(name, num_inputs, num_outputs, input_names, output_names)
                
        self.address = [False]*13
        self.in_val = [False]*16
        self.ram8k = RAMFast(13)


    def __getitem__(self, address):
        """
        Used for reading using indexing: value = RAM[address]
        This performs a slow combinational read and updates self.address.

        Args:
            address (list[bool]): 13-bit address

        Returns:
            list[bool]: 16-bit value stored at the addressed register
        """
        address = self.input_handling(address, 13)
        return self.ram8k.get_output(address)
    

    def __setitem__(self, address, value):
        """
        Used for writing using indexing: RAM[address] = value
        This performs a slow combinational write and updates self.address and self.in_val.

        NOTE:
        - This does NOT force a write by itself.
        - Whether a write occurs depends on the current value of load
          and the next clock edge.

        Args:
            address (list[bool]): 13-bit address
            value (list[bool]): 16-bit input value
        """
        self.address = self.input_handling(address, 13, "13-bit address")
        self.in_val = self.input_handling(value, 16, "16-bit input")
        self.set_input()


    def get_output(self, address):
        address = self.input_handling(address, 13, "13-bit address")
        return self.ram8k.get_output(address)
    
    
    def set_input(self, inputs=None):
        if inputs is not None:
            self.load_screen = inputs[29]
            self.ram8k.set_input(inputs)
    

    def on_clock(self, clk):
        self.ram8k.on_clock(clk)


    def get_framebuffer(self):
        return self.ram8k.memory
    


class Keyboard(Chip):
    def __init__(self):
        super().__init__(num_inputs=0, num_outputs=16)
        self.keycode = [False]*16

    def set_key(self, code):
        self.keycode = int_to_bool_list(code, 16)

    def get_output(self):
        return self.keycode
        

if __name__ == "__main__":
    mem = Memory()

    # === Test RAM writes and reads ===
    print("Testing RAM...")
    for addr in [0, 1, 1234, 16383]:  # some sample addresses in RAM
        value = np.random.randint(0, 2**16)
        mem[addr] = [(value >> i) & 1 for i in range(16)]
        read_val = bool_list_to_int(mem[addr])
        assert read_val == value, f"RAM failed at {addr}: got {read_val}, expected {value}"
    print("RAM test passed!")

    # === Test Screen writes and reads ===
    print("Testing Screen...")
    for addr in [0, 1, 2000, 8191]:  # sample addresses in Screen
        value = np.random.randint(0, 2**16)
        mem[Memory.SCREEN_BASE + addr] = [(value >> i) & 1 for i in range(16)]
        read_val = bool_list_to_int(mem[Memory.SCREEN_BASE + addr])
        assert read_val == value, f"Screen failed at {addr}: got {read_val}, expected {value}"
    print("Screen test passed!")

    # === Test Keyboard read ===
    print("Testing Keyboard...")
    mem.keyboard.set_key(0xABCD)
    mem.on_clock(True)
    mem.on_clock(False)
    read_val = bool_list_to_int(mem[Memory.KBD_ADDRESS])
    assert read_val == 0xABCD, f"Keyboard failed: got {read_val}, expected 0xABCD"
    print("Keyboard test passed!")

    # === Test flat memory array consistency ===
    print("Testing flat memory consistency...")
    # Check a few random addresses
    for addr in [0, 1000, Memory.SCREEN_BASE + 500, Memory.KBD_ADDRESS]:
        flat_val = bool_list_to_int(mem.flat_mem[addr])
        index_val = bool_list_to_int(mem[addr])
        assert flat_val == index_val, f"Flat memory mismatch at {addr}"
    print("Flat memory consistency test passed!")

    print("All Memory tests passed!")