/*
    SPDX-FileCopyrightText: 2026 Matthias Nüßle <nuts@saukopf.de>
    SPDX-License-Identifier: GPL-3.0-or-later
*/

#include "sharpener.h"
#include <effect/effect.h>

using namespace KWin;

KWIN_EFFECT_FACTORY_SUPPORTED(SharpenerEffect, "metadata.json",
    return SharpenerEffect::supported();)

#include "plugin.moc"
