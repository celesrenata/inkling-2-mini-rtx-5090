# Basalt (jesdga95/basalt, MIT) built for the Inkling 2 Mini model only, sm_120 (FP4 kernels get 120a-real from
# cmake/target_arch.cmake). Nothing here touches a GPU: the build runs in the nix sandbox, which has no /dev/nvidia*.
{ lib, stdenv, cmake, ninja, cuda, src, patches ? [ ], withTests ? false, pname ? "basalt-inkling2", extraTestBins ? [ ], traceAllocs ? false }:
stdenv.mkDerivation {
  inherit pname src patches;
  version = "0.5.7"; # CMakeLists.txt:4 at the pinned rev
  nativeBuildInputs = [ cmake ninja cuda.cuda_nvcc ];
  # libcublas: tools/vision/CMakeLists.txt links CUDA::cublas (configure error without it)
  buildInputs = [ cuda.cuda_cudart (lib.getOutput "static" cuda.cuda_cudart) cuda.libcublas ];
  cmakeFlags = [
    "-GNinja"
    "-DBASALT_MODELS=inkling2" # required by cmake/models.cmake; leaves the other models out of the build
    "-DCMAKE_CUDA_ARCHITECTURES=120"
    "-DCMAKE_BUILD_TYPE=Release"
    "-DBUILD_TESTING=${if withTests then "ON" else "OFF"}"
  ];
  # diagnostic build (patch 0046): every translation unit force-includes alloc_trace.hpp; BASALT_MEM_TRACE=1 logs each cudaMalloc
  preConfigure = lib.optionalString traceAllocs ''
    cmakeFlagsArray+=("-DCMAKE_CXX_FLAGS=-include $PWD/include/basalt/core/alloc_trace.hpp" "-DCMAKE_CUDA_FLAGS=--pre-include=$PWD/include/basalt/core/alloc_trace.hpp")
  '';
  enableParallelBuilding = true;
  # build hosts have 16 cores / 22 threads; use 12 compile jobs per derivation (the nix `cores` setting would otherwise decide)
  ninjaFlags = [ "-j12" ];
  # Only the `cpu` label: those tests need no GPU or driver (CMakeLists.txt:26-30). `gpu` tests are never run here.
  # Two `cpu` tests are excluded because the nix sandbox cannot run them, not because they fail on the code:
  #  - platform_cpu_test counts cores from /sys/devices/system/cpu/*/topology, which the sandbox does not have
  #    (probed: `ls /sys/devices/system/cpu` fails in a sandbox; p_cores = 0, src/platform/cpu.cpp:380);
  #  - model_layering runs `git ls-files` (tools/check_model_layering.py:68), and the fetched source is not a git tree.
  # platform_cpu_test's binary is installed and run outside the sandbox, and model_layering is run on a pinned git
  # checkout; both results are in docs/build-log.md.
  doCheck = withTests;
  checkPhase = ''
    runHook preCheck
    ctest -L cpu -E '^(platform_cpu_test|model_layering)$' --output-on-failure -j1
    runHook postCheck
  '';
  # basalt_ship_to_bin puts the executables in <source>/bin, and the engine finds data/ and its sibling programs
  # relative to bin/, so the output keeps that layout: $out/{bin,data,serve,tools}.
  installPhase = ''
    runHook preInstall
    mkdir -p $out
    cp -r "$NIX_BUILD_TOP/$sourceRoot/bin" $out/bin
    cp -r "$NIX_BUILD_TOP/$sourceRoot"/{data,serve,tools,requirements.txt,LICENSE} $out/
    ${lib.optionalString withTests ''
      # test executables (the GPU parity binaries are shipped, never run by the build)
      find . -maxdepth 2 -type f -executable \( -name 'inkling2_*' -o -name platform_cpu_test \) -exec cp {} $out/bin/ \;
      ${lib.concatMapStrings (n: "cp ${n} $out/bin/\n") extraTestBins}
    ''}
    runHook postInstall
  '';
  meta = {
    description = "Basalt inference engine, Inkling 2 Mini only, sm_120";
    homepage = "https://github.com/jesdga95/basalt";
    license = lib.licenses.mit;
    platforms = [ "x86_64-linux" ];
  };
}
