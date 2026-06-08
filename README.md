# CPU

A CPU simulator with support for all standard MIPS operations

## Features

- Complete single-cycle datapath implementation (fetch -> decode -> execute -> memory access -> write back)
- Supports all standard MIPS R-type, I-type, and J-type instructions with a custom halt instruction for clean, explicit program termination
- Word/halfword alignment enforcement for load/store instructions
- display_state() output with formatted register table, Hi/Lo/PC/Cache block, and instruction memory with hex addresses
- Clean ALU handling via dictionary for readable arithmetic, logical, and shift operations

## How to Run

1. Clone the repository
2. Navigate to the project folder
3. Ensure 'instructions test.txt' is in the same directory (contains a complete test program containing every supported MIPS instruction)
4. Run the script: 

```bash
python3 cpu.py
```

## Project Overview & Reflection

This is the final portfolio project for Codecademy's Computer Science course: A complete single-cycle MIPS CPU simulator. This project gave me valuable practice with complex logic trees, error handling, and writing clear docstrings. I initially struggled with describing the functions in simple yet precise terms, but I am glad I took the time on them because well-documented code is vital. I'm particularly happy with my implementation of the ALU dictionary, which simplified the handling of many R-type and I-type operations.

## Technologies Used

- Python 3

## Future Enhancements

- Moving "magic numbers" in display_state(), __init__(), and load_program to global variables or an options file
- Expected number of operands dictionary check in parser()
- Other defensive checks
- Full conversion of instruction to binary/hex and processing of it as binary/hex
- Refactoring of branch commands to a dictionary similar to alu_dict
- Fully functioning cache

![Expected output from "instructions test.txt"](images/screenshot.png)