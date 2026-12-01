{
  description = "Viper: isolated CUDA 13.3 toolchain for SM120 experiments";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; config = { allowUnfree = true; nvidia.acceptLicense = true; }; };
      c = pkgs.cudaPackages_13_3;
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = [ c.cuda_nvcc c.cuda_cudart c.cuda_cuobjdump c.cuda_nvdisasm c.cuda_cccl pkgs.gcc14 pkgs.python3 ];
        CUDA_HOME = pkgs.symlinkJoin { name = "viper-cuda"; paths = [ c.cuda_nvcc c.cuda_cudart c.cuda_cuobjdump c.cuda_nvdisasm c.cuda_cccl ]; };
      };
    };
}
