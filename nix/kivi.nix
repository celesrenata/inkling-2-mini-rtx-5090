# kivi block: patches 0012 .. 0022 on patches/0001..0006, 0010, 0011 (--kv kivi5: per-channel 5-bit keys in sealed 128-token groups, NVFP4 values).
# patchPick ignores names that have no file yet, so the attrs grow as the patches land. Not run on a GPU.
{ lib, mk, patchPick }:
let
  base = [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" "0011" ];
  kivi = patchPick (base ++ [ "0012" "0013" "0014" "0015" "0016" "0017" "0018" "0019" "0020" "0021" "0022" "0023" "0024" "0025" "0026" "0027" "0028" "0029" ]);
  # the frozen canary candidate: the whole series plus FP8 prompt attention (0201 rebased on 0027; BASALT_PROMPT_ATTN=fp8 selects it,
  # unset or f16 runs the f16 prompt kernel)
  candidate = patchPick (base ++ [ "0012" "0013" "0014" "0015" "0016" "0017" "0018" "0019" "0020" "0021" "0022" "0023" "0024" "0025" "0026" "0027" "0028" "0029" "0201" ]);
  # RATFIRE experimental: the candidate plus 0030 (BASALT_CKPT_STRIDE) and 0031 (BASALT_CKPT_MSG); production stays on `candidate`
  ratfire = patchPick (base ++ [ "0012" "0013" "0014" "0015" "0016" "0017" "0018" "0019" "0020" "0021" "0022" "0023" "0024" "0025" "0026" "0027" "0028" "0029" "0201" "0030" "0031" "0032" ]);
  # RATFIRE experimental: ratfire plus patches-fuse 0201/0202 rebased (0033/0034, BASALT_INK_FUSE bits 1 and 2)
  ratfireFuse = ratfire ++ patchPick [ "0033" "0034" ];
  # RATFIRE experimental: ratfire plus 0035 (BASALT_XT_PERSIST)
  ratfireXt = ratfire ++ patchPick [ "0035" ];
  # RATFIRE experimental: ratfire plus 0036 (BASALT_XT_L2PF)
  ratfireL2pf = ratfire ++ patchPick [ "0036" ];
  # RATFIRE experimental: ratfire plus 0036 and 0037 (BASALT_XT_L2PF, BASALT_XT_U)
  ratfireXu = ratfire ++ patchPick [ "0036" "0037" ];
  ratfireXu6 = ratfire ++ patchPick [ "0036" "0037" "0038" ];
  ratfireTrace = ratfire ++ patchPick [ "0036" "0037" "0039" ];
  ratfireMx = ratfire ++ patchPick [ "0036" "0037" "0040" ];
  ratfireSpec = ratfire ++ patchPick [ "0036" "0037" "0039" "0041" ];
  # RATFIRE II: ratfireSpec plus the GSQ-RCO loader and IQ/Q2_0 expert kernels rebased on it (patches-ratfire-iq)
  # RATFIRE II: ratfireSpec plus 0042 (BASALT_DSPARK_KV=int8: int8 drafter full-attention cache under NVFP4 main KV)
  ratfireDkv = ratfireSpec ++ patchPick [ "0042" ];
  # RATFIRE Scurry: ratfireDkv plus 0043 (BASALT_DSPARK_KV=nvfp4: NVFP4 f6 drafter full-attention cache) and 0044
  # (BASALT_DSPARK_W=f6: the drafter's block products rounded to NVFP4 with f6 scales); both off unless their variable is set
  ratfireDkv4 = ratfireDkv ++ patchPick [ "0043" "0044" ];
  ratfireDkv4T = ratfireDkv4 ++ patchPick [ "0045" ];   # + the NVFP4 parity tests (test-only sources)
  ratfireMem = ratfireDkv4 ++ patchPick [ "0046" "0047" ];   # RATFIRE Stampede: + the cudaMalloc trace (diagnostic build only)
  ratfirePool = ratfireDkv4 ++ patchPick [ "0048" "0049" "0050" "0051" "0052" "0053" "0054" "0057" ];   # RATFIRE Stampede: KV pool re-sized after the load
  ratfireXtt = ratfirePool ++ patchPick [ "0055" "0056" ];
  ratfireViper = ratfireXtt ++ patchPick [ "0058" "0059" "0060" "0061" "0062" "0063" "0064" "0065" "0066" "0067" "0068" "0069" "0070" "0071" ];   # RATFIRE Viper: measurement probes (BASALT_ATTN_D_PROBE), never deployed   # RATFIRE Stampede P5: tiled NVFP4 expert layout (BASALT_XT_TILED=1)
  ratfireIq = ratfireSpec ++ [ ../patches-ratfire-iq/0301-ratfire-iq-ultra-loader-rebased-on-ratfire.patch ../patches-ratfire-iq/0302-ratfire-iq-expert-kernels-rebased-on-ratfire.patch ];
in
{
  basalt-ratfire-xu6 = mk { patches = ratfireXu6; pname = "basalt-inkling2-ratfire-xu6"; };
  basalt-ratfire-xu6-tests = mk { patches = ratfireXu6; withTests = true; pname = "basalt-inkling2-ratfire-xu6-tests"; };
  basalt-ratfire-trace = mk { patches = ratfireTrace; pname = "basalt-inkling2-ratfire-trace"; };
  basalt-ratfire-mx = mk { patches = ratfireMx; pname = "basalt-inkling2-ratfire-mx"; };
  basalt-ratfire-mx-tests = mk { patches = ratfireMx; withTests = true; pname = "basalt-inkling2-ratfire-mx-tests"; };
  basalt-ratfire-dkv = mk { patches = ratfireDkv; pname = "basalt-inkling2-ratfire-dkv"; };
  basalt-ratfire-dkv4 = mk { patches = ratfireDkv4; pname = "basalt-inkling2-ratfire-dkv4"; };
  basalt-ratfire-dkv4-tests = mk { patches = ratfireDkv4T; withTests = true; pname = "basalt-inkling2-ratfire-dkv4-tests"; extraTestBins = [ "gqa_window_parity" ]; };
  basalt-ratfire-memtrace = mk { patches = ratfireMem; pname = "basalt-inkling2-ratfire-memtrace"; traceAllocs = true; };
  basalt-ratfire-pool = mk { patches = ratfirePool; pname = "basalt-inkling2-ratfire-pool"; };
  basalt-ratfire-xtt = mk { patches = ratfireXtt; pname = "basalt-inkling2-ratfire-xtt"; };
  basalt-ratfire-viper = mk { patches = ratfireViper; pname = "basalt-inkling2-ratfire-viper"; };
  basalt-ratfire-viper-tests = mk { patches = ratfireViper; withTests = true; pname = "basalt-inkling2-ratfire-viper-tests"; };
  basalt-ratfire-xtt-tests = mk { patches = ratfireXtt; withTests = true; pname = "basalt-inkling2-ratfire-xtt-tests"; };
  basalt-ratfire-iq = mk { patches = ratfireIq; pname = "basalt-inkling2-ratfire-iq"; };
  basalt-ratfire-iq-tests = mk { patches = ratfireIq; withTests = true; pname = "basalt-inkling2-ratfire-iq-tests"; };
  basalt-ratfire-spec = mk { patches = ratfireSpec; pname = "basalt-inkling2-ratfire-spec"; };
  basalt-ratfire-xu = mk { patches = ratfireXu; pname = "basalt-inkling2-ratfire-xu"; };
  basalt-ratfire-xu-tests = mk { patches = ratfireXu; withTests = true; pname = "basalt-inkling2-ratfire-xu-tests"; };
  basalt-ratfire-l2pf = mk { patches = ratfireL2pf; pname = "basalt-inkling2-ratfire-l2pf"; };
  basalt-ratfire-l2pf-tests = mk { patches = ratfireL2pf; withTests = true; pname = "basalt-inkling2-ratfire-l2pf-tests"; };
  basalt-ratfire-xt = mk { patches = ratfireXt; pname = "basalt-inkling2-ratfire-xt"; };
  basalt-ratfire-xt-tests = mk { patches = ratfireXt; withTests = true; pname = "basalt-inkling2-ratfire-xt-tests"; };
  basalt-ratfire-fuse = mk { patches = ratfireFuse; pname = "basalt-inkling2-ratfire-fuse"; };
  basalt-ratfire-fuse-tests = mk { patches = ratfireFuse; withTests = true; pname = "basalt-inkling2-ratfire-fuse-tests"; };
  basalt-ratfire = mk { patches = ratfire; pname = "basalt-inkling2-ratfire"; };
  basalt-candidate = mk { patches = candidate; pname = "basalt-inkling2-candidate"; };
  basalt-candidate-tests = mk { patches = candidate; withTests = true; pname = "basalt-inkling2-candidate-tests"; };
  basalt-kivi = mk { patches = kivi; pname = "basalt-inkling2-kivi"; };
  basalt-kivi-tests = mk { patches = kivi; withTests = true; pname = "basalt-inkling2-kivi-tests"; };
}
