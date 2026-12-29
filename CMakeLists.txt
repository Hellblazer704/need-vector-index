cmake_minimum_required(VERSION 3.18)
project(need_vector_index LANGUAGES CXX)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
find_package(pybind11 CONFIG REQUIRED)
find_package(Threads REQUIRED)

pybind11_add_module(_native
  cpp/bindings.cpp cpp/dispatch.cpp cpp/scan.cpp cpp/hnsw.cpp cpp/kernels_scalar.cpp)
target_include_directories(_native SYSTEM PRIVATE third_party/hnswlib)
target_link_libraries(_native PRIVATE Threads::Threads)

if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|AMD64|amd64)$")
  target_compile_definitions(_native PRIVATE NVI_X86)
  target_sources(_native PRIVATE
    cpp/kernels_avx2.cpp cpp/kernels_avxvnni.cpp cpp/kernels_avx512.cpp cpp/kernels_avx512vnni.cpp)
  if(MSVC)
    set(f_avx2 /arch:AVX2)
    set(f_avxvnni /arch:AVX2)
    set(f_avx512 /arch:AVX512)
    set(f_avx512vnni /arch:AVX512)
  else()
    set(f_avx2 -mavx2 -mfma -mpopcnt)
    set(f_avxvnni ${f_avx2} -mavxvnni)
    set(f_avx512 ${f_avx2} -mavx512f -mavx512bw -mavx512dq -mavx512vl)
    set(f_avx512vnni ${f_avx512} -mavx512vnni -mavx512vpopcntdq)
    if(MINGW)
      # GCC does not keep 32/64-byte stack alignment on Win64 (GCC bug 54412), so aligned spills can
      # crash. Have the assembler emit unaligned moves instead.
      foreach(level avx2 avxvnni avx512 avx512vnni)
        list(APPEND f_${level} -Wa,-muse-unaligned-vector-move)
      endforeach()
    endif()
  endif()
  foreach(level avx2 avxvnni avx512 avx512vnni)
    set_source_files_properties(cpp/kernels_${level}.cpp PROPERTIES COMPILE_OPTIONS "${f_${level}}")
  endforeach()
endif()

if(MSVC)
  target_compile_options(_native PRIVATE /W4)
else()
  target_compile_options(_native PRIVATE -Wall -Wextra)
endif()
if(MINGW)
  target_link_options(_native PRIVATE -static)  # no dependency on MinGW runtime DLLs
endif()

install(TARGETS _native LIBRARY DESTINATION need_vector_index)
