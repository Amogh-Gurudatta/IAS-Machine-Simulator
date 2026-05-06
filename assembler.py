import re

opcodes = {
    "LOAD": "00000001",
    "ADD": "00000101",
    "SUB": "00000110",
    "STOR": "00100001",
    "HALT": "00000000",
}

jumps = {
    ("JUMP", "L"): "00001101",
    ("JUMP", "R"): "00001110",
    ("JUMP+", "L"): "00001111",
    ("JUMP+", "R"): "00010000",
}


def get_address_bin(text):
    nums = re.findall(r"\d+", text)
    return f"{int(nums[0]):012b}" if nums else "000000000000"


full_memory = ["0" * 40] * 1000
on_left = True
current_word_idx = 0
left_instr = ""

with open("assembly.txt", "r") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        parts = line.split()
        mnemonic = parts[0].upper()

        # Handle Data Initialization within the Assembler
        if mnemonic == "DATA":
            addr = int(re.findall(r"\d+", parts[1])[0])
            val = int(parts[2])
            # Store 40-bit data (1-bit sign + 39-bit value)
            full_memory[addr] = f"{val:040b}"
            continue

        # Handle Instructions
        if mnemonic in ["JUMP", "JUMP+"]:
            side = "R" if "R" in parts[1].upper() else "L"
            opcode = jumps[(mnemonic, side)]
        else:
            opcode = opcodes.get(mnemonic, "00000000")

        instr_20 = opcode + get_address_bin(parts[1])

        if on_left:
            left_instr = instr_20
            on_left = False
        else:
            full_memory[current_word_idx] = left_instr + instr_20
            current_word_idx += 1
            on_left = True

    if not on_left:
        full_memory[current_word_idx] = left_instr + ("0" * 20)

# Write the entire 1000-word memory to binary.txt
with open("binary.txt", "w") as f_out:
    f_out.write("\n".join(full_memory))
