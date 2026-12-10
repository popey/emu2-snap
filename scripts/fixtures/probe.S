/* Owned 8086 DOS COM fixture. Read two bytes, multiply, write decimal 42,
 * reopen and verify the result, print it, then return through DOS int 21h.
 * Exit 11 means wrong input/product; 12 means file I/O failure.
 */
.intel_syntax noprefix
.code16
.arch i8086
.global _start
.text
_start:
    push cs
    pop ds
    push cs
    pop es
    mov dx, offset input_name
    mov ax, 0x3d00
    int 0x21
    jc io_error
    mov bx, ax
    mov dx, offset operands
    mov cx, 2
    mov ah, 0x3f
    int 0x21
    jc io_error
    cmp ax, 2
    jne input_error
    mov ah, 0x3e
    int 0x21
    jc io_error
    mov al, byte ptr [operands]
    mul byte ptr [operands+1]
    cmp ax, 42
    jne input_error
    mov bl, 10
    div bl
    add al, '0'
    add ah, '0'
    mov word ptr [result], ax
    mov dx, offset output_name
    xor cx, cx
    mov ah, 0x3c
    int 0x21
    jc io_error
    mov bx, ax
    mov dx, offset result
    mov cx, 4
    mov ah, 0x40
    int 0x21
    jc io_error
    cmp ax, 4
    jne io_error
    mov ah, 0x3e
    int 0x21
    jc io_error
    mov dx, offset output_name
    mov ax, 0x3d00
    int 0x21
    jc io_error
    mov bx, ax
    mov dx, offset readback
    mov cx, 5
    mov ah, 0x3f
    int 0x21
    jc io_error
    cmp ax, 4
    jne io_error
    mov ah, 0x3e
    int 0x21
    jc io_error
    mov si, offset result
    mov di, offset readback
    mov cx, 4
    cld
    repe cmpsb
    jne io_error
    mov bx, 1
    mov dx, offset readback
    mov cx, 4
    mov ah, 0x40
    int 0x21
    jc io_error
    cmp ax, 4
    jne io_error
    mov ax, 0x4c00
    int 0x21
input_error:
    mov ax, 0x4c0b
    int 0x21
io_error:
    mov ax, 0x4c0c
    int 0x21
input_name: .asciz "INPUT.BIN"
output_name: .asciz "OUTPUT.TXT"
operands: .space 2
result: .ascii "??\r\n"
readback: .space 5
