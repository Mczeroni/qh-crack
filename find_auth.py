import sys, struct, bisect
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon\re_tools')
from elftools.elf.elffile import ELFFile
from elftools.dwarf.callframe import FDE
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM as ARM64_MODE
from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from capstone import CS_ARCH_X86, CS_MODE_64, CS_MODE_32
from capstone import arm64, x86, arm as arm_const

class Bin:
    def __init__(self, path):
        self.path = path
        self.raw = open(path, 'rb').read()
        self.elf = ELFFile(open(path, 'rb'))
        self.machine = self.elf.header['e_machine']
        self.segs = [(s['p_offset'], s['p_vaddr'], s['p_filesz']) for s in self.elf.iter_segments() if s['p_type'] == 'PT_LOAD']
        self.secs = []
        for s in self.elf.iter_sections():
            self.secs.append((s.name, s['sh_type'], s['sh_addr'], s['sh_offset'], s['sh_size']))
        self.text = self.elf.get_section_by_name('.text')
        self.text_addr = self.text['sh_addr']
        self.text_data = self.text.data()
        self.funcs = []
        self.thumb = None

    def off2va(self, off):
        for po, pv, pf in self.segs:
            if po <= off < po + pf:
                return pv + off - po
        return None

    def va2off(self, va):
        for po, pv, pf in self.segs:
            if pv <= va < pv + pf:
                return po + va - pv
        return None

    def read(self, va, n):
        o = self.va2off(va)
        if o is None: return b''
        return self.raw[o:o+n]

    def cstr(self, va, n=160):
        s = self.read(va, n).split(b'\x00')[0]
        return s.decode('utf-8', 'replace')

    def find_bytes(self, needle):
        res = []
        i = 0
        while True:
            i = self.raw.find(needle, i)
            if i < 0: break
            res.append(self.off2va(i))
            i += 1
        return res

    def load_funcs(self):
        if self.machine == 'EM_ARM':
            ex = self.elf.get_section_by_name('.ARM.exidx')
            addr = ex['sh_addr']; data = ex.data()
            starts = []
            for i in range(0, len(data) - 7, 8):
                w0 = struct.unpack_from('<I', data, i)[0]
                A = addr + i
                off = w0 & 0x7fffffff
                if off & 0x40000000: off -= 0x80000000
                start = (A + off) & 0xffffffff
                starts.append(start)
            starts.sort()
            self.thumb = any(s & 1 for s in starts)
            res = []
            for i, s in enumerate(starts):
                e = starts[i+1] if i+1 < len(starts) else (addr + len(data))
                res.append((s, (e - s)))
            self.funcs = res
            self.starts = [s & ~1 for s, r in res]
            self.funcs_clean = [(s & ~1, r) for s, r in res]
            print(f'  funcs from exidx: {len(res)} thumb={self.thumb} first={[hex(x) for x in starts[:5]]}')
        else:
            dwarf = self.elf.get_dwarf_info()
            fs = []
            for e in dwarf.EH_CFI_entries():
                if isinstance(e, FDE):
                    fs.append((e['initial_location'], e['address_range']))
            fs.sort()
            self.funcs = fs
            self.starts = [s for s, r in fs]
            print(f'  funcs from eh_frame: {len(fs)}')

    def func_at(self, addr):
        if not hasattr(self, 'starts'): self.load_funcs()
        a = addr & ~1 if self.machine == 'EM_ARM' else addr
        i = bisect.bisect_right(self.starts, a) - 1
        if i >= 0:
            start, rng = self.funcs_clean[i] if self.machine == 'EM_ARM' else self.funcs[i]
            if start <= a < start + rng:
                return start, rng, self.funcs[i][0]
        return None

    def disasm(self, start, size, addr=None):
        o = self.va2off(start)
        if o is None: return []
        if self.machine == 'EM_X86_64':
            md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
        elif self.machine == 'EM_386':
            md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = True
        elif self.machine == 'EM_AARCH64':
            md = Cs(CS_ARCH_ARM64, ARM64_MODE); md.detail = True
        elif self.machine == 'EM_ARM':
            mode = CS_MODE_THUMB if (start & 1) else CS_MODE_ARM
            md = Cs(CS_ARCH_ARM, mode | CS_MODE_LITTLE_ENDIAN); md.detail = True
        else:
            raise Exception(self.machine)
        return list(md.disasm(self.raw[o:o+size], (start & ~1) if self.machine == 'EM_ARM' else start))

    def xrefs_to(self, target):
        """Return list (instr_addr, func_start) that reference target rodata address."""
        if not hasattr(self, 'starts'): self.load_funcs()
        res = []
        if self.machine == 'EM_AARCH64':
            md = Cs(CS_ARCH_ARM64, ARM64_MODE); md.detail = True
            adrp = {}
            for ins in md.disasm(self.text_data, self.text_addr):
                ops = ins.operands
                if ins.mnemonic == 'adrp':
                    adrp[ops[0].reg] = (ops[1].imm, ins.address)
                elif ins.mnemonic == 'add' and len(ops) == 3 and ops[2].type == 2:
                    src = ops[1].reg
                    if src in adrp:
                        page, pa = adrp[src]
                        if ins.address - pa <= 24 and page + ops[2].imm == target:
                            res.append((ins.address, self.func_at(ins.address)))
            return res
        if self.machine in ('EM_X86_64', 'EM_386'):
            md = Cs(CS_ARCH_X86, CS_MODE_64 if self.machine == 'EM_X86_64' else CS_MODE_32); md.detail = True
            for ins in md.disasm(self.text_data, self.text_addr):
                hit = False
                for op in ins.operands:
                    if op.type == 2 and op.imm == target:  # IMM
                        hit = True
                    elif op.type == 3:
                        if self.machine == 'EM_X86_64' and op.mem.base == x86.X86_REG_RIP:
                            if ins.address + ins.size + op.mem.disp == target:
                                hit = True
                        elif self.machine == 'EM_386' and op.mem.base == 0 and op.mem.disp == target:
                            hit = True
                        elif op.mem.disp == target:
                            hit = True
                if hit:
                    res.append((ins.address, self.func_at(ins.address)))
            return res
        if self.machine == 'EM_ARM':
            # iterate functions so we can handle thumb/arm modes
            for start, rng in self.funcs:
                mode_byte = start & 1
                base = start & ~1
                o = self.va2off(base)
                if o is None: continue
                md = Cs(CS_ARCH_ARM, (CS_MODE_THUMB if mode_byte else CS_MODE_ARM) | CS_MODE_LITTLE_ENDIAN); md.detail = True
                for ins in md.disasm(self.raw[o:o+rng], base):
                    hit = False
                    if ins.mnemonic in ('ldr',) and len(ins.operands) >= 2:
                        # ldr rX, [pc, #imm] -> literal
                        mem = ins.operands[1]
                        if mem.type == 3 and mem.mem.base == arm_const.ARM_REG_PC:
                            lit_addr = (ins.address + 4 + (4 if (mode_byte == 0) else 4) + (mem.mem.disp if not mode_byte else (mem.mem.disp & ~3)))
                            # For ARM mode: pc = addr+8, ldr [pc,#imm] -> addr+8+imm
                            if mode_byte == 0:
                                lit_addr = ins.address + 8 + mem.mem.disp
                            else:
                                # Thumb: capstone handles PC as aligned? use ins.address + 4 + disp
                                lit_addr = ins.address + 4 + mem.mem.disp
                                lit_addr &= ~3
                            # read literal
                            if lit_addr % 4: lit_addr -= lit_addr % 4
                            val = struct.unpack('<I', self.read(lit_addr, 4))[0] if self.read(lit_addr,4) else None
                            if val == target:
                                hit = True
                    if not hit and ins.mnemonic in ('movw', 'movt'):
                        pass
                    # generic: immediate operand equals target absolute address
                    for op in ins.operands:
                        if op.type == 2 and op.imm == target:
                            hit = True
                    if hit:
                        res.append((ins.address, self.func_at(ins.address)))
            return res
        raise Exception(self.machine)

if __name__ == '__main__':
    for bname in ['aarch64','arm','x86_64','i686']:
        print('=====', bname)
        b = Bin(fr'C:\Users\Mczeroni\Desktop\qh rejon\branches\{bname}\main')
        b.load_funcs()
        for s in [b'verify_license', b'\x1b[1;32m[ Shouko Dev ] - Checking version', b'\x1b[1;33m[ Shouko Dev ] - Enter Your Key', b'\x1b[1;32m[ Shouko Dev ] - Authentication successful']:
            locs = b.find_bytes(s)
            print(' ', s[:40], [hex(x) for x in locs][:5])
            for loc in locs[:2]:
                xs = b.xrefs_to(loc)
                for a, fn in xs[:6]:
                    print('     xref', hex(a), 'in', (hex(fn[0]), hex(fn[1])) if fn else None)
