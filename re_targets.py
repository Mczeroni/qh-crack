import sys, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon\re_tools')
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

PATH = r'C:\Users\Mczeroni\Desktop\qh rejon\caylapbu\main'
raw = open(PATH, 'rb').read()
elf = ELFFile(open(PATH, 'rb'))

segs = [(s['p_offset'], s['p_vaddr'], s['p_filesz']) for s in elf.iter_segments() if s['p_type'] == 'PT_LOAD']

def off2va(off):
    for po, pv, pf in segs:
        if po <= off < po + pf:
            return pv + off - po
    return None

def va2off(va):
    for po, pv, pf in segs:
        if pv <= va < pv + pf:
            return po + va - pv
    return None

def read_at(va, n=120):
    o = va2off(va)
    if o is None: return b''
    return raw[o:o+n]

text = elf.get_section_by_name('.text')
text_addr = text['sh_addr']; text_data = text.data()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = True
insns = list(md.disasm(text_data, text_addr))

adrp_reg = {}
xref_targets = {}   # target -> list of instruction addresses
ranges = [(0xea000, 0xea600), (0x78500, 0x78750), (0x7b180, 0x7b750), (0x6edc0, 0x6ee60),
          (0x70700, 0x707e0), (0x5cd80, 0x5ce40), (0x5be40, 0x5beb0), (0x5db00, 0x5db80),
          (0x5fc80, 0x5fd90), (0x61280, 0x61310), (0x67130, 0x671a0), (0x6dbd0, 0x6dc30),
          (0x71950, 0x719d0), (0x71b90, 0x71c10), (0x7b260, 0x7b310), (0x7b5a0, 0x7b620)]
def in_ranges(x):
    return any(a <= x < b for a, b in ranges)

for ins in insns:
    m = ins.mnemonic
    if m == 'adrp':
        adrp_reg[ins.operands[0].reg] = (ins.operands[1].imm, ins.address)
    elif m in ('add', 'ldr') and len(ins.operands) >= 2:
        # adrp xN, page ; add xD, xN, #imm  OR  ldr xD, [xN, #imm]
        ops = ins.operands
        if m == 'add' and len(ops) == 3 and ops[2].type == 2:
            src = ops[1].reg
            if src in adrp_reg:
                page, padrp = adrp_reg[src]
                if ins.address - padrp <= 24:
                    tgt = page + ops[2].imm
                    if in_ranges(tgt):
                        xref_targets.setdefault(tgt, []).append(ins.address)
        elif m == 'ldr' and len(ops) == 2 and ops[1].type == 3:  # mem
            src = ops[1].mem.base
            disp = ops[1].mem.disp
            if src in adrp_reg:
                page, padrp = adrp_reg[src]
                if ins.address - padrp <= 24:
                    tgt = page + disp
                    if in_ranges(tgt):
                        xref_targets.setdefault(tgt, []).append(ins.address)

print('=== code refs into interesting ranges ===')
for tgt in sorted(xref_targets):
    s = read_at(tgt, 90)
    # cut at NUL
    s = s.split(b'\x00')[0]
    try:
        disp = s.decode('utf-8', 'replace')
    except Exception:
        disp = repr(s)
    addrlist = ', '.join(hex(a) for a in xref_targets[tgt][:6])
    print(f'{tgt:#x}: {disp!r} <- {addrlist}')
