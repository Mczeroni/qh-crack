import sys
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon')
from reutil import RE
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

r = RE(r'C:\Users\Mczeroni\Desktop\qh rejon\caylapbu\main')
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
calls = {}  # target -> list of (addr, mnemonic, funcstart)
targets = [int(x, 0) for x in sys.argv[1:]] if len(sys.argv) > 1 else [0x415890, 0x413578, 0x413f60, 0x367c68, 0x37ada0, 0x3853bc, 0x3868f4]
tset = set(targets)
for ins in md.disasm(r.text_data, r.text_addr):
    if ins.mnemonic in ('bl', 'b') and ins.operands and ins.operands[0].type == 2:
        tgt = ins.operands[0].imm
        if tgt in tset:
            fn = r.func_at(ins.address)
            calls.setdefault(tgt, []).append((ins.address, ins.mnemonic, fn[0] if fn else None))

for t in targets:
    print(f'=== callers of {t:#x} ({r.cstr(t,40)!r}?) ===')
    for a, m, f in calls.get(t, []):
        print(f'  {a:#x} {m} in func {f:#x}' if f else f'  {a:#x} {m}')
