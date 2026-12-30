/*
    SPDX-FileCopyrightText: 2026 Matthias Nüßle <nuts@saukopf.de>
    SPDX-License-Identifier: GPL-3.0-or-later
*/

#include "sharpener_config.h"

#include <KConfigGroup>
#include <KPluginFactory>
#include <KSharedConfig>

#include <QComboBox>
#include <QDoubleSpinBox>
#include <QFormLayout>
#include <QGroupBox>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QPushButton>
#include <QSlider>
#include <QVBoxLayout>

#include <QDBusConnection>
#include <QDBusMessage>

K_PLUGIN_CLASS(SharpenerConfig)

SharpenerConfig::SharpenerConfig(QObject *parent, const KPluginMetaData &data)
    : KCModule(parent, data)
{
    setupUi();
    load();
}

void SharpenerConfig::setupUi()
{
    auto *mainLayout = new QVBoxLayout(widget());

    // Algorithm selector
    auto *formLayout = new QFormLayout;
    m_algorithmCombo = new QComboBox(widget());
    m_algorithmCombo->addItem(tr("Unsharp Mask"));
    m_algorithmCombo->addItem(tr("CAS (Contrast Adaptive Sharpening)"));
    m_algorithmCombo->addItem(tr("Convolution Kernel"));
    connect(m_algorithmCombo, &QComboBox::currentIndexChanged, this, &SharpenerConfig::onAlgorithmChanged);
    formLayout->addRow(tr("Algorithm:"), m_algorithmCombo);

    // Strength control
    auto *strengthLayout = new QHBoxLayout;
    m_strengthSlider = new QSlider(Qt::Horizontal, widget());
    m_strengthSlider->setRange(0, 200);
    m_strengthSlider->setTickInterval(10);
    m_strengthSpin = new QDoubleSpinBox(widget());
    m_strengthSpin->setRange(0.0, 2.0);
    m_strengthSpin->setSingleStep(0.05);
    m_strengthSpin->setDecimals(2);
    connect(m_strengthSlider, &QSlider::valueChanged, this, [this](int val) {
        m_strengthSpin->setValue(val / 100.0);
        markAsChanged();
    });
    connect(m_strengthSpin, &QDoubleSpinBox::valueChanged, this, [this](double val) {
        m_strengthSlider->setValue(static_cast<int>(val * 100));
        markAsChanged();
    });
    strengthLayout->addWidget(m_strengthSlider);
    strengthLayout->addWidget(m_strengthSpin);
    formLayout->addRow(tr("Strength:"), strengthLayout);

    // Radius control (only for Unsharp Mask)
    auto *radiusLayout = new QHBoxLayout;
    m_radiusSlider = new QSlider(Qt::Horizontal, widget());
    m_radiusSlider->setRange(50, 500);
    m_radiusSlider->setTickInterval(50);
    m_radiusSpin = new QDoubleSpinBox(widget());
    m_radiusSpin->setRange(0.5, 5.0);
    m_radiusSpin->setSingleStep(0.1);
    m_radiusSpin->setDecimals(1);
    connect(m_radiusSlider, &QSlider::valueChanged, this, [this](int val) {
        m_radiusSpin->setValue(val / 100.0);
        markAsChanged();
    });
    connect(m_radiusSpin, &QDoubleSpinBox::valueChanged, this, [this](double val) {
        m_radiusSlider->setValue(static_cast<int>(val * 100));
        markAsChanged();
    });
    radiusLayout->addWidget(m_radiusSlider);
    radiusLayout->addWidget(m_radiusSpin);
    formLayout->addRow(tr("Radius:"), radiusLayout);

    mainLayout->addLayout(formLayout);

    // Window classes list
    auto *classGroup = new QGroupBox(tr("Window Classes"), widget());
    auto *classLayout = new QVBoxLayout(classGroup);

    m_windowClassList = new QListWidget(classGroup);
    classLayout->addWidget(m_windowClassList);

    auto *inputLayout = new QHBoxLayout;
    m_windowClassInput = new QLineEdit(classGroup);
    m_windowClassInput->setPlaceholderText(tr("e.g. org.kde.dolphin"));
    auto *addBtn = new QPushButton(tr("Add"), classGroup);
    auto *removeBtn = new QPushButton(tr("Remove"), classGroup);
    connect(addBtn, &QPushButton::clicked, this, &SharpenerConfig::onAddWindowClass);
    connect(removeBtn, &QPushButton::clicked, this, &SharpenerConfig::onRemoveWindowClass);
    connect(m_windowClassInput, &QLineEdit::returnPressed, this, &SharpenerConfig::onAddWindowClass);
    inputLayout->addWidget(m_windowClassInput);
    inputLayout->addWidget(addBtn);
    inputLayout->addWidget(removeBtn);
    classLayout->addLayout(inputLayout);

    mainLayout->addWidget(classGroup);

    mainLayout->addStretch();
    auto *versionLabel = new QLabel(
        QStringLiteral("v" SHARPENER_VERSION), widget());
    versionLabel->setAlignment(Qt::AlignRight);
    versionLabel->setStyleSheet(QStringLiteral("color: gray; font-size: 9pt;"));
    mainLayout->addWidget(versionLabel);

    updateRadiusEnabled();
}

void SharpenerConfig::load()
{
    KCModule::load();

    KConfigGroup conf = KSharedConfig::openConfig(QStringLiteral("kwinrc"))
                            ->group(QStringLiteral("Effect-kwin4_effect_sharpener"));

    const double globalStrength = conf.readEntry("Strength", 0.5);
    const double globalRadius = conf.readEntry("Radius", 1.0);

    for (int i = 0; i < AlgorithmCount; ++i) {
        const QString suffix = algorithmSuffix(i);
        m_params[i].strength = conf.readEntry(QStringLiteral("Strength_") + suffix, globalStrength);
        m_params[i].radius = conf.readEntry(QStringLiteral("Radius_") + suffix, globalRadius);
    }

    const int algorithm = conf.readEntry("Algorithm", 0);
    m_algorithmCombo->blockSignals(true);
    m_algorithmCombo->setCurrentIndex(algorithm);
    m_algorithmCombo->blockSignals(false);
    m_previousAlgorithm = algorithm;

    m_strengthSpin->setValue(m_params[algorithm].strength);
    m_radiusSpin->setValue(m_params[algorithm].radius);

    m_windowClassList->clear();
    const QStringList classes = conf.readEntry("WindowClasses", QStringList());
    for (const QString &cls : classes) {
        if (!cls.trimmed().isEmpty()) {
            m_windowClassList->addItem(cls.trimmed());
        }
    }

    updateRadiusEnabled();
}

void SharpenerConfig::save()
{
    KConfigGroup conf = KSharedConfig::openConfig(QStringLiteral("kwinrc"))
                            ->group(QStringLiteral("Effect-kwin4_effect_sharpener"));

    const int active = m_algorithmCombo->currentIndex();
    m_params[active].strength = m_strengthSpin->value();
    m_params[active].radius = m_radiusSpin->value();

    conf.writeEntry("Algorithm", active);
    conf.writeEntry("Strength", m_params[active].strength);
    conf.writeEntry("Radius", m_params[active].radius);

    for (int i = 0; i < AlgorithmCount; ++i) {
        const QString suffix = algorithmSuffix(i);
        conf.writeEntry(QStringLiteral("Strength_") + suffix, m_params[i].strength);
        conf.writeEntry(QStringLiteral("Radius_") + suffix, m_params[i].radius);
    }

    QStringList classes;
    for (int i = 0; i < m_windowClassList->count(); ++i) {
        classes << m_windowClassList->item(i)->text();
    }
    conf.writeEntry("WindowClasses", classes);
    conf.sync();

    KCModule::save();

    QDBusMessage message = QDBusMessage::createMethodCall(
        QStringLiteral("org.kde.KWin"),
        QStringLiteral("/Effects"),
        QStringLiteral("org.kde.kwin.Effects"),
        QStringLiteral("reconfigureEffect"));
    message << QStringLiteral("kwin4_effect_sharpener");
    QDBusConnection::sessionBus().send(message);
}

void SharpenerConfig::defaults()
{
    for (int i = 0; i < AlgorithmCount; ++i) {
        m_params[i] = {0.5, 1.0};
    }

    m_algorithmCombo->blockSignals(true);
    m_algorithmCombo->setCurrentIndex(0);
    m_algorithmCombo->blockSignals(false);
    m_previousAlgorithm = 0;

    m_strengthSpin->setValue(0.5);
    m_radiusSpin->setValue(1.0);
    m_windowClassList->clear();
    updateRadiusEnabled();

    KCModule::defaults();
}

void SharpenerConfig::onAlgorithmChanged(int index)
{
    m_params[m_previousAlgorithm].strength = m_strengthSpin->value();
    m_params[m_previousAlgorithm].radius = m_radiusSpin->value();

    m_strengthSpin->setValue(m_params[index].strength);
    m_radiusSpin->setValue(m_params[index].radius);

    m_previousAlgorithm = index;
    updateRadiusEnabled();
    markAsChanged();
}

void SharpenerConfig::onAddWindowClass()
{
    const QString cls = m_windowClassInput->text().trimmed();
    if (cls.isEmpty()) {
        return;
    }

    // Avoid duplicates
    for (int i = 0; i < m_windowClassList->count(); ++i) {
        if (m_windowClassList->item(i)->text() == cls) {
            return;
        }
    }

    m_windowClassList->addItem(cls);
    m_windowClassInput->clear();
    markAsChanged();
}

void SharpenerConfig::onRemoveWindowClass()
{
    const auto selected = m_windowClassList->selectedItems();
    for (QListWidgetItem *item : selected) {
        delete item;
    }
    markAsChanged();
}

QString SharpenerConfig::algorithmSuffix(int index)
{
    switch (index) {
    case 0:
        return QStringLiteral("UnsharpMask");
    case 1:
        return QStringLiteral("CAS");
    case 2:
        return QStringLiteral("Convolution");
    default:
        return QStringLiteral("Unknown");
    }
}

void SharpenerConfig::updateRadiusEnabled()
{
    bool isUnsharp = m_algorithmCombo->currentIndex() == 0;
    m_radiusSpin->setEnabled(isUnsharp);
    m_radiusSlider->setEnabled(isUnsharp);
}

#include "sharpener_config.moc"
