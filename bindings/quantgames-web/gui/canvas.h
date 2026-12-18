/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames outside a Flipper Zero: the few canvas functions of the Flipper that qg_draw.c calls, under the same
 * names, drawing into a screen of 128 x 64 points kept in memory (qg_canvas.c). */
#ifndef QG_GUI_CANVAS_H
#define QG_GUI_CANVAS_H

#include <stdint.h>

#define QG_W 128
#define QG_H 64

typedef struct Canvas {
    uint8_t point[QG_W * QG_H]; /* 1: lit */
    int font;
} Canvas;

typedef enum { FontPrimary, FontSecondary } Font;
typedef enum { AlignLeft, AlignRight, AlignTop, AlignBottom, AlignCenter } Align;

void canvas_clear(Canvas *canvas);
void canvas_set_font(Canvas *canvas, Font font);
void canvas_draw_dot(Canvas *canvas, int x, int y);
void canvas_draw_line(Canvas *canvas, int x1, int y1, int x2, int y2);
void canvas_draw_box(Canvas *canvas, int x, int y, int w, int h);
void canvas_draw_str(Canvas *canvas, int x, int y, const char *text); /* y: the baseline */
void canvas_draw_str_aligned(Canvas *canvas, int x, int y, Align horizontal, Align vertical, const char *text);
int canvas_string_width(Canvas *canvas, const char *text);

#endif
