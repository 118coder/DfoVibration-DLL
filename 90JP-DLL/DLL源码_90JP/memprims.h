/* 自备 mem 原语(避免链接 CRT) —— 定义在 dfovibjp.c, 这里只声明 */
#ifndef VIB_MEMPRIMS_H
#define VIB_MEMPRIMS_H
#include <stddef.h>
void *memcpy(void *d, const void *s, size_t n);
void *memset(void *d, int c, size_t n);
size_t strlen(const char *s);
char *strrchr(const char *s, int c);
#endif
