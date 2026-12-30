cmake_minimum_required(VERSION 3.20)
project(kwin_sharpener VERSION 0.4.1 LANGUAGES CXX)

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
find_package(KF6Config REQUIRED)
find_package(KF6ConfigWidgets REQUIRED)
find_package(KF6CoreAddons REQUIRED)
find_package(KF6WindowSystem REQUIRED)
find_package(KF6I18n REQUIRED)
find_package(KF6GlobalAccel REQUIRED)
find_package(KWin REQUIRED)

# Effect plugin
kcoreaddons_add_plugin(kwin4_effect_sharpener
    INSTALL_NAMESPACE "kwin/effects/plugins"
    SOURCES
        src/plugin.cpp
        src/sharpener.cpp
)
target_link_libraries(kwin4_effect_sharpener PRIVATE KWin::kwin KF6::GlobalAccel KF6::I18n)

# Install shaders
install(FILES
    src/shaders/unsharp_mask.frag
    src/shaders/cas.frag
    src/shaders/convolution.frag
    DESTINATION ${KDE_INSTALL_DATADIR}/kwin/shaders/sharpener
)

# KCM config module
add_subdirectory(kcm)
