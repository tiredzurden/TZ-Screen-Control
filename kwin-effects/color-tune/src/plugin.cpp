#include "color_effect.h"
#include <effect/effect.h>

using namespace KWin;

KWIN_EFFECT_FACTORY_SUPPORTED(ColorEffect, "metadata.json",
    return ColorEffect::supported();)

#include "plugin.moc"
