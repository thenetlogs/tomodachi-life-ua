@ Word chain (LastAndFirst) for Ukrainian: bucket Cyrillic words by first/last letter.
@ Original (update code, scene init at 0x4cf79c..0x4cf804) keeps a word only if its first and
@ last char are 'A'..'Z' and buckets it by c-'A' (26 buckets of 64 halfwords at scene+0x843c,
@ counts at scene+0x913c, last letter per word at scene+0x9170). With Cyrillic names no word
@ survives, the pool is empty and the event hangs (2026-12-20, fountain "Ланцюжок слів").
@ Patch: 0x4cf79c `bl hook_lf` (r2 = first class, r1 = last class, r2 = 0xff -> skip word),
@ 0x4cf7a0 nop, 0x4cf7ac..0x4cf7c4 nops, 0x4cf7fc `mov r0, r1`, 0x4cf800 nop.
@ 33 letters -> 26 classes: г=ґ, е=є, і=и=ї=й, ш=щ; ь, апостроф, латиниця й розділові пропускаються
@ при пошуку останньої літери (сіль -> л, консоль NES -> л); слово з такою першою літерою не береться.
@ ponytail: Latin item names (Game & Watch, R.O.B.) drop out of the game; add Latin classes if wanted.

        .arm
        .text
        .global hook_lf
hook_lf:                                @ r0 = name length; caller sp -> uppercased name (UTF-16)
        push    {r3, r5, r6, r7, lr}
        add     r5, sp, #20             @ caller's buffer
        mov     r6, r0
        mov     r2, #0xff
        ldrh    r0, [r5]
        bl      cls
        movs    r7, r0
        cmp     r7, #0xff
        beq     out
        add     r3, r5, r6, lsl #1      @ end of name
back:
        cmp     r3, r5
        bls     out
        ldrh    r0, [r3, #-2]!
        bl      cls
        cmp     r0, #0xff
        beq     back                    @ skip ь, ʼ, latin, punctuation
        mov     r1, r0
        add     r0, r4, r7, lsl #1      @ bucket full? (64 entries, no bound check in the game)
        add     r0, r0, #0x9100
        ldrh    r0, [r0, #0x3c]
        cmp     r0, #64
        movlo   r2, r7
out:
        pop     {r3, r5, r6, r7, pc}

cls:                                    @ r0 = UTF-16 char -> class 0..25 or 0xff; clobbers ip
        sub     r0, r0, #0x400
        sub     ip, r0, #0x90           @ Ґ ґ
        cmp     ip, #1
        movls   r0, #3
        bxls    lr
        cmp     r0, #0x60
        bhs     bad
        cmp     r0, #0x50               @ є і ї (0x45x) -> Є І Ї (0x40x)
        subhs   r0, r0, #0x50
        cmp     r0, #4                  @ Є
        moveq   r0, #5
        bxeq    lr
        cmp     r0, #6                  @ І
        cmpne   r0, #7                  @ Ї
        moveq   r0, #8
        bxeq    lr
        subs    r0, r0, #0x10           @ А..я -> 0..0x3f
        bmi     bad
        cmp     r0, #0x40
        bhs     bad
        and     r0, r0, #0x1f
        adr     ip, tbl
        ldrb    r0, [ip, r0]
        bx      lr
bad:
        mov     r0, #0xff
        bx      lr

tbl:    @ а б в г д е ж з и й к л м н о п р с т у ф х ц ч ш щ ъ ы ь э ю я
        .byte   0,1,2,3,4,5,6,7,8,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,23,0xff,0xff,0xff,0xff,24,25
        .align 2
