"""Run the firmware's own wave servers (the code that feeds the sample tones to the DSP) on an emulated CPU.

Each call of a server is one tick: it reads a status word per voice (bit 0 = restart, bit 1 = wave A, bit 2 = wave B),
reads the next 16-bit word of the wave, passes it through a converter register and writes it to the voice's port.  Here
the converter returns what it was given, so a port shows the sample word in its upper 16 bits.
"""
import struct

from unicorn import UC_ARCH_ARM, UC_HOOK_MEM_WRITE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_SP

B = 0x60000000
CONV_IN, CONV_OUT = 0x4004056C, 0x40040574
END = 0x20000000
# voice: (status port, data port)
CHIP1 = (0x6012F774, {'BD': (0x40101420, 0x40101424), 'SD': (0x40101428, 0x4010142C), 'HC': (0x40101430, 0x40101434)})
CHIP2 = (0x601058D2, {'LT': (0x40101420, 0x40101424), 'MT': (0x40101428, 0x4010142C), 'HT': (0x40101430, 0x40101434),
                      'RS': (0x40101438, 0x4010143C), 'CH': (0x40101440, 0x40101444), 'OH': (0x40101448, 0x4010144C),
                      'CC': (0x40101450, 0x40101454), 'RC': (0x40101458, 0x4010145C)})
RESTART, WAVE_A, WAVE_B = 1, 2, 4


class Machine:
    def __init__(self, image, chip):
        self.entry, self.ports = chip
        mu = self.mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        mu.mem_map(B, 0x400000)
        mu.mem_map(0x20000000, 0x10000)
        mu.mem_map(0x40040000, 0x1000)
        mu.mem_map(0x40101000, 0x1000)
        mu.mem_write(B, bytes(image))
        mu.mem_write(END, b'\x70\x47')
        mu.hook_add(UC_HOOK_MEM_WRITE, lambda uc, t, a, n, v, u: uc.mem_write(CONV_OUT, struct.pack('<I', v & 0xFFFFFFFF)),
                    begin=CONV_IN, end=CONV_IN + 3)

    def call(self, entry, r0=0, r4=0, stack=()):
        mu = self.mu
        mu.reg_write(UC_ARM_REG_SP, 0x20008000)
        mu.mem_write(0x20008000, struct.pack('<%dI' % len(stack), *stack))
        mu.reg_write(UC_ARM_REG_LR, END | 1)
        mu.reg_write(UC_ARM_REG_R0, r0)
        mu.reg_write(UC_ARM_REG_R4, r4)
        mu.emu_start(entry | 1, END, count=20000)
        return mu.reg_read(UC_ARM_REG_R0)

    def stack(self, n):
        return struct.unpack('<%dI' % n, bytes(self.mu.mem_read(0x20008000, 4 * n)))

    def play(self, ticks, flags=WAVE_A):
        """Restart every voice, run `ticks` ticks; {voice: the 16-bit words sent to the DSP}."""
        mu = self.mu
        out = {v: [] for v in self.ports}
        for t in range(ticks):
            if t < 2:
                for st, _ in self.ports.values():
                    mu.mem_write(st, struct.pack('<I', flags | (RESTART if t == 0 else 0)))
            mu.reg_write(UC_ARM_REG_SP, 0x20008000)
            mu.reg_write(UC_ARM_REG_LR, END | 1)
            mu.emu_start(self.entry | 1, END, count=2000)
            block = mu.mem_read(0x40101420, 0x40)
            for v, (_, port) in self.ports.items():
                w, = struct.unpack_from('<I', block, port - 0x40101420)
                assert not w & 0xFFFF
                out[v].append(w >> 16)
        return out
