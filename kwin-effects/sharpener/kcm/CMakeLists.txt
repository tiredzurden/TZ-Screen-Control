find_package(KF6KCMUtils REQUIRED)

kcoreaddons_add_plugin(kwin_sharpener_config
    INSTALL_NAMESPACE "kwin/effects/configs"
    SOURCES
        sharpener_config.cpp
)

target_link_libraries(kwin_sharpener_config PRIVATE
    Qt6::Core
    Qt6::DBus
    Qt6::Widgets
    KF6::ConfigWidgets
    KF6::KCMUtils
    KF6::CoreAddons
    KF6::I18n
    KWin::kwin
)

target_compile_definitions(kwin_sharpener_config PRIVATE
    SHARPENER_VERSION="${PROJECT_VERSION}"
)
