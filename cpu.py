class CPU:
    """
    A MIPS CPU simulator implementing a single-cycle instruction processing loop with 32 registers and a program counter.

    Utilizes a classic single-cycle datapath for fetch() -> decode() -> execute() -> memory_access() (if applicable) -> write_back() sequentially, iterating through instructions to read from and write to 32 available registers (0 is hard-wired to 0) or special hi/lo registers. Utilizes Python dictionaries for simulated memory (no fixed RAM size).
    """
    def __init__(self, initial_program: list[str] | None = None) -> None:
        """
        Creates the CPU simulator with the necessary variables and dictionaries.

        Initializes 32 MIPS registers ($0 to $31), $zero should always be 0 and write operations will enforce this. Initializes the program counter to 0 (will increase by 4 each fetch operation). Initializes the hi/lo registers to 0 as well as the instruction memory and data memory to empty dictionaries (note that data_memory is not limited to the normal MIPS memory constraints). Establishes the lookup tables for the registers and the functions/opcodes. Finally, calls load_program() to start a program if one is provided on instantiation.
        """
        self.cache_enabled = False
        self.registers = [0] * 32
        self.pc = 0
        self.hi = 0
        self.lo = 0
        self.instruction_memory = {} #Dictionary for instruction memory: {address: instruction_string}
        self.data_memory = {}
        self.register_map = {"$zero": 0, "$at": 1, "$v0": 2, "$v1": 3, "$a0": 4, "$a1": 5, "$a2": 6, "$a3": 7, "$t0": 8, "$t1": 9, "$t2": 10, "$t3": 11, "$t4": 12, "$t5": 13, "$t6": 14, "$t7": 15, "$s0": 16, "$s1": 17, "$s2": 18, "$s3": 19, "$s4": 20, "$s5": 21, "$s6": 22, "$s7": 23, "$t8": 24, "$t9": 25, "$k0": 26, "$k1": 27, "$gp": 28, "$sp": 29, "$fp": 30, "$ra": 31}
        self.register_names = {v: k for k, v in self.register_map.items()} #Reverse register name lookup for display_state()
        self.r_type_funct = {"add": 0x20, "addu": 0x21, "and": 0x24, "div": 0x1A, "divu": 0x1B, "jalr": 0x09, "jr": 0x08, "mfhi": 0x10, "mthi": 0x11, "mflo": 0x12, "mtlo": 0x13, "mult": 0x18, "multu": 0x19, "nor": 0x27, "or": 0x25, "sll": 0x00, "sra": 0x03, "srl": 0x02, "slt": 0x2A, "sltu": 0x2B, "sub": 0x22, "subu": 0x23, "xor": 0x26}
        self.i_type_opcode = {"addi": 0x08, "addiu": 0x09, "andi": 0x0C, "beq": 0x04, "bgez": 0x01, "bgezal": 0x01, "bgtz": 0x07, "blez": 0x06, "bltz": 0x01, "bltzal": 0x01, "bne": 0x05, "lb": 0x20, "lbu": 0x24, "lh": 0x21, "lhu": 0x25, "lui": 0x0F, "lw": 0x23, "lwl": 0x22, "lwr": 0x26, "ori": 0x0D, "sb": 0x28, "sh": 0x29, "slti": 0x0A, "sltiu": 0x0B, "sw": 0x2B, "swl": 0x2A, "swr": 0x2E, "xori": 0x0E}
        self.j_type_opcode = {"j": 0x02, "jal": 0x03}
        if initial_program:
            self.load_program(initial_program)

    def fetch(self) -> str | int:
        """
        Handles the fetch stage of the single-cycle datapath.

        Gets the next instruction in instruction_memory, advances the program counter by 4 (word-aligned), and returns the instruction. If there is no instruction, returns 0 (EOF) instead.
        """
        instruction = self.instruction_memory.get(self.pc, 0)
        self.pc += 4
        return instruction

    def load_program(self, instructions: list) -> None:
        """
        Populates the instruction memory with a given set of instructions, assigning them to a particular program counter value.

        Provides basic validation that the instructions are in valid format (list) and that the program is 256 instructions or less before loading instructions into instruction_memory.
        """
        if not isinstance(instructions, list):
            raise TypeError("Instructions must be a list")
        if not instructions:
            raise ValueError("Program must contain at least one instruction")
        #Limited to 256 instructions to simulate hardware constraints
        if len(instructions) > 256:
            raise ValueError("Program too large")
        for i, instruction in enumerate(instructions):
            if not isinstance(instruction, str) or not instruction.strip():
                raise TypeError(f"Instruction at index {i} must be a non-empty string, got: {type(instruction)}")
            self.instruction_memory[i * 4] = instruction.strip()

    def decode(self, instruction: str | int) -> dict:
        """
        Decode stage of the single-cycle datapath.

        Splits the instruction into opcodes and operands to be handled by parser(). Raises ValueError if instruction is 0 (EOF). Safety check as this should be handled by run() before decode() is called.
        """
        if instruction == 0:
            raise ValueError("End of program reached.")
        split_instruction = instruction.replace(',', '').split(' ')
        op_code = split_instruction[0]
        operands = split_instruction[1:]
        return self.parser(op_code, operands)

    def parser(self, op_code: str, operands: list[str]) -> dict:
        """
        Parses the op_code and splits operands into a standardized instruction dictionary

        Determines opcode type, resolves registers/immediates/labels, populates relevant fields, and raises ValueError for invalid cases.
        """
        def get_imm_or_label(operand: str) -> int | str:
            """
            Gets the imm value or returns the label if the value is not an imm value.
            """
            try:
                return int(operand)
            except ValueError:
                return operand

        def get_reg(operand: str) -> int:
            """
            Looks up register and raises a ValueError if it's invalid
            """
            reg = self.register_map.get(operand)
            if reg is None:
                instr_addr = self.pc - 4
                raise ValueError(f"Invalid register {operand} at address 0x{instr_addr:08X}")
            return reg
            
        parsed_instruction = {"type": None, "opcode": op_code, "opcode_bin": None, "funct": None, "rd": None, "rs": None, "rt": None, "shamt": None, "imm": None, "address": None}
        if op_code in self.r_type_funct:
            parsed_instruction["type"] = "R"
            parsed_instruction["opcode_bin"] = 0x00 #Hex code used for consistency
            parsed_instruction["funct"] = self.r_type_funct.get(op_code)
            if len(operands) == 3:
                if op_code in ["sll", "sra", "srl"]:
                    parsed_instruction["rd"] = get_reg(operands[0])
                    parsed_instruction["rt"] = get_reg(operands[1])
                    parsed_instruction["shamt"] = get_imm_or_label(operands[2])
                else:
                    parsed_instruction["rd"] = get_reg(operands[0])
                    parsed_instruction["rs"] = get_reg(operands[1])
                    parsed_instruction["rt"] = get_reg(operands[2])
            elif len(operands) == 2:
                if op_code == "jalr":
                    parsed_instruction["rd"] = get_reg(operands[0])
                    parsed_instruction["rs"] = get_reg(operands[1])
                else:
                    parsed_instruction["rs"] = get_reg(operands[0])
                    parsed_instruction["rt"] = get_reg(operands[1])
            elif len(operands) == 1:
                if op_code in ["mfhi", "mflo"]:
                    parsed_instruction["rd"] = get_reg(operands[0])
                else:
                    parsed_instruction["rs"] = get_reg(operands[0])
                    if op_code == "jalr":
                        parsed_instruction["rd"] = get_reg("$ra")
            else:
                raise ValueError(f"Invalid R-type opcode: {op_code}")
        elif op_code in self.i_type_opcode:
            parsed_instruction["type"] = "I"
            parsed_instruction["opcode_bin"] = self.i_type_opcode.get(op_code)
            if len(operands) == 3:
                if op_code in ["beq", "bne"]:
                    parsed_instruction["rs"] = get_reg(operands[0])
                    parsed_instruction["rt"] = get_reg(operands[1])
                    parsed_instruction["imm"] = get_imm_or_label(operands[2])
                else:
                    parsed_instruction["rt"] = get_reg(operands[0])
                    parsed_instruction["rs"] = get_reg(operands[1])
                    parsed_instruction["imm"] = get_imm_or_label(operands[2])
            elif len(operands) == 2:
                if op_code == "lui":
                    parsed_instruction["rt"] = get_reg(operands[0])
                    parsed_instruction["imm"] = get_imm_or_label(operands[1])
                elif op_code in ["bgez", "bgezal", "bgtz", "blez", "bltz", "bltzal"]:
                    parsed_instruction["rs"] = get_reg(operands[0])
                    parsed_instruction["imm"] = get_imm_or_label(operands[1])
                else:
                    if '(' in operands[1]:
                        imm_rs_separator = operands[1].strip(")").split("(")
                        parsed_instruction["rt"] = get_reg(operands[0])
                        parsed_instruction["rs"] = get_reg(imm_rs_separator[1])
                        parsed_instruction["imm"] = get_imm_or_label(imm_rs_separator[0])
                    else:
                        raise ValueError(f"Invalid offset syntax for {op_code}: {operands[1]}")
            else:
                raise ValueError(f"Invalid I-type opcode: {op_code}")
        elif op_code in self.j_type_opcode:
            parsed_instruction["type"] = "J"
            parsed_instruction["opcode_bin"] = self.j_type_opcode.get(op_code)
            parsed_instruction["address"] = get_imm_or_label(operands[0])
        elif op_code == "cache":
            parsed_instruction["type"] = "cache"
            parsed_instruction["cache_op"] = int(operands[0]) if operands else 0
            return parsed_instruction
        elif op_code == "halt":
            parsed_instruction["type"] = "halt" # Does not check for invalid halt statements in order to allow the user to make minor errors that do not affect how the simulator functions (fail soft in this case).
            return parsed_instruction
        else:
            raise ValueError(f"Invalid opcode: {op_code}")
        if parsed_instruction["opcode_bin"] is None:
            raise ValueError(f"Invalid opcode: {op_code}")
        return parsed_instruction

    def execute(self, decoded: dict) -> dict:                        
        """
        Execute stage of the single-cycle datapath.

        Performs ALU operations, address calculations for memory, and early control flow updates for branches and jumps. Multiply/divide instructions write their 64-bit results to hi/lo registers directly, mfhi/mflo/mthi/mtlo only provide access to those registers. Utilizes a helper function to access register indices as well as an internal alu_dict of lambda operations for arithmetic, logical, and shift instructions. Returns the address for load instructions and None for stores.
        """
        def reg_val(key: str) -> int:
            """
            Helper function: Returns the value of a register from the decoded instruction or 0 if the key is not present
            """
            idx = decoded.get(key)
            return self.registers[idx] if idx is not None else 0
        
        if decoded is None or decoded.get("type") is None:
            raise ValueError(f"Instruction not valid: {decoded}")
        
        if decoded["type"] == "halt":
            return {"halt": True}
        
        result = 0
        target = decoded.get("rd")
        op = decoded["opcode"]

        alu_dict = {
            #Arithmetic
            "add": lambda rs, rt: rs + rt,
            "addu": lambda rs, rt: (rs + rt) & 0xFFFFFFFF, #Forces result to 32 bits to keep the result MIPS-compliant
            "sub": lambda rs, rt: rs - rt,
            "subu": lambda rs, rt: (rs - rt) & 0xFFFFFFFF,
            "prod": lambda rs, rt: rs * rt,
            "quot": lambda rs, rt: (rs // rt, rs % rt),
            "addi": lambda rs, imm: rs + imm,
            "addiu": lambda rs, imm: (rs + imm) & 0xFFFFFFFF,
            #Logical
            "and": lambda rs, rt: rs & rt,
            "or": lambda rs, rt: rs | rt,
            "xor": lambda rs, rt: rs ^ rt,
            "nor": lambda rs, rt: ~(rs | rt) & 0xFFFFFFFF,
            "slt": lambda rs, rt: 1 if rs < rt else 0,
            "sltu": lambda rs, rt: 1 if (rs & 0xFFFFFFFF) < (rt & 0xFFFFFFFF) else 0,
            "andi": lambda rs, imm: rs & imm,
            "ori": lambda rs, imm: rs | imm,
            "xori": lambda rs, imm: rs ^ imm,
            "slti": lambda rs, imm: 1 if rs < imm else 0,
            "sltiu": lambda rs, imm: 1 if (rs & 0xFFFFFFFF) < (imm & 0xFFFFFFFF) else 0,
            #Shifts
            "sll": lambda rt, shamt: (rt << shamt) & 0xFFFFFFFF,
            "srl": lambda rt, shamt: ((rt & 0xFFFFFFFF) >> shamt) & 0xFFFFFFFF,
            "sra": lambda rt, shamt: rt >> shamt
        }

        if decoded["type"] == 'R':
            rs_val = reg_val("rs")
            rt_val = reg_val("rt")
            if op in alu_dict:
                result = alu_dict[op](rt_val, decoded["shamt"]) if op in ["sll", "srl", "sra"] else alu_dict[op](rs_val, rt_val)

            elif op in ["mult", "multu", "div", "divu"]:
                if rt_val == 0 and op in ["div", "divu"]:
                    raise ZeroDivisionError("Error: Division by zero")
                if op in ["mult", "multu"]:
                    if op == "mult":
                        prod = alu_dict["prod"](rs_val, rt_val)
                    else:
                        prod = alu_dict["prod"](rs_val & 0xFFFFFFFF, rt_val & 0xFFFFFFFF)
                    self.lo = prod & 0xFFFFFFFF
                    self.hi = (prod >> 32) & 0xFFFFFFFF
                else:
                    if op == "div":
                        self.lo, self.hi = alu_dict["quot"](rs_val, rt_val)
                    else:
                        unsigned_rs = rs_val & 0xFFFFFFFF
                        unsigned_rt = rt_val & 0xFFFFFFFF
                        self.lo, self.hi = alu_dict["quot"](unsigned_rs, unsigned_rt)
                return {"hi": self.hi, "lo": self.lo}
            
            elif op in ["mfhi", "mflo", "mthi", "mtlo"]:
                if op == "mfhi":
                    result = self.hi
                elif op == "mflo":
                    result = self.lo
                elif op == "mthi":
                    self.hi = rs_val
                elif op == "mtlo":
                    self.lo = rs_val
                
            elif op in ["jalr", "jr"]:
                if op == "jalr":
                    result = self.pc
                self.pc = rs_val
            
            else:
                raise NotImplementedError(f"R-type opcode {op} not yet implemented.")
            
        elif decoded["type"] in ('I', 'J'):
            if decoded["type"] == 'I':
                imm = decoded.get("imm", 0)
                if op in alu_dict:
                    result = alu_dict[op](reg_val("rs"), imm)
                    target = decoded.get("rt")

                elif op in ["lw", "sw", "lb", "lbu", "lh", "lhu", "sb", "sh", "lwl", "lwr", "swl", "swr"]:
                    result = reg_val("rs") + imm
                    target = decoded.get("rt")

                elif op in ["bgez", "bgezal", "bgtz", "blez", "bltz", "bltzal"]:
                    rs_val = reg_val("rs")
                    condition = False
                    if op in ["bgez", "bgezal"]:
                        condition = (rs_val >= 0)
                    elif op in ["bltz", "bltzal"]:
                        condition = (rs_val < 0)
                    elif op == "bgtz":
                        condition = (rs_val > 0)
                    elif op == "blez":
                        condition = (rs_val <= 0)
                    if condition:
                        if op in ["bgezal", "bltzal"]:
                            self.registers[31] = self.pc
                        self.pc += (imm << 2)

                elif op == "lui":
                    result = (imm & 0xFFFF) << 16
                    target = decoded.get("rt")

                elif op == "beq":
                    if self.registers[decoded["rs"]] == self.registers[decoded["rt"]]:
                        self.pc += (imm << 2)

                elif op == "bne":
                    if self.registers[decoded["rs"]] != self.registers[decoded["rt"]]:
                        self.pc += (imm << 2)
                else:
                    raise NotImplementedError(f"I-type opcode {op} not yet implemented.")

            elif decoded["type"] == 'J':
                if op == 'jal':
                    self.registers[31] = self.pc
                self.pc = decoded["address"] << 2
            else:
                raise NotImplementedError(f"Opcode {op} not yet implemented.")
        
        return {"result": result, "target_reg": target, "alu_zero": (result == 0)}

    def memory_access(self, decoded: dict, alu_result: int) -> int | None:
        """
        Memory access sate of the single-cycle datapath

        Computes effective address from alu_result and performs the load/store. Word (lw/sw) and halfword (lh/lhu/sh) operations enforce alignment, byte (lb/lbu/sb) operations have no restrictions. Partial-word (lwl/lwr/swl/swr) are simplified in the current version to be identical to lw/sw. While MIPS has a fixed RAM size, data_memory is unbounded (Python dict). This is a deliberate simulator simplification for the current version. Returns int for load instructions and None for store instructions.
        """
        if alu_result % 4 != 0 and decoded.get("opcode") in ["lw", "sw"]:
            raise ValueError(f"Invalid memory address: {alu_result}")
        
        if alu_result % 2 != 0 and decoded.get("opcode") in ["lh", "sh", "lhu"]:
            raise ValueError(f"Invalid memory address: {alu_result}")

        if decoded.get("opcode") not in ["lw", "sw", "lb", "lbu", "lh", "lhu", "sb", "sh", "lwl", "lwr", "swl", "swr"]:
            return None
        
        if decoded.get("opcode") in ["lw", "lb", "lbu", "lh", "lhu", "lwl", "lwr"]:
            return self.data_memory.get(alu_result, 0)
        
        if decoded.get("opcode") in ["sw", "sb", "sh", "swl", "swr"]:
            self.data_memory[alu_result] = self.registers[decoded["rt"]]
            return None

    def write_back(self, decoded: dict, mem_or_alu_result: dict | int | None) -> None:
        """
        Write-back stage of the single-cycle datapath.

        Writes either the ALU result (arithmetic, logic, and jump instructions) or value returned from memory_access() (loads) to the target register. Writes to MIPS $zero ($0) are ignored.
        """
        if decoded.get("type") == "halt":
            return
        if decoded.get("opcode") in ["lw", "sw", "lb", "lbu", "lh", "lhu", "sb", "sh", "lwl", "lwr", "swl", "swr"]:
            # lw writes the value returned from memory_access
            if decoded.get("opcode") in ["lw", "lb", "lbu", "lh", "lhu", "lwl", "lwr"] and mem_or_alu_result is not None:
                target = decoded.get("rt")
                # MIPS $zero ($0) is hard-wired to 0. All write paths must explicitly protect it.
                if target is not None and target != 0:
                    self.registers[target] = mem_or_alu_result
        else:
            # For R-type (add, etc.) we write the ALU result
            target = mem_or_alu_result.get("target_reg") if decoded.get("type") in ["R", "I"] else None
            # mem_or_alu_result will also be a dict in opcodes that write to hi/lo, "target is not None" excludes them, as they do not have a target
            # MIPS $zero ($0) is hard-wired to 0. All write paths must explicitly protect it.
            if target is not None and target != 0 and isinstance(mem_or_alu_result, dict) and "result" in mem_or_alu_result:
                self.registers[target] = mem_or_alu_result["result"]

    def cache_handler(self, instruction: dict) -> None:
        """
        Handles the CACHE instruction.

        Accepts 0 (off), 1 (on), or 2 (clear cache), updates self.cache_enabled, and prints the status message. Skeleton method for future caching support.
        """
        match instruction.get("cache_op", 0):
            case 0:
                self.cache_enabled = False
                print("Cache disabled")
            case 1:
                self.cache_enabled = True
                print("Cache enabled")
            case 2:
                print("Cache cleared")
            case _:
                raise ValueError(f"Invalid cache command: {instruction.get("cache_op")}")

    def run(self) -> None:
        """
        Main execution loop of this single-cycle CPU simulator.

        Repeatedly calls fetch() -> decode() -> execute() -> memory_access() (if load/store) -> write_back() until a halt instruction or fetch() returns 0 (EOF). Branches and jumps update self.pc inside execute(). Design means every instruction completes in one iteration with no pipelining or hazard handling. There currently exists no support for infinite-loop detection.
        """
        while True:
            instruction = self.fetch()
            if instruction == 0:
                break
            decoded = self.decode(instruction)
            if decoded.get("type") == "cache":
                self.cache_handler(decoded)
                continue
            alu_result = self.execute(decoded)
            mem_result = None
            if decoded.get("opcode") in ["lw", "sw", "lb", "lbu", "lh", "lhu", "sb", "sh", "lwl", "lwr", "swl", "swr"]:
                # alu_result contains the effective memory address for loads/stores
                mem_result = self.memory_access(decoded, alu_result.get("result", 0) if isinstance(alu_result, dict) else 0)
            self.write_back(decoded, mem_result if mem_result is not None else alu_result)
            if decoded.get("type") == "halt":
                break

    def display_state(self) -> None:
        """
        Displays the full current state of the simulated MIPS CPU.
         
        Prints the 32-register table (with safe final-row handling allowing for a customizeable number of registers), the hi/lo/PC block, and the formatted instruction memory table with hex addresses.
        """
        num_cols = 8
        num_rows = (len(self.registers) + num_cols - 1) // num_cols
        print('-' * (12 * num_cols))
        print(f"{"Current Status":^{12 * num_cols}}")
        print('-' * (12 * num_cols))
        for row in range(num_rows):
            start_idx = row * num_cols
            cols_this_row = min(num_cols, len(self.registers) - start_idx)
            top_row = [f"{self.register_names.get(start_idx + col, f'${start_idx + col}'):^12}" for col in range(cols_this_row)]
            bottom_row = [f"{self.registers[start_idx + col]:^12}" for col in range(cols_this_row)]
            print(''.join(top_row))
            print(''.join(bottom_row))
            print('-' * (12 * num_cols))
        print(f"{"Hi":^24}{"Lo":^24}{"Program Counter":^24}{"Cache":^24}")
        print(f"{self.hi:^24}{self.lo:^24}{self.pc:^24}{"Enabled" if self.cache_enabled else "Disabled":^24}")
        print('-' * (12 * num_cols))
        print(f"{"Instruction Memory":^{12 * num_cols}}")
        print('-' * (12 * num_cols))
        instr_cols = 4
        instr_rows = (len(self.instruction_memory) + instr_cols - 1) // instr_cols
        instruction_keys = [k for k in self.instruction_memory]
        instruction_values = [v for v in self.instruction_memory.values()]
        for row in range(instr_rows):
            start_idx = row * instr_cols
            cols_this_row = min(instr_cols, len(self.instruction_memory) - start_idx)
            top_row = [f"0x{instruction_keys[start_idx + col]:08X}".center(24) for col in range(cols_this_row)]
            bottom_row = [f"{instruction_values[start_idx + col]:^24}" for col in range(cols_this_row)]
            print(''.join(top_row))
            print(''.join(bottom_row))
            print('-' * (24 * instr_cols))

if __name__ == "__main__":
    with open("instructions test.txt") as instr_file:
        instructions = [line.strip() for line in instr_file if line.strip()]
    c = CPU(instructions)
    c.run()
    c.display_state()