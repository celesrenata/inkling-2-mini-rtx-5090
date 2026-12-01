# RATFIRE Viper V6: pre-registered gates for the X1 reader (written before any model measurement)

Date 2026-11-30, before the first KLD run of `BASALT_ATTN_D_X1=1`. Candidate under test: patch 0066 (two E2M1 query terms,
`mma.kind::mxf4nvf4`, keys unchanged) on the pool engine plus Viper patches (`basalt-ratfire-viper`). Reference: the A-f6
target as deployed (`--kv nvfp4`, `BASALT_NVFP4_WRITER=f6`, d1 reader, 80 B rows). X1 only runs in decode attention at 32,768 keys
or more (below that `attention_decode` uses other readers), so quality is measured with decode scoring at depth, not the
short wikitext screen.

Measurement: `kld-matrix` (docs/kld-ground-truth.md): exact full-vocabulary KL on whole rows, one engine, one pack
(`ratfire2-A-f6-allnvfp4-dspark.basalt`), identical token streams, three formats: `fp16` (KV), `nvfp4-f6` (reference), `nvfp4-f6x1`
(candidate: same plus `BASALT_ATTN_D_X1=1`). Depths 32K, 64K, 128K, seed 1 first.

Gates (all per depth, pooled exact mean over the stream's rows; X1 passes only if every gate passes at every depth):
- **G-X1a (direct):** KL(f6 || f6x1) <= 0.05 x KL(fp16 || f6). The query change may move the output distribution by no more than
  5% of what the cache format already costs. (Offline estimate: about 0.5%.)
- **G-X1b (total):** KL(fp16 || f6x1) <= 1.05 x KL(fp16 || f6).
- **G-X1c (top-1):** the argmax of f6x1 equals the argmax of f6 on at least 99.5% of rows.
- A launch-to-launch determinism check is the fp16 / fp16b pair of the matrix if run; a nonzero value would set the noise floor
  for G-X1a (X1 and f6 are separate launches).
Then, only if all pass: speculative acceptance and committed tokens a window on the private port (paired, 5-12% noise),
coding and retrieval (the existing code-edit set), batch composition, checkpoint/park/rollback; none of these is run yet.
Failing any gate closes X1 as a quality candidate; the kernel stays an opt-in research reader.
