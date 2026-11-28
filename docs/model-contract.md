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
| Vocabulary size | HF `vocab_size` 201024, `unpadded_vocab_size` 200058 | HF | verified-from-source (HF; `tokenizer.json` has ids up to 200057). Basalt's `n_vocab` is 200,058 (`P:85` counts the token list, which the converter fills with `unpadded_vocab_size`); see section 7 item 2. Matters for logit masking |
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
Status after the build-phase read (2026-11-27). Sources: HF repo `thinkingmachines/Inkling-2-Mini` at `c9d028302cd0f035fdf8e7e91f089a4ce94d2195`: `config.json`, `model.safetensors.index.json`, `tokenizer.json`, `tokenizer_config.json` (downloaded, no weights). That repo ships **no** `modeling_*.py` or `configuration_*.py` (file list from the HF API: json, `chat_template.jinja`, `tiktoken/tokenizer.model`, and two safetensors files), so nothing in it can answer a question about the reference forward pass. The index has tensor names only, no shapes, and covers `model-00001-of-00001.safetensors` only; the 3 drafter layers are in `mtp.safetensors`, which has no index. Basalt paths are repo-relative at the pinned rev; `tools/convert/checkpoint_inkling2.py` is called `CV` below.
1. **Full-attention wording.** **RESOLVED for the main model, PARTIAL for the drafter's tensors.** The main model has 4 full layers: `local_layer_ids` in HF `text_config` lists 20 layers, so layers 5, 11, 17, 23 are full; with the loop (core 6 to 18, 3 passes) they are visited 1+3+3+1 = 8 times, so the area-C count stands. The drafter adds its own full-attention layer: `mtp_config` has `num_hidden_layers` 3 and `local_layer_ids` [0, 2], so layer 1 is full (`CV:680` builds `sliding_window_pattern` the same way). Its KV is 8 heads x 128 x 2 (K,V) x 2 B = 4096 B per position, which matches the "4 KiB fp16" in `docs/models/inkling2.md:47-48`. This is separate from the 8 main visits. The drafter's tensor names and shapes could not be checked, since `mtp.safetensors` has no index.
2. **Vocabulary.** **RESOLVED.** `tokenizer.json` has a BPE vocab of 199,998 plus 60 added tokens with highest id 200,057, so `len(tokenizer)` is 200,058 = `unpadded_vocab_size`. `vocab_size` 201,024 is the padded embedding/unembedding row count. Basalt takes `n_vocab` from the token list (`src/models/inkling2/pack.cpp:85`), and the converter passes `unpadded_vocab_size` to `tokenizer_kv` (`CV:692`), dropping the padded rows (`CV:12`, `CV:17`), so Basalt's `n_vocab` is 200,058 and logits past it must be masked. The "248K" in PR #824 comes from its sampler microbenchmark description ("8 rows x 248K vocab"), a benchmark configuration and not Inkling's size. Neither 201,024 nor 200,058 equals it.
3. **Gate and sink tensors.** **RESOLVED for names and counts, PARTIAL for shapes.** The index has `model.llm.layers.N.attn.gate_attn.weight` and `...attn.attn_sink_proj.weight` for all 24 layers. The converter maps them to `attn_gate.weight` and `attn_sink.weight` (`CV:65-66`). Row counts come from Basalt's fused projection offsets (`include/basalt/models/inkling2/kernels.hpp:37`): `kOffGate` 3456 to `kOffSink` 6528 is 3072 gate rows (24 heads x 128), and `kOffSink` to `kProjQ` 6552 is 24 sink values. The shapes are Basalt's, since neither the index nor a modeling file gives them.
4. **Loop controller streams.** **RESOLVED for count and placement, STILL OPEN for the update rule.** The index has `controllers.{attn,k,v,mlp}.{down,forget,gain}_weight` in layers 6 to 17 only (12 layers = `core_start` 6 to `core_end` 18), 12 tensors of each of the 12 kinds. That is 4 streams. Basalt names them q, k, v, ffn (`src/models/inkling2/model.cpp:85`, `kStreams` = 4) and the converter maps HF `attn` to q and `mlp` to ffn (`CV:87-90`). The controller math itself is in no file read.
5. **No RoPE in the main model.** **RESOLVED.** HF `text_config` has no rope key and the index has no rotary or `inv_freq` tensor. `rope_theta` 1e6 appears only in `mtp_config`. In Basalt, `rope`/`rotary` appear only in the drafter code (`dspark.cpp`, `dflash2.cpp`) and the converter's drafter keys; the main model's `kernels/*.cu` have none.
6. **Basalt only accepts a narrow layout.** **RESOLVED by hand check, not executed.** The check is `pack.cpp:91-99`. Against the official config: width 2304 (`hidden_size`), 24/8 heads (`num_attention_heads`, `num_key_value_heads`), head_dim 128, rel 16 (`d_rel`), extent 1024 (`rel_extent`), window 1024 = extent (`sliding_window_size`), conv 4 (`sconv_kernel_size`), experts 128 (<= 512, a multiple of 32), used 8 (<= 16), loop 6 to 18 of 24 layers, block size 6 (`n_layers_per_attn_res_block`; 6 % 6 = 0 and 18 % 6 = 0), passes 3, gate_rank 64. All pass. The CPU tests (`inkling2_walk_test` and others) do not exercise `pack.cpp`'s validator, so there is no executed check without a pack.
7. **Recurrent state.** **PARTIAL.** The HF repo has no modeling code, so what the reference does at verify time is unread. In Basalt the main model keeps the short-convolution inputs in rings of `kConvRing` positions (`kernels.hpp:31`, `caches.hpp:24-27`, `session.cpp:396-399`); a ring has `kWindowRows` rows of margin, so a checkpoint at `pos` stays intact while a session runs no more than `kWindowRows` rows past it (comment above `row_bytes` in `session.cpp`). That is ring slack and checkpoint copies, not a replay. The drafter's `running_state` saves its window rings and `running_restored` returns true without work (`dspark.cpp:894-918`). Whether a verify window ever needs a replay is shown only by GPU parity runs, which have not been done.
8. **vLLM recipe agrees on shape** (24 layers, core 12 x 3, 48 KV + 48 conv caches, 20 SWA + 4 full, 24/8 heads, 128 experts top-8, hidden 2304, up to 1M). **Unchanged, still secondary.** It is a source fetched 2026-11-27 that was not used to tag rows above. The index agrees on 24 layers, the 4 full-layer input norms (layers 5, 11, 17, 23) and two stacked expert weights (`w13`, `w2`) per layer; the expert count is not visible in it.
