@ Tomodachi Life EUR (000400000008C400) - load our font from RomFS instead of the
@ system shared font.  Built by build.py into code.ips (Luma3DS game patching).
@
@ Found by disassembly of work/orig/code.bin (load address 0x100000):
@   0x10aa40  holder->sharedFont = nn::pl::GetSharedFontAddress()   (+0x80 past the
@             0x80-byte header of the mapped shared-font block, already CFNU/relocated)
@   0x1042e0  in the boot init (0x103cf8), right after MountRom("rom:") at 0x103dbc:
@               ldr r0,=0xace5ec ; ldr r1,[r0]   @ r1 = shared-font holder
@               ldr r0,[sb]                      @ r0 = FontManager (1 slot)
@   0x1042ec    ldr r2,[r1,#4]                   @ r2 = shared font   <-- PATCHED to "bl hook_font"
@               ldr r1,=0xa78cbc ; ldr r3,[r1]   @ r3 = "cbf_std.bcfnt"
@               mov r1,#0 ; bl 0x107454          @ FontManager::Register(0, font, name)
@   0x107454  -> ResFont::SetResource(0x118fb8): CFNU used as is, CFNT relocated IN PLACE
@             (so our buffer must be writable) -> draw buffer from heap 1.
@   Every layout accessor gets this font by name (0x3e4f28..0x3e4f48), so it is the only
@   font the game draws with.
@
@ hook_font returns r2 = our font (CFNT read from rom:/font/cbf_std.bcfnt into device
@ memory), or the shared font if anything fails.  r0/r1 are preserved for the caller.

        .arm
        .text
        .global hook_font

        @ Function addresses come from build.py (--defsym), one set per game version:
        @ FS_TryOpenFile  Result (u32 fb[5], const wchar_t* path, u32 mode)
        @ FS_TryGetSize   Result (u32 fb[5], s64* out)
        @ FS_TryRead      Result (u32 fb[5], s32* outRead, void* buf, u32 size)
        @ FS_Close        void (impl = fb[0] & ~1), NULL-safe
        @ Heap_Alloc      void* (size, heapIndex, align); heap 1 = device memory

hook_font:
        push    {r0, r1, r4-r8, lr}     @ 8 regs: sp stays 8-aligned
        sub     sp, sp, #0x20           @ sp+0 fb[5], sp+0x14 readCount, sp+0x18 s64 size
        mov     r0, #0
        mov     r1, #0
        mov     r2, #0
        mov     r3, #0
        stmia   sp, {r0-r3}
        str     r0, [sp, #0x10]

        mov     r0, sp
        adr     r1, font_path
        mov     r2, #1                  @ OPEN_MODE_READ
        bl      FS_TryOpenFile
        cmp     r0, #0
        blt     fallback                @ no file -> stock behaviour

        mov     r0, sp
        add     r1, sp, #0x18
        bl      FS_TryGetSize
        cmp     r0, #0
        blt     close_fallback
        ldr     r5, [sp, #0x18]         @ size (low word)

        mov     r0, r5
        mov     r1, #1                  @ device heap: GPU reads glyph sheets from here
        mov     r2, #0x80               @ sheets are 0x80-aligned inside the file
        bl      Heap_Alloc
        movs    r4, r0
        beq     close_fallback          @ out of memory -> shared font

        mov     r0, sp
        add     r1, sp, #0x14
        mov     r2, r4
        mov     r3, r5
        bl      FS_TryRead
        cmp     r0, #0
        blt     close_fallback          @ ponytail: buffer leaks on a read error (boot-only, once)
        ldr     r0, [sp, #0x14]
        cmp     r0, r5
        bne     close_fallback

        ldr     r0, [sp]
        bic     r0, r0, #1
        bl      FS_Close
        mov     r2, r4                  @ our CFNT
        b       done

close_fallback:
        ldr     r0, [sp]
        bic     r0, r0, #1
        bl      FS_Close
fallback:
        ldr     r1, [sp, #0x24]         @ saved r1 = shared-font holder
        ldr     r2, [r1, #4]            @ the instruction we replaced
done:
        add     sp, sp, #0x20
        pop     {r0, r1, r4-r8, pc}

        .align 2
font_path:
        .string16 "rom:/font/cbf_std.bcfnt"
        .align 2
