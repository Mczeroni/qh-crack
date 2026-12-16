import sys, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon')
from find_auth import Bin
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from capstone import arm as armc

PC_REGS = {armc.ARM_REG_PC}

def reg_of(op):
    return op.reg if op.type == 1 else None

def emulate_function(b, base, rng, mode_name, targets, log_any_ro=False, ro_range=None):
    mode = CS_MODE_THUMB if mode_name == 'thumb' else CS_MODE_ARM
    md = Cs(CS_ARCH_ARM, mode | CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    md.skipdata = True
    o = b.va2off(base)
    if o is None: return []
    try:
        insns = list(md.disasm(b.raw[o:o+rng], base))
    except Exception:
        return []
    const = {}
    hits = []
    def pc_value(addr):
        if mode_name == 'thumb':
            return (addr + 4) & ~3
        else:
            return addr + 8
    for ins in insns:
        try:
            ops = ins.operands
        except Exception:
            continue
        m = ins.mnemonic
        # normalize mnemonics
        if m.startswith('ldr') and not m.startswith('ldrb') and not m.startswith('ldrh') and not m.startswith('ldrd'):
            if len(ops) == 2 and ops[0].type == 1 and ops[1].type == 3:
                Rd = ops[0].reg
                mem = ops[1].mem
                base_reg = mem.base
                disp = mem.disp
                if base_reg == armc.ARM_REG_PC:
                    lit = pc_value(ins.address) + disp
                    raw = b.read(lit, 4)
                    if raw:
                        const[Rd] = struct.unpack('<I', raw)[0]
                elif base_reg in const:
                    eff = (const[base_reg] + disp) & 0xffffffff
                    if eff in targets:
                        hits.append((ins.address, m, ins.op_str, eff, targets[eff]))
                    raw = b.read(eff, 4)
                    if raw:
                        const[Rd] = struct.unpack('<I', raw)[0]
                else:
                    if Rd in const: del const[Rd]
        elif m.startswith('ldrb') or m.startswith('ldrh') or m.startswith('ldrsb') or m.startswith('ldrsh'):
            if len(ops) == 2 and ops[0].type == 1 and ops[1].type == 3:
                Rd = ops[0].reg
                mem = ops[1].mem
                if mem.base == armc.ARM_REG_PC:
                    lit = pc_value(ins.address) + mem.disp
                    raw = b.read(lit, 4)
                    if raw:
                        const[Rd] = struct.unpack('<I', raw)[0]
                elif mem.base in const:
                    eff = (const[mem.base] + mem.disp) & 0xffffffff
                    if eff in targets:
                        hits.append((ins.address, m, ins.op_str, eff, targets[eff]))
                if Rd in const: del const[Rd]
        elif m in ('mov', 'movs', 'mov.w') and len(ops) == 2 and ops[0].type == 1:
            Rd = ops[0].reg
            if ops[1].type == 1:
                Rm = ops[1].reg
                if Rm in const: const[Rd] = const[Rm]
                elif Rd in const: del const[Rd]
            elif ops[1].type == 2:
                const[Rd] = ops[1].imm & 0xffffffff
            else:
                const.pop(Rd, None)
        elif m in ('movw',):
            if len(ops) == 2 and ops[0].type == 1 and ops[1].type == 2:
                const[ops[0].reg] = ops[1].imm & 0xffff
        elif m in ('movt',):
            if len(ops) == 2 and ops[0].type == 1 and ops[1].type == 2:
                Rd = ops[0].reg
                old = const.get(Rd, 0)
                const[Rd] = ((ops[1].imm & 0xffff) << 16) | (old & 0xffff)
        elif m in ('add', 'adds', 'add.w', 'sub', 'subs', 'sub.w', 'adr', 'adr.w'):
            if len(ops) >= 2 and ops[0].type == 1:
                Rd = ops[0].reg
                # 2 operands: add Rd, Rm means Rd = Rd + Rm (Thumb shorthand)
                if len(ops) == 2:
                    src = ops[1]
                    sign = -1 if m.startswith('sub') else 1
                    old = const.get(Rd)
                    if src.type == 1:
                        Rm = src.reg
                        if Rm == armc.ARM_REG_PC:
                            pv = pc_value(ins.address)
                            if old is not None:
                                const[Rd] = (old + sign * pv) & 0xffffffff
                            else:
                                const.pop(Rd, None)
                        elif Rm == Rd and old is not None:
                            const[Rd] = (old + sign * old) & 0xffffffff
                        elif Rm in const and old is not None:
                            const[Rd] = (old + sign * const[Rm]) & 0xffffffff
                        else:
                            const.pop(Rd, None)
                    elif src.type == 2:
                        if old is not None:
                            const[Rd] = (old + sign * src.imm) & 0xffffffff
                        else:
                            # adr Rd, #imm may carry absolute target
                            const[Rd] = src.imm & 0xffffffff
                elif len(ops) == 3:
                    a, bop, cop = ops[0], ops[1], ops[2]
                    sign = -1 if m.startswith('sub') else 1
                    if bop.type == 1 and cop.type == 2:
                        Rn = bop.reg; imm = cop.imm
                        if Rn == armc.ARM_REG_PC:
                            val = (pc_value(ins.address) + sign * imm) & 0xffffffff
                        elif Rn in const:
                            val = (const[Rn] + sign * imm) & 0xffffffff
                        else:
                            val = None
                        if val is not None:
                            const[Rd] = val
                        else:
                            const.pop(Rd, None)
                    elif bop.type == 1 and cop.type == 1:
                        Rn = bop.reg; Rm = cop.reg
                        if Rn in const and Rm in const:
                            const[Rd] = (const[Rn] + sign * const[Rm]) & 0xffffffff
                        elif Rn == armc.ARM_REG_PC and Rm in const:
                            const[Rd] = (pc_value(ins.address) + sign * const[Rm]) & 0xffffffff
                        elif Rn in const and Rm == armc.ARM_REG_PC:
                            const[Rd] = (const[Rn] + sign * pc_value(ins.address)) & 0xffffffff
                        else:
                            const.pop(Rd, None)
        # check const values that equal targets after any instruction
        for r, v in list(const.items()):
            if v in targets:
                hits.append((ins.address, m, ins.op_str, v, targets[v]))
        # record any rodata constant for debugging
        if log_any_ro and ro_range:
            for r, v in const.items():
                if ro_range[0] <= v < ro_range[1]:
                    hits.append((ins.address, 'RO:' + m, ins.op_str, v, 'ro'))
    return hits

if __name__ == '__main__':
    b = Bin(r'C:\Users\Mczeroni\Desktop\qh rejon\branches\arm\main')
    b.load_funcs()
    targets = {0xbedc2: 'verify_license', 0xbeca1: 'checking version', 0xbedd0: 'enter key', 0x4f175: 'auth success',
               0xbedc1: 'verify-1', 0xbeca0: 'checking-1'}
    hits = []
    for start, rng in b.funcs:
        base = start & ~1
        for mode_name in ('thumb', 'arm'):
            hs = emulate_function(b, base, rng, mode_name, targets)
            for h in hs:
                hits.append((mode_name, base, rng, h))
    print('hits', len(hits))
    seen = set()
    for mode_name, base, rng, h in hits[:200]:
        key = (h[0], h[3])
        if key in seen: continue
        seen.add(key)
        print(mode_name, 'func', hex(base), hex(rng), 'ins', hex(h[0]), h[1], h[2], '=>', hex(h[3]), h[4])
