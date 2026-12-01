import sys
root = sys.argv[1]


def sub(p, old, new):
    p = f"{root}/{p}"
    s = open(p).read()
    assert s.count(old) == 1, (p, old)
    open(p, "w").write(s.replace(old, new))


sub("esnixi/inkling2-engine.nix", '"nvfp4f6-6x256k-af6" ];', '"nvfp4f6-6x256k-af6" "nvfp4f6-6x256k-af6-dkv4" ];')
sub("esnixi/inkling2-engine.nix", 'types.enum [ "off" "spec" "dkv" ];', 'types.enum [ "off" "spec" "dkv" "dkv4" ];')
sub("esnixi/vllm-proxy.nix", 'my.engines.inkling2Native.profile = "nvfp4f6-6x256k-af6";', 'my.engines.inkling2Native.profile = "nvfp4f6-6x256k-af6-dkv4";')
sub("esnixi/vllm-proxy.nix", 'my.engines.inkling2Native.ratfire = "dkv";', 'my.engines.inkling2Native.ratfire = "dkv4";')
sub("flake.nix", "?ref=ratfire2&rev=cdee1aec2142a85bafbab3946d06f1c45262bfc2", "?ref=ratfire3&rev=e5b66670623c513dd8cfa9d27bf16d64267365d0")
print("ok")
