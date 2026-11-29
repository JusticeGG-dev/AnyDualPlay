# SPDX-License-Identifier: Apache-2.0
include(CMakeFindDependencyMacro)
find_dependency(Qt6 6.2 COMPONENTS Core Network Gui)
find_dependency(SDL2 2.0.14)
include("${CMAKE_CURRENT_LIST_DIR}/AnyDualPlayClientTargets.cmake")
