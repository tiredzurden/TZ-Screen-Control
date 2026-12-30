cmake_minimum_required(VERSION 3.20)
project(kwin_color_tune VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ECM 6.0.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

if(NOT CMAKE_LIBRARY_OUTPUT_DIRECTORY)
    set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib")
endif()

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets DBus)
set(QT_DEFAULT_MAJOR_VERSION 6)
find_package(KF6CoreAddons REQUIRED)
find_package(KWin REQUIRED)

kcoreaddons_add_plugin(kwin4_effect_color_tune
    INSTALL_NAMESPACE "kwin/effects/plugins"
    SOURCES
        src/plugin.cpp
        src/color_effect.cpp
)
target_link_libraries(kwin4_effect_color_tune PRIVATE KWin::kwin)

install(FILES
    src/shaders/color.frag
    DESTINATION ${KDE_INSTALL_DATADIR}/kwin/shaders/color_tune
)
