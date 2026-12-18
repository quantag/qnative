/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: a game's state (qg_play.h) drawn on a screen of 128 x 64 points, with the Flipper Zero's canvas
 * functions: lines, points, boxes and two fonts. A device that is not a Flipper gives these few functions under
 * the same names (bindings/quantgames-web/gui/canvas.h). Whole numbers only. */
#ifndef QG_DRAW_H
#define QG_DRAW_H

#include <gui/canvas.h>

#include "qg_play.h"

void qg_draw(Canvas *canvas, const qg_game *game);

#endif
