#include "color_effect.h"

#include <effect/effecthandler.h>
#include <opengl/glshadermanager.h>

#include <KConfigGroup>
#include <QFile>
#include <QStandardPaths>

namespace KWin
{

ColorEffect::ColorEffect()
{
    loadShader();
    reconfigure(ReconfigureAll);

    connect(effects, &EffectsHandler::windowAdded, this, &ColorEffect::slotWindowAdded);
    connect(effects, &EffectsHandler::windowClosed, this, &ColorEffect::slotWindowClosed);
}

ColorEffect::~ColorEffect()
{
    const auto managed = m_managed;
    for (EffectWindow *w : managed) {
        releaseWindow(w);
    }
}

bool ColorEffect::supported()
{
    return OffscreenEffect::supported();
}

bool ColorEffect::loadShader()
{
    const QString path = QStandardPaths::locate(
        QStandardPaths::GenericDataLocation,
        QStringLiteral("kwin/shaders/color_tune/color.frag"));
    if (path.isEmpty()) {
        return false;
    }
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) {
        return false;
    }
    const QByteArray src = f.readAll();
    m_shader = ShaderManager::instance()->generateCustomShader(
        ShaderTrait::MapTexture, QByteArray(), src);
    return m_shader != nullptr;
}

void ColorEffect::updateShaderUniforms()
{
    if (!m_shader) {
        return;
    }
    ShaderBinder binder(m_shader.get());
    m_shader->setUniform("colorSaturation", m_saturation);
    m_shader->setUniform("colorHue", m_hue);
}

bool ColorEffect::isActive() const
{
    return !m_managed.isEmpty();
}

void ColorEffect::reconfigure(ReconfigureFlags)
{
    KConfigGroup conf = effects->config()->group(QStringLiteral("Effect-kwin4_effect_color_tune"));
    m_saturation = static_cast<float>(conf.readEntry("Saturation", 1.0));
    m_hue = static_cast<float>(conf.readEntry("Hue", 0.0));

    effects->makeOpenGLContextCurrent();
    updateShaderUniforms();
    syncWindows();
}

void ColorEffect::syncWindows()
{
    const auto windows = effects->stackingOrder();
    struct Want {
        EffectWindow *w;
        bool want;
    };
    QList<Want> wants;
    wants.reserve(windows.size());
    for (EffectWindow *w : windows) {
        wants.append({w, shouldApply(w)});
    }
    for (const Want &item : wants) {
        EffectWindow *w = item.w;
        const bool want = item.want;
        const bool have = m_managed.contains(w);
        if (want && !have) {
            setupWindow(w);
        } else if (!want && have) {
            releaseWindow(w);
        } else if (want && have && m_shader) {
            setShader(w, m_shader.get());
            w->addRepaintFull();
        }
    }
}

void ColorEffect::prePaintWindow(RenderView *view, EffectWindow *w, WindowPrePaintData &data)
{
    const bool want = shouldApply(w);
    const bool have = m_managed.contains(w);
    if (want && !have) {
        setupWindow(w);
    } else if (!want && have) {
        releaseWindow(w);
    }
    effects->prePaintWindow(view, w, data);
}

void ColorEffect::slotWindowAdded(EffectWindow *w)
{
    if (shouldApply(w)) {
        setupWindow(w);
    }
}

void ColorEffect::slotWindowClosed(EffectWindow *w)
{
    m_managed.remove(w);
}

bool ColorEffect::shouldApply(EffectWindow *w) const
{
    if (!w || w->isDeleted() || !m_shader) {
        return false;
    }
    const bool neutral = (m_saturation == 1.0f && m_hue == 0.0f);
    return !neutral;
}

void ColorEffect::setupWindow(EffectWindow *w)
{
    if (m_managed.contains(w) || !shouldApply(w)) {
        return;
    }
    redirect(w);
    setShader(w, m_shader.get());
    m_managed.insert(w);
    w->addRepaintFull();
}

void ColorEffect::releaseWindow(EffectWindow *w)
{
    if (m_managed.remove(w)) {
        unredirect(w);
        w->addRepaintFull();
    }
}

} // namespace KWin
