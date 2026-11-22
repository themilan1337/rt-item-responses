"""Run the released RT-J on a CPU-only Apple silicon machine (no CUDA, no inductor).

Two things stop `relational-transformer` 1.11.0 from running as released here:

1. `rt.model.net.flex_attention` is `torch.compile(flex_attention)`, and inductor has no CPU
   lowering for it on this platform. The model materialises its attention masks as dense bool
   tensors [batch, seq, seq] (`materialize_attn_masks: true` in the checkpoint config), so plain
   scaled-dot-product attention with that mask computes the same thing. A query row that
   attends to nothing (padding) returns 0, as flex_attention does.
2. bf16 matmul on this CPU is 15 to 25 times slower than fp32, and the model hard-codes
   `.bfloat16()` on its count features. The weights stay fp32 (the bf16 checkpoint is loaded into
   fp32 parameters) and the input of every Linear is cast to the weight dtype.
   `scripts/bf16_check.py` measures what bf16 weights would change.

The original GPU path (compiled flex_attention, bf16) was not run: it needs an Ampere GPU.
"""

import os

import torch
import torch.nn.functional as F


def sdpa(q, k, v, block_mask=None, scale=None):
    out = F.scaled_dot_product_attention(q, k, v, attn_mask=block_mask[:, None], scale=scale)
    return out.masked_fill(~block_mask.any(-1)[:, None, :, None], 0.0)


def install() -> None:
    from rt.model import net

    net.flex_attention = sdpa
    net._make_block_mask = lambda mask, **_: mask  # keep the dense mask, skip BlockMask


def load(revision: str, threads: int | None = None, fp32: bool = True):
    """Threads: the argument, else the RT_THREADS environment variable, else 8."""
    from rt import RelationalTransformer

    torch.set_num_threads(threads or int(os.environ.get("RT_THREADS", "8")))
    install()
    model = RelationalTransformer.from_pretrained(
        "stanford-star/rt-j", device="cpu", revision=revision
    )
    # The checkpoint is stored in bf16; `from_pretrained` loads it into fp32 parameters (checked:
    # 394 fp32 tensors). fp32=False casts the weights to bf16, as on the released GPU path.
    model = model.to(torch.float32 if fp32 else torch.bfloat16)
    for m in model.modules():
        if isinstance(m, torch.nn.Linear):
            m.register_forward_pre_hook(lambda mod, args: (args[0].to(mod.weight.dtype),))
    return model.eval()
