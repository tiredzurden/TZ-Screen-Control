/*
    SPDX-FileCopyrightText: 2026 Matthias Nüßle <nuts@saukopf.de>
    SPDX-License-Identifier: GPL-3.0-or-later
*/

#pragma once

#include <KCModule>

class QComboBox;
class QDoubleSpinBox;
class QSlider;
class QListWidget;
class QLineEdit;

class SharpenerConfig : public KCModule
{
    Q_OBJECT

public:
    explicit SharpenerConfig(QObject *parent, const KPluginMetaData &data);

public Q_SLOTS:
    void load() override;
    void save() override;
    void defaults() override;

private Q_SLOTS:
    void onAlgorithmChanged(int index);
    void onAddWindowClass();
    void onRemoveWindowClass();

private:
    void setupUi();
    void updateRadiusEnabled();
    static QString algorithmSuffix(int index);

    struct AlgorithmParams {
        double strength = 0.5;
        double radius = 1.0;
    };
    static constexpr int AlgorithmCount = 3;
    AlgorithmParams m_params[AlgorithmCount];
    int m_previousAlgorithm = 0;

    QComboBox *m_algorithmCombo = nullptr;
    QDoubleSpinBox *m_strengthSpin = nullptr;
    QSlider *m_strengthSlider = nullptr;
    QDoubleSpinBox *m_radiusSpin = nullptr;
    QSlider *m_radiusSlider = nullptr;
    QListWidget *m_windowClassList = nullptr;
    QLineEdit *m_windowClassInput = nullptr;
};
