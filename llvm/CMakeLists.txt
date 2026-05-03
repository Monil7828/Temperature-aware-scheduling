cmake_minimum_required(VERSION 3.20)
project(ThermalMachineScheduler LANGUAGES CXX)

find_package(LLVM CONFIG REQUIRED)

add_library(thermal-machine-scheduler STATIC
  ThermalMachineScheduler.cpp
)

target_include_directories(thermal-machine-scheduler PRIVATE ${LLVM_INCLUDE_DIRS})
target_compile_features(thermal-machine-scheduler PRIVATE cxx_std_17)
target_compile_definitions(thermal-machine-scheduler PRIVATE ${LLVM_DEFINITIONS})

