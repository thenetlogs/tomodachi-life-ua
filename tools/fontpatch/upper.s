@ Capital first letter ("яловичина" -> "Яловичина"): the game's to_upper(u16 *out, u16 c) maps я to Ё
@ and does not know є і ї ґ (profile, console 2026-12-22). This replaces its Cyrillic branch in
@ place, the same 7 instructions. On entry r1 = c, r2 = c - 0x20; TAIL stores r2, NONE returns 0.
        .arm
        .text
        .global upper
upper:  sub     r3, r1, #0x430
        cmp     r3, #0x20               @ а..я: c - 0x20
        subhs   r2, r1, #0x50           @ ѐ..џ (є і ї): c - 0x50
        cmp     r3, #0x61               @ ґ: c - 1
        subeq   r2, r1, #1
        cmpne   r3, #0x2f
        bhi     NONE
