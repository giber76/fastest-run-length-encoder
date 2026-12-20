# Fastest Run-Length Encoder

[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/giber76/fastest-run-length-encoder/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/giber76/fastest-run-length-encoder/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Run-length encodes one line of lowercase letters (`aaabbc` -> `a3b2c1`) as
fast as possible in Python 3.13, standard library only. `main.py` reads the
single file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes the encoding to
the matching file in `/output` (or `$MAKEFUN_OUTPUT_DIR`).

## Approach

Benchmarked against `itertools.groupby`, regex `finditer`/`sub`, a word-cache,
and segment methods on inputs shaped like the hidden tests (~200k runs per
large test): a plain byte loop with a precomputed letter+count table for
counts up to 32 was several times faster than groupby/regex per run. Two
exact, sample-gated shortcuts sit on top of it:

- **No equal adjacent letters** (every run has length 1): detected with a
  SWAR check — the big-int xor of the data with itself shifted by one byte
  has a zero byte exactly where two neighbours are equal. The answer is
  then the input interleaved with `1`s via C-speed slice assignment.
- **Long runs present**: 15 consecutive zero bytes in the same xor mark a
  run of 16 or more, so all long runs are located in one C pass and encoded
  directly; only the short-run gaps go through the byte loop.

A line that is a single run is answered directly. The trailing line feed is
absorbed by dummy table entries, so the hot loop needs no stripping copy.
