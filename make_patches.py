import sys, os
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon')
from find_auth import Bin
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN, CS_ARCH_ARM64, CS_MODE_ARM as ARM64_MODE, CS_ARCH_X86, CS_MODE_64, CS_MODE_32

ROOT = r'C:\Users\Mczeroni\Desktop\qh rejon'

# Each entry: (name, va, bytes, mode)
# auth/verify: force license checks true.
# integrity: self-integrity hash guard reads /proc/self/exe; must return false
#            (no tamper) or patched binaries exit(111) silently at startup.
PATCHES = {
    'aarch64': {
        'patches': [
            ('auth', 0x3853bc, bytes.fromhex('20008052c0035fd6'), 'arm64'),
            ('verify', 0x37ada0, bytes.fromhex('20008052c0035fd6'), 'arm64'),
        ],
    },
    'arm': {
        'patches': [
            ('auth', 0x2473a0, bytes.fromhex('01207047'), 'thumb'),
            ('verify', 0x23e414, bytes.fromhex('01207047'), 'thumb'),
        ],
    },
    'x86_64': {
        'patches': [
            ('auth', 0x42ab90, bytes.fromhex('b801000000c3'), 'x64'),
            ('verify', 0x41c0b0, bytes.fromhex('b801000000c3'), 'x64'),
            # xor eax,eax; ret  -> self-integrity guard returns 0 (untampered)
            ('integrity', 0x401984, bytes.fromhex('31c0c3'), 'x64'),
        ],
    },
    'i686': {
        'patches': [
            ('auth', 0x3faf09, bytes.fromhex('b801000000c3'), 'x86'),
            ('verify', 0x3ec107, bytes.fromhex('b801000000c3'), 'x86'),
        ],
    },
}

out_root = os.path.join(ROOT, 'output')
for arch, spec in PATCHES.items():
    path = os.path.join(ROOT, 'branches', arch, 'main')
    b = Bin(path)
    data = bytearray(b.raw)
    offs = []
    for name, va, pbytes, mode in spec['patches']:
        off = b.va2off(va)
        assert off is not None, (arch, name)
        offs.append((name, va, off, pbytes, mode))
        data[off:off+len(pbytes)] = pbytes
    outdir = os.path.join(out_root, arch)
    os.makedirs(outdir, exist_ok=True)
    outpath = os.path.join(outdir, 'main')
    open(outpath, 'wb').write(data)
    print(f'{arch}: wrote {outpath}')
    for name, va, off, pbytes, mode in offs:
        print(f'  {name}: va={va:#x} off={off:#x} bytes={pbytes.hex()}')
        if mode == 'arm64':
            md = Cs(CS_ARCH_ARM64, ARM64_MODE)
        elif mode == 'thumb':
            md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
        elif mode == 'x64':
            md = Cs(CS_ARCH_X86, CS_MODE_64)
        else:
            md = Cs(CS_ARCH_X86, CS_MODE_32)
        insns = list(md.disasm(data[off:off+len(pbytes)], va))
        print('   ', '; '.join(f'{i.address:#x}: {i.mnemonic} {i.op_str}' for i in insns))
