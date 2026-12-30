/*
    SPDX-FileCopyrightText: 2026 Matthias Nüßle <nuts@saukopf.de>
    SPDX-License-Identifier: GPL-3.0-or-later
*/

#include "sharpener.h"

#include <effect/effecthandler.h>
#include <opengl/glshadermanager.h>

#include <KConfigGroup>
#include <KGlobalAccel>
#include <KLocalizedString>
#include <QAction>
#include <QFile>
#include <QStandardPaths>

Q_LOGGING_CATEGORY(KWIN_SHARPENER, "kwin_effect_sharpener", QtWarningMsg)

namespace KWin
{

SharpenerEffect::SharpenerEffect()
{
    loadShaders();
    reconfigure(ReconfigureAll);

    connect(effects, &EffectsHandler::windowAdded, this, &SharpenerEffect::slotWindowAdded);
    connect(effects, &EffectsHandler::windowClosed, this, &SharpenerEffect::slotWindowClosed);

    auto *toggleAction = new QAction(this);
    toggleAction->setObjectName(QStringLiteral("SharpenerToggleWindow"));
    toggleAction->setText(i18n("Toggle Window Sharpening"));
    KGlobalAccel::self()->setDefaultShortcut(toggleAction, {Qt::META | Qt::SHIFT | Qt::Key_S});
    KGlobalAccel::self()->setShortcut(toggleAction, {Qt::META | Qt::SHIFT | Qt::Key_S});
    connect(toggleAction, &QAction::triggered, this, &SharpenerEffect::toggleActiveWindow);
}

SharpenerEffect::~SharpenerEffect()
{
    const auto managed = m_managedWindows;
    for (EffectWindow *w : managed) {
        releaseWindow(w);
    }
}

bool SharpenerEffect::supported()
{
    return OffscreenEffect::supported();
}

void SharpenerEffect::reconfigure(ReconfigureFlags)
{
    KConfigGroup conf = effects->config()->group(QStringLiteral("Effect-kwin4_effect_sharpener"));

    m_algorithm = static_cast<Algorithm>(conf.readEntry("Algorithm", 0));
    m_strength = static_cast<float>(conf.readEntry("Strength", 0.5));
    m_radius = static_cast<float>(conf.readEntry("Radius", 1.0));
    m_windowClasses = conf.readEntry("WindowClasses", QStringList());

    effects->makeOpenGLContextCurrent();
    updateShaderUniforms();

    // Re-evaluate all windows
    const auto windows = effects->stackingOrder();
    for (EffectWindow *w : windows) {
        bool want = shouldSharpen(w);
        bool have = m_managedWindows.contains(w);
        if (want && !have) {
            setupWindow(w);
        } else if (!want && have) {
            releaseWindow(w);
        } else if (want && have) {
            // Update shader for algorithm change
            GLShader *shader = currentShader();
            if (shader) {
                setShader(w, shader);
                w->addRepaintFull();
            }
        }
    }
}

void SharpenerEffect::prePaintWindow(RenderView *view, EffectWindow *w, WindowPrePaintData &data)
{
    bool want = shouldSharpen(w);
    bool have = m_managedWindows.contains(w);

    if (want && !have) {
        setupWindow(w);
    } else if (!want && have) {
        releaseWindow(w);
    }

    effects->prePaintWindow(view, w, data);
}

bool SharpenerEffect::isActive() const
{
    return !m_managedWindows.isEmpty();
}

void SharpenerEffect::slotWindowAdded(EffectWindow *w)
{
    if (shouldSharpen(w)) {
        setupWindow(w);
    }
}

void SharpenerEffect::slotWindowClosed(EffectWindow *w)
{
    // OffscreenEffect handles unredirect on delete, but clean up our tracking
    m_managedWindows.remove(w);
    m_toggledWindows.remove(w);
}

static QString shaderFilePath(const QString &name)
{
    return QStandardPaths::locate(QStandardPaths::GenericDataLocation,
                                  QStringLiteral("kwin/shaders/sharpener/") + name);
}

static QByteArray readShaderFile(const QString &name)
{
    const QString path = shaderFilePath(name);
    if (path.isEmpty()) {
        qCWarning(KWIN_SHARPENER) << "Shader file not found:" << name;
        return {};
    }
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) {
        qCWarning(KWIN_SHARPENER) << "Failed to open shader:" << path;
        return {};
    }
    return f.readAll();
}

bool SharpenerEffect::loadShaders()
{
    const QByteArray unsharpSrc = readShaderFile(QStringLiteral("unsharp_mask.frag"));
    const QByteArray casSrc = readShaderFile(QStringLiteral("cas.frag"));
    const QByteArray convSrc = readShaderFile(QStringLiteral("convolution.frag"));

    if (unsharpSrc.isEmpty() || casSrc.isEmpty() || convSrc.isEmpty()) {
        qCWarning(KWIN_SHARPENER) << "One or more shader files could not be read";
        return false;
    }

    m_shaderUnsharpMask = ShaderManager::instance()->generateCustomShader(
        ShaderTrait::MapTexture, QByteArray(), unsharpSrc);
    m_shaderCAS = ShaderManager::instance()->generateCustomShader(
        ShaderTrait::MapTexture, QByteArray(), casSrc);
    m_shaderConvolution = ShaderManager::instance()->generateCustomShader(
        ShaderTrait::MapTexture, QByteArray(), convSrc);

    if (!m_shaderUnsharpMask || !m_shaderUnsharpMask) {
        qCWarning(KWIN_SHARPENER) << "Unsharp mask shader failed to compile";
        return false;
    }
    if (!m_shaderCAS || !m_shaderCAS) {
        qCWarning(KWIN_SHARPENER) << "CAS shader failed to compile";
        return false;
    }
    if (!m_shaderConvolution || !m_shaderConvolution) {
        qCWarning(KWIN_SHARPENER) << "Convolution shader failed to compile";
        return false;
    }

    return true;
}

void SharpenerEffect::updateShaderUniforms()
{
    auto setUniforms = [this](GLShader *shader) {
        if (!shader || !shader) {
            return;
        }
        ShaderBinder binder(shader);
        shader->setUniform("sharpStrength", m_strength);
        shader->setUniform("sharpRadius", m_radius);
    };

    setUniforms(m_shaderUnsharpMask.get());
    setUniforms(m_shaderCAS.get());
    setUniforms(m_shaderConvolution.get());
}


void SharpenerEffect::toggleActiveWindow()
{
    EffectWindow *w = effects->activeWindow();
    if (!w || w->isDesktop() || w->isDock()) {
        return;
    }

    if (m_toggledWindows.contains(w)) {
        m_toggledWindows.remove(w);
    } else {
        m_toggledWindows.insert(w);
    }

    // Re-evaluate this window
    bool want = shouldSharpen(w);
    bool have = m_managedWindows.contains(w);
    if (want && !have) {
        setupWindow(w);
    } else if (!want && have) {
        releaseWindow(w);
    }
}

bool SharpenerEffect::shouldSharpen(EffectWindow *w) const
{
    if (!w || w->isDesktop() || w->isDock() || w->isDeleted()) {
        return false;
    }

    bool matched = false;

    if (!matched && m_windowClasses.isEmpty()) {
        // Lista vacía = aplicar el filtro de nitidez a todas las ventanas normales.
        matched = true;
    }

    if (!matched) {
        const QString wclass = w->windowClass();
        for (const QString &cls : m_windowClasses) {
            if (wclass.contains(cls, Qt::CaseInsensitive)) {
                matched = true;
                break;
            }
        }
    }

    // Toggle flips the whitelist/atom result
    if (m_toggledWindows.contains(w)) {
        matched = !matched;
    }

    return matched;
}

GLShader *SharpenerEffect::currentShader() const
{
    switch (m_algorithm) {
    case UnsharpMask:
        return m_shaderUnsharpMask.get();
    case CAS:
        return m_shaderCAS.get();
    case Convolution:
        return m_shaderConvolution.get();
    }
    return m_shaderUnsharpMask.get();
}

void SharpenerEffect::setupWindow(EffectWindow *w)
{
    if (m_managedWindows.contains(w)) {
        return;
    }

    GLShader *shader = currentShader();
    if (!shader || !shader) {
        return;
    }

    redirect(w);
    setShader(w, shader);
    m_managedWindows.insert(w);
    w->addRepaintFull();
}

void SharpenerEffect::releaseWindow(EffectWindow *w)
{
    if (m_managedWindows.remove(w)) {
        unredirect(w);
        w->addRepaintFull();
    }
}

} // namespace KWin
