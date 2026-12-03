ENTRY(reset)
MEMORY {
 FLASH(rx): ORIGIN = 0x08000000, LENGTH = 512K
 RAM(rwx): ORIGIN = 0x20000000, LENGTH = 128K
}
SECTIONS {
 .vectors : { KEEP(*(.vectors)) } > FLASH
 .text : { *(.text*) *(.rodata*) } > FLASH
 .ARM.exidx : { *(.ARM.exidx*) } > FLASH
 .data : { *(.data*) } > RAM
 .bss (NOLOAD) : { . = ALIGN(4); _zero_start = .; *(.bss*) *(COMMON) . = ALIGN(4); _zero_end = .; } > RAM
 _stack_top = ORIGIN(RAM) + LENGTH(RAM);
 ASSERT(SIZEOF(.data) == 0, "Startup does not copy initialized data")
}
