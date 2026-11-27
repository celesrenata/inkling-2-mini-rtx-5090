# Model contract: Inkling 2 Mini

Constants the engine must honor. Each row carries one tag:

- **verified-from-source**: read in the cited file. "Basalt" means the clone at `6035661ec669231b1c94ff07544a9fe76282972c`. "HF" means `thinkingmachines/Inkling-2-Mini` `config.json` at sha `c9d028302cd0f035fdf8e7e91f089a4ce94d2195` (`text_config` unless noted). "derived" means arithmetic on verified values, redone by the reader.
- **unverified**: not read, not cross-checked, or only partly read.

Nothing was run. Basalt line numbers are from the clone. Basalt paths are repo-relative. `K` = `include/basalt/models/inkling2/kernels.hpp`, `P` = `src/models/inkling2/pack.cpp`. Bare names such as `walk.cpp`, `caches.hpp`, `dspark.cpp` and `model.cpp` live in `src/models/inkling2/`; `attn.cu` and `experts.cu` live in `src/models/inkling2/kernels/`. `K` and `dspark_kernels.hpp` live in `include/basalt/models/inkling2/`.

## 1. Structure

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Weight layers | 24 | HF `num_hidden_layers`; Basalt reads `inkling2.block_count` (`P:56`) | verified-from-source |
| Loop core | layers 6 to 18 (12 layers), 3 passes | HF `loop_config` core_start 6, core_end 18, num_passes 3; Basalt `P:79-81` | verified-from-source |
| Layer visits per token | 48 = 6 prelude + 12 core x 3 + 6 coda | `loop_visits` `P:29-36`; HF README line 83 (card); recomputed from config | verified-from-source (derived) |
| Walk shape Basalt accepts | prelude 1 block, loop 2 blocks, coda 1 block, passes >= 1 | `src/models/inkling2/walk.cpp:81-85` | verified-from-source |
| Attention-residual block size | 6 layers | HF `n_layers_per_attn_res_block` 6; Basalt `P:71`, boundary rule `src/models/inkling2/pack.hpp:33`, loop start/end must be multiples (`P:93-94`) | verified-from-source |
| Max states in one residual mix | 6 | `K:27` (`kMaxMix`), error at `walk.cpp:118` | verified-from-source. That the real 48-visit geometry fits was not run (`walk_test.cpp` not run) |
| `is_varloop` | false | HF `loop_config`; Basalt converter `tools/convert/checkpoint_inkling2.py:330` checks it | verified-from-source for the HF value. Unverified that Basalt refuses `true`: only the condition line was seen |
| Cache slots | 48: slot = layer for first pass and non-loop layers (24), plus 12 x 2 extra core passes (24) | `P:31-33`; vLLM recipe also says 48 KV + 48 conv caches | verified-from-source. KV is per visit, not per layer |

## 2. Attention

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Full-attention layers | ids 5, 11, 17, 23 (4 layers) | complement of HF `local_layer_ids` (20 ids), computed; Basalt `sliding_window_pattern` `P:63`, converter `:647` | verified-from-source (derived) |
| Full-attention visits | 8 = L5 x1 + L11 x3 + L17 x3 + L23 x1, with L11 and L17 in the loop core | derived from the two rows above | verified-from-source (derived) |
| Sliding-window visits | 40 = 5 prelude + 10 core x 3 + 5 coda | derived from `local_layer_ids` and loop config | verified-from-source (derived) |
| Sliding window | 1024 | HF `sliding_window_size`; Basalt `P:62`, must equal extent (`P:92`) | verified-from-source |
| Query heads | 24 | HF `num_attention_heads`; `K:19`; `P:91` | verified-from-source |
| KV heads | 8 | HF `num_key_value_heads` and `swa_num_key_value_heads`; `K:20` | verified-from-source |
| GQA group | 3 | `src/models/inkling2/kernels/attn.cu:36` | verified-from-source |
| Head dim | 128 | HF `head_dim`, `swa_head_dim`; `K:21` | verified-from-source |
| Query width | 3072 = 24 x 128 | `src/models/inkling2/model.cpp:81,954` | verified-from-source |
| Relative-bias state per head `d_rel` | 16 | HF `d_rel`; `K:24` | verified-from-source |
| Relative extent | 1024 | HF `rel_extent`; `K:25` | verified-from-source |
| Relative-bias table | 16 x 1024 floats per layer; `attn_rel.weight` 384 rows | `src/models/inkling2/model.cpp:81,359` | verified-from-source |
| Output gate rows / sink rows | 3072 gate rows, 24 sink values (one per head) | `src/models/inkling2/model.cpp:81-82`, `K:37` | verified-from-source in Basalt. Not in HF config, and not checked against `model.safetensors.index.json` (unverified there) |
| Fused projection rows | q 6552 = 3072 + 384 + 3072 + 24; kv 1056 = 1024 + 32; total 8664 | `K:37-39` | verified-from-source (arithmetic by the reader) |
| Score form | `scale*q.k` plus a per-query relative bias (16-term dot, distance < 1024), per-head sink in the softmax denominator | `attn.cu:1067-1115` | verified-from-source. Softmax/PV body (`attn.cu` ~560-780) not read |
| Position encoding of main model | relative bias, no RoPE | HF has no `rope_theta` for the text model; no rope key in Basalt geometry (`src/models/inkling2/pack.hpp:20-34`) | unverified (kernels not read for this) |
| QK L2 clip / relative clip | 22.627416997969522 / 8.0 | HF `qk_l2_clip_threshold`, `rel_l2_clip_threshold`; `P:66-67` | verified-from-source |
| Log attention scaling | n_floor 8192, alpha 0.1 | HF `log_scaling_n_floor`, `log_scaling_alpha`; `P:68-69` | verified-from-source |
| Value norm without gamma; `q_bias`, `o_bias` false | `use_value_norm_no_gamma` true, `q_bias` false, `o_bias` false | HF only | unverified in Basalt (not read) |
| Attention-residual query inputs | layer 0 none, full layers [3][E], local layers [1][E] | `src/models/inkling2/model.hpp:45`, `src/models/inkling2/model.cpp:365` | verified-from-source |

## 3. Attention residual mixing, loop controllers, short convolutions

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Attention residual mixing | learned mix over finished block states plus the partial block; block size 6; at most 6 states | `P:71`, `K:27`, `walk.cpp:118` | verified-from-source |
| Loop controllers | 4 streams (q, k, v, ffn) per core layer | `src/models/inkling2/model.hpp:32` (`kStreams`), `src/models/inkling2/model.cpp:77`, `K:32` | verified-from-source in Basalt. HF config does not list the streams, and the HF modeling code was not read (unverified there) |
| Controller weights | per stream per core layer: down BF16 [rank][2E], gain [E][rank], forget [E][rank]; plus `loop_msg_query` [4][E] | `src/models/inkling2/model.hpp:59-61`, `src/models/inkling2/model.cpp:374-390` | verified-from-source |
| Gate rank | 64 | HF `gate_rank`; `P:82,94` | verified-from-source |
| Short-conv taps | 4 | HF `sconv_kernel_size`; `K:26` | verified-from-source |
| Short convs per layer | k conv [1024x4], v conv [1024x4], attention post-conv [E x4], FFN post-conv [E x4] | `src/models/inkling2/model.cpp:359-361` | verified-from-source |
| Conv input ring | 19 positions = 16 decode rows + 4 - 1 | `K:28,31`, `caches.hpp:66-69` | verified-from-source (Basalt implementation choice, not model constant) |

## 4. Experts and FFN

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Routed experts | 128 (Basalt: <= 512 and a multiple of 32) | HF `n_routed_experts`; `P:72,92` | verified-from-source |
| Experts per token | 8 (Basalt: <= 16) | HF `num_experts_per_tok`; `P:73,92`; `K:29` | verified-from-source |
| Expert FFN width | 1152 | HF `intermediate_size`; `P:74`; `experts.cu:15` | verified-from-source |
| Shared experts | 0 | HF `n_shared_experts`; none in `src/models/inkling2/model.cpp:359-366` | verified-from-source |
| Hidden width | 2304 | HF `hidden_size`; `K:18`, `P:91` | verified-from-source |
| Router | F32 [n_expert][n_embd] plus bias; `use_gate_bias` true | `src/models/inkling2/model.hpp:48-49`, `src/models/inkling2/model.cpp:361-362` | verified-from-source |
| Route scale | 8.0 | HF `route_scale`; `P:75` (Basalt default 1.0 if absent) | verified-from-source |
| Gate / up softcap | 4.0 / 25.0 | HF `mlp_gate_softcap`, `mlp_up_softcap`; `P:76-77` | verified-from-source (mapping) |
| Final logit softcap | 30.0 | HF `final_logit_softcapping`; `P:78` | verified-from-source (mapping) |
| RMS eps | 1e-6 | HF `rms_norm_eps`; `P:61` | verified-from-source |
| Weight quantization | HF: ModelOpt NVFP4. Basalt pack handles expert types Q8_0, NVFP4, MXFP8; attention projections fused to Q8_0; head rounded to Q8_0; embedding BF16 | HF `quantization_config`; `src/models/inkling2/model.cpp:88,977`, `src/models/inkling2/model.hpp:79-80` | verified-from-source. Basalt consumes a repacked `.basalt` file (converter `tools/convert/checkpoint_inkling2.py`), not the HF safetensors |
| Which quant type each expert tensor uses in the pack we would load, and whether each has an AVX2 kernel | | | unverified |

## 5. Context, vocabulary, tokens

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Native context | 1,048,576 | HF `model_max_length` (also MTP `max_position_embeddings`); converter `:639`; `P:84`; card "up to 1M tokens" | verified-from-source |
| Basalt `--max-context` range | 1024 to the pack's `context_length`; default 8192 | `src/models/inkling2/model.cpp:29,427-429` | verified-from-source |
| Full-attention KV per token, one visit | K+V = 2 x 8 x 128 x 2 B = 4096 B fp16, 2048 B fp8 | derived from head counts and `K:22-23` | verified-from-source (derived) |
| KV bytes per position, 8 full visits | 32 KiB fp16, 18 KiB int8, 16 KiB fp8 | `docs/models/inkling2.md:47`; row bytes 256 / 144 / 128 per head (`K:22-23`) | verified-from-source |
| KV at 1,048,576 tokens, full visits only | 32 GiB fp16, 16 GiB fp8 | derived from the row above | verified-from-source (derived). Does not fit beside the weights on a 32 GB card |
| Sliding-visit cache | 8 x (1024 + 16) cells x 256 B x 2 = ~4.06 MiB per visit in fp16; ~162 MiB for 40 visits | `caches.hpp:57-59`, derived | verified-from-source (derived) |
| NVFP4 KV per position (8 visits) | ~8-9 KiB by the Phase I0 estimate; ~10.0 KiB with 80 B padded rows per PR #702 | estimate (area D reasoning); PR #702 text | unverified (neither checked in code) |
| Vocabulary size | HF `vocab_size` 201024, `unpadded_vocab_size` 200058 | HF | verified-from-source (HF). Which value the Basalt pack uses is unverified: `P:85` derives `n_vocab` from the token list. Matters for logit masking |
| EOS / pad | 200006 / 199999 | HF `generation_config.json` | verified-from-source (HF only); unverified in Basalt |
| Sampling defaults | temperature 1.0, do_sample true | HF `generation_config.json` | verified-from-source (HF only) |
| Chat template and special tokens | | `prompt.cpp` only grepped | unverified |
| Vision encoder | hidden 1024, 23 layers, 16 heads, patch 20, merge 2; image token id from `image_token_id` | HF `vision_config`; `P:83`, `src/models/inkling2/model.hpp:101` | verified-from-source (HF); Basalt side only partly read, so unverified there |

## 6. Draft model (MTP, DSpark)

| Constant | Value | Evidence | Tag |
|---|---|---|---|
| Drafter | `mtp.safetensors` ships with the checkpoint; Basalt maps it to DSpark: block_size 8, markov_rank 256, 3 layers, local ids [0,2], target_layer_ids [5,23,41,48] | HF `mtp_config`; `P:103-117`; converter `:678-687` | verified-from-source (mapping). Drafter math not read |
| Basalt tap geometry | taps at visits 5, 23, 41 plus the final state, width 2304, rank-256 Markov head | `include/basalt/models/inkling2/dspark_kernels.hpp:16-21` | verified-from-source |

## 7. Discrepancies and open questions

1. **Full-attention wording.** Area D wrote "8 full visits (layers 5,11,17,23 plus drafter's full layer ...)" citing `docs/models/inkling2.md:36,47`. Area C derived 8 visits from the 4 full layers alone (1+3+3+1) and the arithmetic matches the 16 KiB fp8 per position figure (8 visits x 8 heads x 128 x 2 x 1 B). This contract uses the area-C derivation. Whether the drafter adds its own full-attention KV was not resolved.
2. **Vocabulary.** HF says 201024 padded and 200058 unpadded. A PR #824 body quote cited n_vocab "about 248K" (area F, unverified). That figure matches neither. Treat it as wrong until checked.
3. **Gate and sink tensors.** Basalt has 3072 gate rows and 24 sink values per layer; the HF config has no key for them. Likely present as tensors. Not checked against the safetensors index.
4. **Loop controller streams.** Four streams are hard-coded in Basalt and absent from the HF config. Not checked against the HF modeling code.
5. **No RoPE in the main model.** Consistent between HF and Basalt on the evidence read, but the attention kernels were not read for this.
6. **Basalt only accepts a narrow layout.** It rejects width != 2304, heads != 24/8 x 128, rel != 16, extent != 1024, window != extent, conv != 4, experts > 512 or not a multiple of 32, used > 16, and loop boundaries off block multiples (`P:91-99`). The official config passes all of these by hand check. This was not executed.
7. **Recurrent state.** Inkling has a loop and short convolutions. Whether verify-time speculation needs recurrent-state replay is unverified. Basalt handles it with `running_state/running_restored` (`dspark.cpp:894-918`).
8. **vLLM recipe agrees on shape** (24 layers, core 12 x 3, 48 KV + 48 conv caches, 20 SWA + 4 full, 24/8 heads, 128 experts top-8, hidden 2304, up to 1M). It is a secondary source fetched 2026-11-27 and was not used to tag rows above.
