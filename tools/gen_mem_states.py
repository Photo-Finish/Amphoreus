# -*- coding: utf-8 -*-
"""Generate Mem's expressions with img2img, from the official render, on this machine.

    python tools/gen_mem_states.py            # all states
    python tools/gen_mem_states.py sleep happy

SD-Turbo at 4 steps keeps her identity (low denoise) while changing the expression; the
official alpha mask is re-applied afterwards so the result stays a clean cut-out.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / "assets" / "pet" / "mem_official" / "mem.png"
OUT = ROOT / "assets" / "pet" / "mem_states"

PROMPTS = {
    "sleep": ("chibi pink furry creature with wing-like ears and a bushy tail, eyes closed, "
              "sleeping peacefully, curled up, soft pastel anime illustration, clean line art"),
    "happy": ("chibi pink furry creature with wing-like ears and a bushy tail, huge sparkling "
              "blue eyes, laughing with open mouth, joyful, soft pastel anime illustration"),
    "annoyed": ("chibi pink furry creature with wing-like ears and a bushy tail, annoyed "
                "frowning expression, puffed cheeks, looking away, soft pastel anime "
                "illustration"),
    "stretch": ("chibi pink furry creature with wing-like ears and a bushy tail, stretching "
                "both arms up and yawning, sleepy smile, soft pastel anime illustration"),
    "glance": ("chibi pink furry creature with wing-like ears and a bushy tail, glancing "
               "sideways with curious sparkling eyes, soft pastel anime illustration"),
    "hop": ("chibi pink furry creature with wing-like ears and a bushy tail, jumping happily "
            "in the air, excited sparkling eyes, soft pastel anime illustration"),
}
NEGATIVE = "blurry, low quality, extra limbs, deformed, text, watermark, signature, photo"


def main() -> int:
    keys = sys.argv[1:] or list(PROMPTS)
    import torch
    from diffusers import AutoPipelineForImage2Image
    from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    src = Image.open(OFFICIAL).convert("RGBA")
    alpha = src.getchannel("A")
    rgb = Image.new("RGB", src.size, (250, 245, 250))
    rgb.paste(src, (0, 0), src)

    # cu126 wheels carry no sm_120 kernels for the RTX 5070, so CUDA aborts with
    # "no kernel image is available"; CPU is slower but works, and 4 steps at 512 is fine.
    device = "cpu"
    dtype = torch.float32
    try:
        if torch.cuda.is_available():
            torch.zeros(1, device="cuda")          # probe the kernel image
            device, dtype = "cuda", torch.float16
    except Exception:
        device, dtype = "cpu", torch.float32
    print("device:", device)
    pipe = AutoPipelineForImage2Image.from_pretrained(
        "stabilityai/sd-turbo", torch_dtype=dtype, variant=None if device == "cpu" else "fp16",
        safety_checker=None, requires_safety_checker=False,
    ).to(device)
    pipe.set_progress_bar_config(disable=True)
    print("pipeline ready:", pipe.__class__.__name__)

    for key in keys:
        prompt = PROMPTS.get(key)
        if not prompt:
            print("skip unknown state:", key)
            continue
        init = rgb.resize((512, 512), Image.LANCZOS)
        result = pipe(prompt=prompt, negative_prompt=NEGATIVE, image=init,
                      strength=0.45, guidance_scale=0.0, num_inference_steps=4).images[0]
        result = result.resize(src.size, Image.LANCZOS)
        out = result.convert("RGBA")
        out.putalpha(alpha)                       # keep her silhouette exactly
        out.save(OUT / f"{key}.png")
        print("wrote", OUT / f"{key}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
