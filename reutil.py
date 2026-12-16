import sys, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon\re_tools')
from elftools.elf.elffile import ELFFile
from elftools.dwarf.callframe import FDE
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
import bisect

class RE:
    def __init__(self, path):
        self.path = path
        self.raw = open(path, 'rb').read()
        self.elf = ELFFile(open(path, 'rb'))
        self.segs = [(s['p_offset'], s['p_vaddr'], s['p_filesz']) for s in self.elf.iter_segments() if s['p_type'] == 'PT_LOAD']
        self.secs = [(s.name, s['sh_addr'], s['sh_offset'], s['sh_size'], s['sh_flags']) for s in self.elf.iter_sections()]
        self.funcs = []
        dwarf = self.elf.get_dwarf_info()
        for e in dwarf.EH_CFI_entries():
            if isinstance(e, FDE):
                self.funcs.append((e['initial_location'], e['address_range']))
        self.funcs.sort()
        self.starts = [f[0] for f in self.funcs]
        self.md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        self.md.detail = True
        text = self.elf.get_section_by_name('.text')
        self.text_addr = text['sh_addr']
        self.text_data = text.data()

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

    def cstr(self, va, n=120):
        s = self.read(va, n).split(b'\x00')[0]
        try:
            return s.decode('utf-8', 'replace')
        except Exception:
            return repr(s)

    def func_at(self, addr):
        i = bisect.bisect_right(self.starts, addr) - 1
        if i >= 0:
            start, rng = self.funcs[i]
            if start <= addr < start + rng:
                return start, rng
        return None

    def disasm(self, start, stop):
        o = self.va2off(start)
        if o is None: return []
        return list(self.md.disasm(self.raw[o:o + (stop - start)], start))

    def annotate(self, insns):
        """Return target string addresses found in adrp/add sequences."""
        adrp_reg = {}
        out = {}
        for i, ins in enumerate(insns):
            ops = ins.operands
            if ins.mnemonic == 'adrp':
                adrp_reg[ops[0].reg] = (ops[1].imm, ins.address)
            elif ins.mnemonic == 'add' and len(ops) == 3 and ops[2].type == 2:
                src = ops[1].reg
                if src in adrp_reg:
                    page, padrp = adrp_reg[src]
                    if ins.address - padrp <= 24:
                        tgt = page + ops[2].imm
                        prefix = ''
                        if 0x55000 <= tgt < 0x1358fc:
                            prefix = repr(self.cstr(tgt, 100))
                        out[ins.address] = (tgt, prefix)
        return out

    def dump_func(self, addr, maxn=None, only=None):
        fn = self.func_at(addr)
        if not fn:
            print('nofunc', hex(addr)); return
        start, rng = fn
        insns = self.disasm(start, start + rng)
        ann = self.annotate(insns)
        print(f'FUNC {start:#x} size {rng:#x} ({rng}) insns={len(insns)}')
        for i, ins in enumerate(insns):
            if maxn and i >= maxn: break
            if only and not (only[0] <= ins.address < only[1]): continue
            extra = ''
            if ins.address in ann:
                tgt, s = ann[ins.address]
                extra = f'   ; -> {tgt:#x} {s}'
            print(f'{ins.address:#010x}: {ins.bytes.hex():8s} {ins.mnemonic:8s} {ins.op_str}{extra}')

if __name__ == '__main__':
    re = RE(sys.argv[1])
    if len(sys.argv) >= 3:
        start = int(sys.argv[2], 0)
        end = int(sys.argv[3], 0) if len(sys.argv) > 3 else start
        if end > start:
            insns = re.disasm(start, end)
            ann = re.annotate(insns)
            for ins in insns:
                extra = ''
                if ins.address in ann:
                    tgt, s = ann[ins.address]
                    extra = f'   ; -> {tgt:#x} {s}'
                print(f'{ins.address:#010x}: {ins.bytes.hex():8s} {ins.mnemonic:8s} {ins.op_str}{extra}')
        else:
            re.dump_func(start)
