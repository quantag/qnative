/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames outside a Flipper Zero: its canvas functions on a screen in memory (gui/canvas.h). The fonts are the
 * X Window System's public domain "fixed" fonts 6x10 and 5x7 (qg_font.h), near the sizes of the Flipper's two. */
#include <gui/canvas.h>

#include "qg_font.h"

void canvas_clear(Canvas *c)
{
    for (int i = 0; i < QG_W * QG_H; i++) c->point[i] = 0;
}

void canvas_set_font(Canvas *c, Font font)
{
    c->font = font;
}

void canvas_draw_dot(Canvas *c, int x, int y)
{
    if (x >= 0 && x < QG_W && y >= 0 && y < QG_H) c->point[y * QG_W + x] = 1;
}

void canvas_draw_line(Canvas *c, int x1, int y1, int x2, int y2)
{
    int dx = x2 > x1 ? x2 - x1 : x1 - x2, dy = y2 > y1 ? y2 - y1 : y1 - y2;
    int sx = x1 < x2 ? 1 : -1, sy = y1 < y2 ? 1 : -1, err = dx - dy;
    for (;;) {
        canvas_draw_dot(c, x1, y1);
        if (x1 == x2 && y1 == y2) break;
        int e2 = 2 * err;
        if (e2 > -dy) err -= dy, x1 += sx;
        if (e2 < dx) err += dx, y1 += sy;
    }
}

void canvas_draw_box(Canvas *c, int x, int y, int w, int h)
{
    for (int j = 0; j < h; j++)
        for (int i = 0; i < w; i++) canvas_draw_dot(c, x + i, y + j);
}

static const qg_font *font_of(const Canvas *c)
{
    return c->font == FontPrimary ? &QG_FONT_6X10 : &QG_FONT_5X7;
}

int canvas_string_width(Canvas *c, const char *text)
{
    int n = 0;
    while (text[n]) n++;
    return n * font_of(c)->width;
}

void canvas_draw_str(Canvas *c, int x, int y, const char *text)
{
    const qg_font *f = font_of(c);
    for (; *text; text++, x += f->width) {
        unsigned ch = (unsigned char)*text;
        if (ch < 32 || ch > 126) ch = '?';
        const uint8_t *rows = f->rows + (ch - 32) * (unsigned)f->height;
        for (int j = 0; j < f->height; j++)
            for (int i = 0; i < f->width; i++)
                if (rows[j] & 0x80 >> i) canvas_draw_dot(c, x + i, y - f->ascent + j);
    }
}

void canvas_draw_str_aligned(Canvas *c, int x, int y, Align horizontal, Align vertical, const char *text)
{
    const qg_font *f = font_of(c);
    int w = canvas_string_width(c, text);
    if (horizontal == AlignRight) x -= w;
    else if (horizontal == AlignCenter) x -= w / 2;
    if (vertical == AlignTop) y += f->ascent;
    else if (vertical == AlignCenter) y += f->ascent / 2;
    canvas_draw_str(c, x, y, text);
}
