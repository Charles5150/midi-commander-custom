/*
 * The firmware is plain C with no static constructors: the only entry the
 * C runtime put in .init_array was crtbegin's frame_dummy, which does
 * nothing here. The CMSIS startup still calls __libc_init_array before main;
 * this empty one stands in for newlib's, and the image is linked without the
 * start files (-nostartfiles in platformio.ini), which brought it in.
 * Reset_Handler still copies .data and clears .bss.
 */
void __libc_init_array(void);

void __libc_init_array(void)
{
}
