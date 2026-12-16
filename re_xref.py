import sys, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon\re_tools')
from elftools.elf.elffile import ELFFile
from elftools.dwarf.callframe import FDE
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

PATH = r'C:\Users\Mczeroni\Desktop\qh rejon\caylapbu\main'
raw = open(PATH, 'rb').read()
fh = open(PATH, 'rb')
elf = ELFFile(fh)

def sections():
    for s in elf.iter_sections():
        yield s

text = None
for s in sections():
    if s.name == '.text':
        text = s
        break

text_addr = text['sh_addr']
text_off = text['sh_offset']
text_data = text.data()

# functions from eh_frame
funcs = []
try:
    dwarf = elf.get_dwarf_info()
    for e in dwarf.EH_CFI_entries():
        if isinstance(e, FDE):
            funcs.append((e['initial_location'], e['address_range']))
except Exception as ex:
    print('eh_frame parse error:', ex)
funcs.sort()
print('functions:', len(funcs))

def func_at(addr):
    lo, hi = 0, len(funcs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        start, rng = funcs[mid]
        if start <= addr < start + rng:
            return start, rng
        if addr < start:
            hi = mid - 1
        else:
            lo = mid + 1
    return None

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True

# Targets of interest
targets = {
    0xea0fe: 'Shouko Dev (checking ver)',
    0xea148: 'Shouko Dev (update complete?)',
    0xea180: 'check_version update',
    0xea19d: 'Shouko Dev enabled/disabled',
    0xea1d1: 'Shouko Dev tool disabled?',
    0xea1f6: 'check_version',
    0xea216: 'verify_license',
    0xea22d: 'Enter Your Key',
    0xea250: 'AuthManager::prompt_key_loop',
    0xea28b: 'Key input failed EOF',
    0xea2b5: 'AuthManager::save_key',
    0xea358: 'AuthManager::load_key',
    0x78690: 'Shouko Dev auth',
    0x786dd: 'Authentication successful',
    0x7869f: 'Authentication failed',
    0x786ce: 'Shouko Dev security rejected',
    0x6ede6: 'Shouko Dev security rejected 2',
    0x70734: 'Shouko Dev auth failed',
    0x70743: 'Auth failed.',
    0x7b6ca: 'Shouko Dev auth failed 2',
    0x7b6d9: 'Authentication failed 2',
    0x7b5cc: 'License updated successfully',
    0x7b1f5: 'KEY_NOT_FOUND',
    0x78518: 'license_key_found',
}

# collect adrp states
xrefs = {}
adrp_reg = {}
insns = list(md.disasm(text_data, text_addr))
print('insns:', len(insns))
for i, ins in enumerate(insns):
    m = ins.mnemonic
    if m == 'adrp':
        reg = ins.operands[0].reg
        imm = ins.operands[1].imm
        page = imm
        adrp_reg[reg] = (page, ins.address)
    elif m == 'add' and len(ins.operands) == 3 and ins.operands[2].type == 2:  # imm
        reg_dst = ins.operands[0].reg
        reg_src = ins.operands[1].reg
        imm = ins.operands[2].imm
        if reg_src in adrp_reg:
            page, padrp = adrp_reg[reg_src]
            if ins.address - padrp <= 16:
                tgt = page + imm
                if tgt in targets:
                    fn = func_at(ins.address)
                    xrefs.setdefault(tgt, []).append((ins.address, fn, i))
    # clear reg on write? keep simple, remove on any dest match
    # (skip to avoid complexity)

for tgt, name in sorted(targets.items()):
    xs = xrefs.get(tgt, [])
    print(f'\n=== {name} @ {tgt:#x}: {len(xs)} xrefs ===')
    seen = set()
    for addr, fn, idx in xs:
        key = fn[0] if fn else None
        print(f'  xref {addr:#x} in func {fn[0]:#x}+{fn[1]:#x}' if fn else f'  xref {addr:#x} (nofunc)')
        if key not in seen:
            seen.add(key)
