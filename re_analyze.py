import sys, struct
sys.path.insert(0, r'C:\Users\Mczeroni\Desktop\qh rejon\re_tools')
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

PATH = r'C:\Users\Mczeroni\Desktop\qh rejon\caylapbu\main'
f = open(PATH, 'rb')
data = f.read()
elf = ELFFile(open(PATH, 'rb'))

def vaddr_to_off(va):
    for seg in elf.iter_segments():
        if seg['p_type'] == 'PT_LOAD':
            start = seg['p_vaddr']; end = start + seg['p_filesz']
            if start <= va < end:
                return seg['p_offset'] + (va - start)
    return None

def off_to_vaddr(off):
    for seg in elf.iter_segments():
        if seg['p_type'] == 'PT_LOAD':
            start = seg['p_offset']; end = start + seg['p_filesz']
            if start <= off < end:
                return seg['p_vaddr'] + (off - start)
    return None

sections = []
for s in elf.iter_sections():
    sections.append((s.name, s['sh_addr'], s['sh_offset'], s['sh_size'], s['sh_flags']))

def sec_of(va):
    for name, addr, off, size, flags in sections:
        if addr <= va < addr + size:
            return name
    return None

terms = [
    b'Enter Your Key',
    b'verify_license',
    b'prompt_key_loop',
    b'AuthManager',
    b'Authentication successful',
    b'Authentication failed',
    b'Key input failed',
    b'Load license key failed',
    b'Failed to save key',
    b'Security authorization rejected',
    b'Auth failed.',
    b'License updated successfully',
    b'KEY_NOT_FOUND',
    b'license_key_found',
    b'Tool is disabled',
    b'check_version',
    b'Shouko Dev',
    b'Shouko/',
    b'AuthManager::',
]

for t in terms:
    idx = 0
    while True:
        idx = data.find(t, idx)
        if idx < 0: break
        va = off_to_vaddr(idx)
        print(f'{t!r}: file=0x{idx:x} va={va:#x} sec={sec_of(va) if va else None}')
        idx += 1
