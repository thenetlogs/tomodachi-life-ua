@ Concert songs: the singing engine never sees Cyrillic (update code only).
@ The line shown on screen is also the text that is sung. 0x743eb0 asks 0x742e88 for every word
@ whether it has a singable char (Latin/digit for the current language); a Cyrillic word has none
@ and is sung as filler ("shabadabada", console 2026-12-22). ArcVoice is not read for songs.
@ Patch: 0x4a5ff0 `bl 0x743504` -> `bl hook_sing`: r2 = the caller's private copy of the line
@ (stack, 256 UTF-16 chars), rewritten in place to the Latin spelling of voice.word_de.
@ The code lives in the body of 0x742e88 (820 bytes, one caller), replaced by the short is_sung.
@ One-consonant words (з, в, й) are glued to the next word, or the synth spells the letter.

        .syntax divided
        .arm
        .text
        .global is_sung, hook_sing
is_sung:                                @ r0 = char -> 1 if it can be sung; must stay first
        orr     r1, r0, #0x20
        sub     r1, r1, #'a'
        cmp     r1, #25
        subhi   r1, r0, #'0'
        cmphi   r1, #9
        subhi   r1, r0, #0xc0           @ Latin-1 letters: ä ö ü ß ...
        cmphi   r1, #0x3f
        movls   r0, #1
        movhi   r0, #0
        bx      lr

hook_sing:
        push    {r0-r11, lr}
        sub     sp, sp, #0x204          @ copy of the line
        mov     r5, r2                  @ r5 = output
        add     r6, r2, #0x1f0          @ r6 = output limit: 248 chars + 7 + terminator
        mov     r4, sp                  @ r4 = input
        mov     r0, #0
copy:   ldrh    r1, [r2], #2
        strh    r1, [r4, r0]
        add     r0, r0, #2
        cmp     r1, #0
        cmpne   r0, #0x200
        bne     copy
        mov     r1, #0
        strh    r1, [r4, r0]
        mov     r7, #0xff               @ r7 = previous letter (0xff: word start)
        adr     r11, table
next:   ldrh    r9, [r4], #2            @ r9 = char as written
        cmp     r9, #0
        cmpne   r5, r6
        bhs     done
        mov     r0, r9
        bl      class
        mov     r8, r0                  @ r8 = letter
        ldrh    r0, [r4]
        bl      class
        mov     r10, r0                 @ r10 = next letter (0xff: word end)
        cmp     r8, #0xff
        streqh  r9, [r5], #2            @ not Ukrainian: as is
        beq     step
        mov     r3, r8                  @ r3 = table entry
        cmp     r8, #17                 @ с
        bne     1f
        sub     r1, r10, #23            @ ч ш щ
        cmp     r1, #2
        subhi   r1, r10, #21            @ х
        cmphi   r1, #0
        movls   r3, #37                 @ ß, so that it does not merge into "sch"
        bls     emit
        mov     r0, r7
        bl      vowel
        bcs     emit
        mov     r0, r10
        bl      vowel
        movcc   r3, #38                 @ s; "ss" only next to a vowel
        b       emit
1:      cmp     r8, #21                 @ х at the start: h
        bne     1f
        cmp     r7, #0xff
        moveq   r3, #39
        b       emit
1:      cmp     r8, #5                  @ final е: ä
        bne     1f
        cmp     r10, #0xff
        moveq   r3, #40
        b       emit
1:      cmp     r8, #2                  @ в before a consonant or at the end, not first: u
        bne     1f
        cmp     r7, #0xff
        beq     emit
        mov     r0, r10
        bl      vowel
        movcc   r3, #41
        b       emit
1:      cmp     r8, #28                 @ ьо: j
        cmpeq   r10, #14
        moveq   r3, #42
emit:   mov     r2, r11                 @ walk to string number r3
5:      subs    r3, r3, #1
        bmi     7f
6:      ldrb    r0, [r2], #1
        cmp     r0, #0
        bne     6b
        b       5b
7:      ldrb    r0, [r2], #1
        cmp     r7, #0xff               @ capital first letter
        bne     2f
        sub     r1, r9, #0x400
        cmp     r1, #0x90               @ Ґ
        cmpne   r1, #0x2f               @ Є І Ї А..Я
        subls   r0, r0, #0x20
2:      cmp     r0, #0
        beq     glue
        strh    r0, [r5], #2
        ldrb    r0, [r2], #1
        b       2b
glue:   cmp     r7, #0xff               @ a word of one consonant
        cmpeq   r10, #0xff
        bne     step
        mov     r0, r8
        bl      vowel
        bcs     step
        ldrh    r0, [r4]
        cmp     r0, #0x20
        bne     step
        ldrh    r0, [r4, #2]
        bl      class
        cmp     r0, #0xff
        addne   r4, r4, #2              @ skip the space
        movne   r8, #0xff               @ the next letter still starts a word
step:   mov     r7, r8
        b       next
done:   mov     r0, #0
        strh    r0, [r5]
        add     sp, sp, #0x204
        pop     {r0-r11, lr}
        b       Sing

vowel:                                  @ r0 = letter -> carry set if а е и о у ю я є і ї
        cmp     r0, #32
        rsbhs   r0, r0, #34             @ 32..34 -> 2..0, others wrap
        bhs     3f
        ldr     r1, =0xc0084121
        add     r0, r0, #1
        lsrs    r1, r1, r0              @ carry = bit of the letter
        bx      lr
3:      rsbs    r0, r0, #2              @ carry set if r0 <= 2
        bx      lr

class:                                  @ r0 = char -> 0..31 а..я, 32 є, 33 і, 34 ї, 35 ґ, 36 ', 0xff
        cmp     r0, #0x27
        ldrne   r1, =0x2019
        cmpne   r0, r1
        moveq   r0, #36
        bxeq    lr
        sub     r0, r0, #0x400
        bic     r1, r0, #1
        cmp     r1, #0x90
        moveq   r0, #35
        bxeq    lr
        cmp     r0, #0x50               @ є і ї -> Є І Ї
        subhs   r0, r0, #0x50
        cmphs   r0, #0x10
        bhs     4f
        cmp     r0, #4
        moveq   r0, #32
        bxeq    lr
        sub     r1, r0, #6
        cmp     r1, #1
        addls   r0, r1, #33
        bxls    lr
        cmp     r0, #0x10
        blo     bad
        cmp     r0, #0x50
        bhs     bad
        sub     r0, r0, #0x10
        and     r0, r0, #0x1f
        bx      lr
4:
bad:    mov     r0, #0xff
        bx      lr
        .ltorg
table:  @ zero-terminated: а..я, є і ї ґ ', then the special cases 37..42
        .asciz  "a"
        .asciz  "b"
        .asciz  "w"
        .asciz  "h"
        .asciz  "d"
        .asciz  "e"
        .asciz  "sch"
        .asciz  "s"
        .asciz  "i"
        .asciz  "j"
        .asciz  "k"
        .asciz  "l"
        .asciz  "m"
        .asciz  "n"
        .asciz  "o"
        .asciz  "p"
        .asciz  "r"
        .asciz  "ss"
        .asciz  "t"
        .asciz  "u"
        .asciz  "f"
        .asciz  "ch"
        .asciz  "z"
        .asciz  "tsch"
        .asciz  "sch"
        .asciz  "schtsch"
        .byte   0
        .asciz  "i"
        .byte   0
        .asciz  "e"
        .asciz  "ju"
        .asciz  "ja"
        .asciz  "je"
        .asciz  "i"
        .asciz  "ji"
        .asciz  "g"
        .byte   0
        .asciz  "\337"
        .asciz  "s"
        .asciz  "h"
        .asciz  "\344"
        .asciz  "u"
        .asciz  "j"
        .align 2
