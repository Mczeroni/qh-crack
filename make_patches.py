import sys, os, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon')
from find_auth import Bin
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN, CS_ARCH_ARM64, CS_MODE_ARM as ARM64_MODE, CS_ARCH_X86, CS_MODE_64, CS_MODE_32

ROOT = r'C:\Users\Mczeroni\Desktop\qh rejon'
PATCHES = {
    'aarch64': {
        'auth': 0x3853bc,
        'verify': 0x37ada0,
        'bytes': bytes.fromhex('20008052c0035fd6'),
        'mode': 'arm64',
    },
    'arm': {
        'auth': 0x2473a0,
        'verify': 0x23e414,
        'bytes': bytes.fromhex('01207047'),
        'mode': 'thumb',
    },
    'x86_64': {
        'auth': 0x42ab90,
        'verify': 0x41c0b0,
        'bytes': bytes.fromhex('b801000000c3'),
        'mode': 'x64',
    },
    'i686': {
        'auth': 0x3faf09,
        'verify': 0x3ec107,
        'bytes': bytes.fromhex('b801000000c3'),
        'mode': 'x86',
    },
}

out_root = os.path.join(ROOT, 'output')
for arch, spec in PATCHES.items():
    path = os.path.join(ROOT, 'branches', arch, 'main')
    b = Bin(path)
    data = bytearray(b.raw)
    offs = []
    for name in ('auth', 'verify'):
        va = spec[name]
        off = b.va2off(va)
        assert off is not None, (arch, name)
        offs.append((name, va, off))
        data[off:off+len(spec['bytes'])] = spec['bytes']
    outdir = os.path.join(out_root, arch)
    os.makedirs(outdir, exist_ok=True)
    outpath = os.path.join(outdir, 'main')
    open(outpath, 'wb').write(data)
    print(f'{arch}: wrote {outpath}')
    for name, va, off in offs:
        print(f'  {name}: va={va:#x} off={off:#x} bytes={spec["bytes"].hex()}')
    # disassemble patched starts
    for name, va, off in offs:
        if spec['mode'] == 'arm64':
            md = Cs(CS_ARCH_ARM64, ARM64_MODE)
        elif spec['mode'] == 'thumb':
            md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
        elif spec['mode'] == 'x64':
            md = Cs(CS_ARCH_X86, CS_MODE_64)
        else:
            md = Cs(CS_ARCH_X86, CS_MODE_32)
        insns = list(md.disasm(data[off:off+len(spec['bytes'])], va))
        print('   ', '; '.join(f'{i.address:#x}: {i.mnemonic} {i.op_str}' for i in insns))
