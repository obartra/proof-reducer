"""The profiled streaming-only bounds, separate from the retained gate helper.

Generate exactly the two-constant variant tested on GRH. Keeping the original
Native.lean unchanged preserves the identity of already verified baselines and
their audit/parser helper. The compiled reader has its own source hash/cache
key and is never used as kernel evidence.
"""

MODULES = 256
BYTES = 384 * 1024 * 1024


def source(template):
    replacements = {
        "while !pending.isEmpty && completed < 128 do":
            f"while !pending.isEmpty && completed < {MODULES} do",
        "bytes + size > 192 * 1024 * 1024": f"bytes + size > {BYTES}",
    }
    for old, new in replacements.items():
        if template.count(old) != 1:
            raise ValueError("stream reader template differs from the measured two-constant variant")
        template = template.replace(old, new)
    return template
