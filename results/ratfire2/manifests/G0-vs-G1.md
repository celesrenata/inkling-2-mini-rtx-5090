# Pack comparison

A: `../Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt`
B: `G1-IQ3_S-dspark.basalt`

- token list identical: True (n_vocab 200058 / 200058)
- identical tensors: 656; type/shape differ: 0; same type, different bytes: 0; only in A: 0; only in B: 54

## Type or shape differs

| tensor | A type | B type | A shape | B shape | A bytes | B bytes |
|---|---|---|---|---|---:|---:|

## Same type, different bytes

| tensor | A type | B type | A shape | B shape | A bytes | B bytes |
|---|---|---|---|---|---:|---:|

## Only in A



## Only in B

- dspark.blk.0.attn_k.weight (BF16 [2304, 1024])
- dspark.blk.0.attn_k_ctx.weight (BF16 [2304, 1024])
- dspark.blk.0.attn_k_ctx_norm.weight (F32 [128])
- dspark.blk.0.attn_k_norm.weight (F32 [128])
- dspark.blk.0.attn_norm.weight (F32 [2304])
- dspark.blk.0.attn_output.weight (BF16 [3072, 2304])
- dspark.blk.0.attn_q.weight (BF16 [2304, 3072])
- dspark.blk.0.attn_q_norm.weight (F32 [128])
- dspark.blk.0.attn_v.weight (BF16 [2304, 1024])
- dspark.blk.0.attn_v_ctx.weight (BF16 [2304, 1024])
- dspark.blk.0.dflare_norm.weight (F32 [2304])
- dspark.blk.0.ffn_down.weight (BF16 [9216, 2304])
- dspark.blk.0.ffn_gate.weight (BF16 [2304, 9216])
- dspark.blk.0.ffn_up.weight (BF16 [2304, 9216])
- dspark.blk.0.post_attention_norm.weight (F32 [2304])
- dspark.blk.1.attn_k.weight (BF16 [2304, 1024])
- dspark.blk.1.attn_k_ctx.weight (BF16 [2304, 1024])
- dspark.blk.1.attn_k_ctx_norm.weight (F32 [128])
- dspark.blk.1.attn_k_norm.weight (F32 [128])
- dspark.blk.1.attn_norm.weight (F32 [2304])
- dspark.blk.1.attn_output.weight (BF16 [3072, 2304])
- dspark.blk.1.attn_q.weight (BF16 [2304, 3072])
- dspark.blk.1.attn_q_norm.weight (F32 [128])
- dspark.blk.1.attn_v.weight (BF16 [2304, 1024])
- dspark.blk.1.attn_v_ctx.weight (BF16 [2304, 1024])
- dspark.blk.1.dflare_norm.weight (F32 [2304])
- dspark.blk.1.ffn_down.weight (BF16 [9216, 2304])
- dspark.blk.1.ffn_gate.weight (BF16 [2304, 9216])
- dspark.blk.1.ffn_up.weight (BF16 [2304, 9216])
- dspark.blk.1.post_attention_norm.weight (F32 [2304])
- dspark.blk.2.attn_k.weight (BF16 [2304, 1024])
- dspark.blk.2.attn_k_ctx.weight (BF16 [2304, 1024])
- dspark.blk.2.attn_k_ctx_norm.weight (F32 [128])
- dspark.blk.2.attn_k_norm.weight (F32 [128])
- dspark.blk.2.attn_norm.weight (F32 [2304])
- dspark.blk.2.attn_output.weight (BF16 [3072, 2304])
- dspark.blk.2.attn_q.weight (BF16 [2304, 3072])
- dspark.blk.2.attn_q_norm.weight (F32 [128])
- dspark.blk.2.attn_v.weight (BF16 [2304, 1024])
- dspark.blk.2.attn_v_ctx.weight (BF16 [2304, 1024])
- dspark.blk.2.dflare_norm.weight (F32 [2304])
- dspark.blk.2.ffn_down.weight (BF16 [9216, 2304])
- dspark.blk.2.ffn_gate.weight (BF16 [2304, 9216])
- dspark.blk.2.ffn_up.weight (BF16 [2304, 9216])
- dspark.blk.2.post_attention_norm.weight (F32 [2304])
- dspark.fuse_weight (F32 [4, 4])
- dspark.markov.dflare_norm.weight (F32 [2304])
- dspark.markov.out.bias (F32 [2304])
- dspark.markov.out.weight (BF16 [256, 2304])
- dspark.markov.rnn.bias (F32 [768])
- dspark.markov.rnn.weight (BF16 [5120, 768])
- dspark.markov.w1.weight (BF16 [256, 200058])
- dspark.mask_embed (F32 [2304])
- dspark.norm.weight (F32 [2304])
