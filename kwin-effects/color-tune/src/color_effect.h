#pragma once

#include <effect/offscreeneffect.h>
#include <opengl/glshader.h>

#include <QSet>
#include <memory>

namespace KWin
{

class ColorEffect : public OffscreenEffect
{
    Q_OBJECT

public:
    ColorEffect();
    ~ColorEffect() override;

    static bool supported();

    void reconfigure(ReconfigureFlags flags) override;
    void prePaintWindow(RenderView *view, EffectWindow *w, WindowPrePaintData &data) override;
    bool isActive() const override;

private Q_SLOTS:
    void slotWindowAdded(EffectWindow *w);
    void slotWindowClosed(EffectWindow *w);

private:
    bool loadShader();
    void updateShaderUniforms();
    bool shouldApply(EffectWindow *w) const;
    void setupWindow(EffectWindow *w);
    void releaseWindow(EffectWindow *w);
    void syncWindows();

    std::unique_ptr<GLShader> m_shader;
    float m_saturation = 1.0f;
    float m_hue = 0.0f;
    QSet<EffectWindow *> m_managed;
};

} // namespace KWin
