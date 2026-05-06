import os


class IASSimulator:
    def __init__(self):
        # CPU Registers
        self.AC = 0  # Accumulator
        self.MQ = 0  # Multiplier/Quotient
        self.PC = 0  # Program Counter
        self.MAR = 0  # Memory Address Register
        self.MBR = 0  # Memory Buffer Register
        self.IR = 0  # Instruction Register
        self.IBR = 0  # Instruction Buffer Register

        # Simulation Control
        self.is_running = True
        self.next_from_ibr = False
        self.binary_filename = "binary.txt"

    def read_memory(self, address):
        """Reads a 40-bit word directly from the file."""
        if not os.path.exists(self.binary_filename):
            print(f"Error: {self.binary_filename} not found.")
            self.is_running = False
            return 0

        try:
            with open(self.binary_filename, "rb") as f:
                # Determine stride (40 chars + newline)
                f.seek(40)
                sep = f.read(2)
                if sep.startswith(b"\r\n"):
                    stride = 42
                elif sep.startswith(b"\n"):
                    stride = 41
                else:
                    stride = 40

                offset = address * stride
                f.seek(offset)
                data = f.read(40)

                if not data:
                    return 0
                return int(data, 2)
        except Exception:
            return 0

    def write_memory(self, address, value):
        """Writes a 40-bit word directly to the file using seek."""
        if not os.path.exists(self.binary_filename):
            print(f"Error: {self.binary_filename} not found.")
            self.is_running = False
            return

        try:
            with open(self.binary_filename, "r+b") as f:
                # Determine stride
                f.seek(40)
                sep = f.read(2)
                if sep.startswith(b"\r\n"):
                    stride = 42
                elif sep.startswith(b"\n"):
                    stride = 41
                else:
                    stride = 40

                offset = address * stride
                f.seek(offset)

                # Mask to 40 bits and format as binary string bytes
                mask = (1 << 40) - 1
                val_to_write = value & mask
                binary_data = f"{val_to_write:040b}".encode("utf-8")

                f.write(binary_data)
        except Exception as e:
            print(f"Error writing memory: {e}")
            self.is_running = False

    def get_signed_value(self, val):
        """Helper: Converts unsigned 40-bit integer to signed python integer."""
        # If the sign bit (bit 39) is 1, it is negative
        if val & (1 << 39):
            return val - (1 << 40)
        return val

    def fetch(self):
        """
        Fetch Cycle:
        1. Check if the next instruction is already in IBR.
        2. If not, fetch a new 40-bit word from memory at MAR.
        3. Split word into Left and Right 20-bit instructions.
        """
        if not self.next_from_ibr:
            # MAR <- PC
            self.MAR = self.PC
            # MBR <- M(MAR)
            self.MBR = self.read_memory(self.MAR)

            # Split 40-bit word into LHS and RHS halves
            # LHS (bits 0:19) -> IR (0:7) and MAR (8:19)
            # RHS (bits 20:39) -> IBR
            lhs_20 = (self.MBR >> 20) & 0b11111111111111111111
            self.IBR = self.MBR & 0b11111111111111111111

            # Prepare to execute LHS
            self.IR = (lhs_20 >> 12) & 0b11111111  # 8-bit opcode
            self.MAR = lhs_20 & 0b111111111111  # 12-bit address
            self.next_from_ibr = True
        else:
            # Use instruction already in IBR for execution
            self.IR = (self.IBR >> 12) & 0b11111111
            self.MAR = self.IBR & 0b111111111111
            self.PC += 1  # PC increments only after Right instruction is finished
            self.next_from_ibr = False

        print(
            f"FETCH   | PC: {self.PC:<3} | IR: {self.IR:008b} | MAR: {self.MAR:<3} | MBR: {self.MBR:040b} | AC: {self.AC}"
        )

    def execute(self):
        """
        Execute Cycle: Decode and Execute
        Control circuitry decodes opcode and moves data via MBR.
        """
        opcode_bin = f"{self.IR:08b}"

        # 1. LOAD M(X)
        if opcode_bin == "00000001":
            self.MBR = self.read_memory(self.MAR)
            self.AC = self.get_signed_value(self.MBR)

        # 2. STOR M(X)
        elif opcode_bin == "00100001":
            self.MBR = self.AC
            self.write_memory(self.MAR, self.MBR)

        # 3. ADD M(X)
        elif opcode_bin == "00000101":
            self.MBR = self.read_memory(self.MAR)
            self.AC += self.get_signed_value(self.MBR)

        # 4. SUB M(X)
        elif opcode_bin == "00000110":
            self.MBR = self.read_memory(self.MAR)
            self.AC -= self.get_signed_value(self.MBR)

        # 5. JUMP M(X, 0:19) - Left
        elif opcode_bin == "00001101":
            self.PC = self.MAR
            self.next_from_ibr = False

        # 5b. JUMP M(X, 20:39) - Right
        elif opcode_bin == "00001110":
            self.PC = self.MAR
            self.MBR = self.read_memory(self.PC)
            self.IBR = self.MBR & 0b11111111111111111111
            self.next_from_ibr = True

        # 6. JUMP+ M(X, 0:19) - Conditional Left
        elif opcode_bin == "00001111":
            if self.AC >= 0:
                self.PC = self.MAR
                self.next_from_ibr = False

        # 6b. JUMP+ M(X, 20:39) - Conditional Right
        elif opcode_bin == "00010000":
            if self.AC >= 0:
                self.PC = self.MAR
                self.MBR = self.read_memory(self.PC)
                self.IBR = self.MBR & 0b11111111111111111111
                self.next_from_ibr = True

        # 7. HALT
        elif opcode_bin == "00000000":
            self.is_running = False

        print(
            f"EXECUTE | PC: {self.PC:<3} | IR: {self.IR:008b} | MAR: {self.MAR:<3} | MBR: {self.MBR:040b} | AC: {self.AC}"
        )

    def run(self, binary_filename):
        """Initializes filename and starts fetch-execute loop"""
        self.binary_filename = binary_filename

        if not os.path.exists(self.binary_filename):
            print("Error: binary.txt not found. Run the assembler first.")
            return

        print("Starting Simulation...")
        print("-" * 100)
        while self.is_running:
            self.fetch()
            self.execute()
        print("-" * 100)

        # Report final result
        final_val_unsigned = self.read_memory(500)
        final_result = self.get_signed_value(final_val_unsigned)
        print(f"Final Result in TOTAL: {final_result}")


if __name__ == "__main__":
    ias = IASSimulator()
    ias.run("binary.txt")
