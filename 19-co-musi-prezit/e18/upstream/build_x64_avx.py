#!/usr/bin/env python3
"""
Zero-dependency bare-metal x86-64 + AVX1 (Ivy Bridge) PXE builder.
Links boot64_avx.s at 0x7C00 (1024 B) + C payload at 0x8000 -> flat boot.pxe.
Verifies image fits cleanly below page tables at 0x40000 (max 230,400 B).
"""
import os
import struct
import subprocess
import sys

BOOT_BASE = 0x7C00
KMAIN_BASE = 0x8000
PT_BASE = 0x40000
TRAMPOLINE_SIZE = KMAIN_BASE - BOOT_BASE  # 1024 B
MAX_TOTAL_SIZE = PT_BASE - BOOT_BASE      # 230,400 B


def extract_boot64(s_path):
    obj = "/tmp/m92p_boot64_avx.o"
    subprocess.run(
        ["clang", "-target", "x86_64-unknown-none-elf", "-x", "assembler", "-c", s_path, "-o", obj],
        check=True,
    )
    data = open(obj, "rb").read()
    os.remove(obj)
    assert data[:4] == b"\x7fELF" and data[4] == 2
    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)
    shstr_off = struct.unpack_from("<Q", data, e_shoff + e_shstrndx * e_shentsize + 24)[0]
    text = None
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size = struct.unpack_from("<IIQQQQ", data, off)
        name = data[shstr_off + sh_name:data.index(b"\x00", shstr_off + sh_name)].decode()
        if name == ".text":
            text = data[sh_offset:sh_offset + sh_size]
        elif name.startswith(".rela.text") and sh_size > 0:
            raise RuntimeError(f"boot64_avx.s has unresolved relocations ({sh_size} B)")
    assert text is not None and len(text) <= TRAMPOLINE_SIZE, f"boot64_avx too big: {len(text)}"
    return text + b"\x90" * (TRAMPOLINE_SIZE - len(text))


def link_elf64_flat(c_path, base_addr=KMAIN_BASE):
    obj = "/tmp/m92p_kmain_avx.o"
    subprocess.run(
        [
            "clang",
            "-target", "x86_64-unknown-none-elf",
            "-march=ivybridge", "-mavx", "-mno-avx2", "-mno-fma",
            "-O3", "-ffreestanding", "-fno-builtin",
            "-fno-pic", "-fno-pie", "-mcmodel=small",
            "-fno-stack-protector", "-mno-red-zone",
            "-fno-asynchronous-unwind-tables",
            "-Wall", "-Wextra",
            "-c", c_path, "-o", obj,
        ],
        check=True,
    )
    data = open(obj, "rb").read()
    os.remove(obj)
    assert data[:4] == b"\x7fELF" and data[4] == 2

    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)
    shstr_off = struct.unpack_from("<Q", data, e_shoff + e_shstrndx * e_shentsize + 24)[0]

    sections = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info, sh_addralign, sh_entsize = struct.unpack_from(
            "<IIQQQQIIQQ", data, off
        )
        name = data[shstr_off + sh_name:data.index(b"\x00", shstr_off + sh_name)].decode()
        sections.append({
            "idx": i, "name": name, "type": sh_type, "flags": sh_flags,
            "offset": sh_offset, "size": sh_size, "link": sh_link, "info": sh_info,
            "align": max(1, sh_addralign), "entsize": sh_entsize,
        })

    alloc = [s for s in sections if (s["flags"] & 2) and s["size"] > 0]
    def sec_order(s):
        if s["name"] == ".text.entry":
            return (0, s["idx"])
        if s["name"].startswith(".text"):
            return (1, s["idx"])
        if s["name"].startswith(".rodata"):
            return (2, s["idx"])
        if s["name"].startswith(".data"):
            return (3, s["idx"])
        if s["name"].startswith(".bss"):
            return (4, s["idx"])
        return (5, s["idx"])

    alloc.sort(key=sec_order)
    sec_vaddr = {}
    img = bytearray()
    for s in alloc:
        align = s["align"]
        pad = (-len(img)) % align
        img.extend(b"\x00" * pad)
        sec_vaddr[s["idx"]] = base_addr + len(img)
        if s["type"] == 8:  # SHT_NOBITS (.bss)
            img.extend(b"\x00" * s["size"])
        else:
            img.extend(data[s["offset"]:s["offset"] + s["size"]])

    symtab = next(s for s in sections if s["type"] == 2)
    strtab = sections[symtab["link"]]
    str_bytes = data[strtab["offset"]:strtab["offset"] + strtab["size"]]
    syms = []
    for pos in range(symtab["offset"], symtab["offset"] + symtab["size"], symtab["entsize"]):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, pos)
        sname = str_bytes[st_name:str_bytes.index(b"\x00", st_name)].decode() if st_name else ""
        syms.append((sname, st_info, st_shndx, st_value))

    kmain_found = False
    for sname, _, shndx, val in syms:
        if sname == "kmain":
            kaddr = sec_vaddr[shndx] + val
            assert kaddr == base_addr, f"kmain expected at 0x{base_addr:x}, got 0x{kaddr:x}"
            kmain_found = True
    assert kmain_found, "kmain symbol not found"

    for s in sections:
        if s["type"] != 4:
            continue
        target_idx = s["info"]
        if target_idx not in sec_vaddr:
            continue
        target_base = sec_vaddr[target_idx]
        for pos in range(s["offset"], s["offset"] + s["size"], s["entsize"]):
            r_offset, r_info, r_addend = struct.unpack_from("<QQq", data, pos)
            sym_idx = r_info >> 32
            r_type = r_info & 0xFFFFFFFF
            sname, _, shndx, sval = syms[sym_idx]
            if shndx == 0:
                raise RuntimeError(f"Undefined external symbol: {sname}")
            if shndx not in sec_vaddr:
                raise RuntimeError(f"Relocation against unmapped section {shndx} ({sname})")
            S = sec_vaddr[shndx] + sval
            P = target_base + r_offset
            img_off = P - base_addr
            if r_type == 1:  # R_X86_64_64
                struct.pack_into("<Q", img, img_off, (S + r_addend) & 0xFFFFFFFFFFFFFFFF)
            elif r_type in (2, 4):  # R_X86_64_PC32, R_X86_64_PLT32
                struct.pack_into("<i", img, img_off, S + r_addend - P)
            elif r_type == 10:  # R_X86_64_32
                struct.pack_into("<I", img, img_off, (S + r_addend) & 0xFFFFFFFF)
            elif r_type == 11:  # R_X86_64_32S
                struct.pack_into("<i", img, img_off, S + r_addend)
            else:
                raise RuntimeError(f"Unsupported relocation type {r_type} for {sname}")

    return bytes(img)


def main():
    c_src = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    out_pxe = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "boot.pxe")
    boot_s = os.path.join(root, "payloads", "boot64_avx.s")
    tramp = extract_boot64(boot_s)
    body = link_elf64_flat(c_src, KMAIN_BASE)
    blob = tramp + body
    if len(blob) > MAX_TOTAL_SIZE:
        raise RuntimeError(f"Image too large ({len(blob)} B > {MAX_TOTAL_SIZE} B before page tables at 0x40000)")
    with open(out_pxe, "wb") as f:
        f.write(blob)
    print(f"BUILT x86-64 AVX PXE {out_pxe}: {len(tramp)} B trampoline + {len(body)} B C payload = {len(blob)} bytes (limit {MAX_TOTAL_SIZE} B)")


if __name__ == "__main__":
    main()
