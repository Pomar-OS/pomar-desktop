cmake_minimum_required(VERSION 3.16)
project(kcm_macbook_aparencia)
find_package(ECM 5.100 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)
find_package(Qt5 REQUIRED COMPONENTS Core Quick)
find_package(KF5 REQUIRED COMPONENTS Declarative CoreAddons)
kcoreaddons_add_plugin(kcm_macbook_aparencia SOURCES aparencia.cpp INSTALL_NAMESPACE "plasma/kcms/systemsettings")
target_link_libraries(kcm_macbook_aparencia Qt5::Core Qt5::Quick KF5::QuickAddons KF5::CoreAddons)
kpackage_install_package(package kcm_macbook_aparencia kcms)

# "Mesa e Dock"
kcoreaddons_add_plugin(kcm_macbook_dock SOURCES dock.cpp INSTALL_NAMESPACE "plasma/kcms/systemsettings")
target_link_libraries(kcm_macbook_dock Qt5::Core Qt5::Quick KF5::QuickAddons KF5::CoreAddons)
kpackage_install_package(package-dock kcm_macbook_dock kcms)

# "Plano de Fundo"
kcoreaddons_add_plugin(kcm_macbook_fundo SOURCES fundo.cpp INSTALL_NAMESPACE "plasma/kcms/systemsettings")
target_link_libraries(kcm_macbook_fundo Qt5::Core Qt5::Quick KF5::QuickAddons KF5::CoreAddons)
kpackage_install_package(package-fundo kcm_macbook_fundo kcms)
