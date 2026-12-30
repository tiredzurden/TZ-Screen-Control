/*
    SPDX-FileCopyrightText: 2026 Matthias Nüßle <nuts@saukopf.de>
    SPDX-License-Identifier: GPL-3.0-or-later
*/

#pragma once

#include <config-kwin.h>
#include <effect/offscreeneffect.h>
#include <opengl/glshader.h>

#include <QSet>
#include <QStringList>
#include <memory>


namespace KWin
{

class SharpenerEffect : public OffscreenEffect
{
    Q_OBJECT

public:
    enum Algorithm {
        UnsharpMask = 0,
        CAS,
        Convolution
    };

    SharpenerEffect();
    ~SharpenerEffect() override;

    static bool supported();

    void reconfigure(ReconfigureFlags flags) override;
    void prePaintWindow(RenderView *view, EffectWindow *w, WindowPrePaintData &data) override;
    bool isActive() const override;

private Q_SLOTS:
    void slotWindowAdded(EffectWindow *w);
    void slotWindowClosed(EffectWindow *w);
    void toggleActiveWindow();

private:
    bool loadShaders();
    void updateShaderUniforms();
    bool shouldSharpen(EffectWindow *w) const;
    GLShader *currentShader() const;
    void setupWindow(EffectWindow *w);
    void releaseWindow(EffectWindow *w);

    std::unique_ptr<GLShader> m_shaderUnsharpMask;
    std::unique_ptr<GLShader> m_shaderCAS;
    std::unique_ptr<GLShader> m_shaderConvolution;

    Algorithm m_algorithm = UnsharpMask;
    float m_strength = 0.5f;
    float m_radius = 1.0f;
    QStringList m_windowClasses;

    QSet<EffectWindow *> m_managedWindows;
    QSet<EffectWindow *> m_toggledWindows;

};

} // namespace KWin
