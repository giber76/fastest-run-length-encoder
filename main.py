"""Fastest run-length encoder.

Reads the single input file in $MAKEFUN_INPUT_DIR (default /input) and writes
the run-length encoding to the matching file in $MAKEFUN_OUTPUT_DIR
(default /output). Input: one line of lowercase letters a-z plus a line feed.
Output: each maximal run as letter+decimal count, e.g. aaabbc -> a3b2c1.

Strategy (chosen by cheap samples, exact checks before any shortcut):
- A plain byte loop with a precomputed letter+count table for counts <= 32
  is the workhorse; it beats groupby/regex per run because most runs are
  short and the loop body is minimal. The trailing line feed is handled by
  dummy table entries for CR/LF that encode to b"", so no stripping copy.
- If a sample has no equal adjacent letters and a whole-input SWAR check
  (big-int xor of the data with itself shifted by one byte; a zero byte in
  the result marks an equal adjacent pair) confirms none anywhere, every
  run has length 1 and the answer is the input interleaved with "1"s,
  built with C-speed slice assignment.
- If a sample contains a run of 16+, long runs are located in one pass:
  15 consecutive zero bytes in the same xor result mark a run of 16+.
  Those runs are encoded directly and only the short-run gaps between
  them go through the byte loop.
- A single run covering the whole line is answered directly.
"""
import os

# _T[letter][count] = b"<letter><count>" for count 0..32, as literals so
# building the table at startup is just list construction from constants.
_T = [None]*97+[[b'a0',b'a1',b'a2',b'a3',b'a4',b'a5',b'a6',b'a7',b'a8',b'a9',b'a10',b'a11',b'a12',b'a13',b'a14',b'a15',b'a16',b'a17',b'a18',b'a19',b'a20',b'a21',b'a22',b'a23',b'a24',b'a25',b'a26',b'a27',b'a28',b'a29',b'a30',b'a31',b'a32'],[b'b0',b'b1',b'b2',b'b3',b'b4',b'b5',b'b6',b'b7',b'b8',b'b9',b'b10',b'b11',b'b12',b'b13',b'b14',b'b15',b'b16',b'b17',b'b18',b'b19',b'b20',b'b21',b'b22',b'b23',b'b24',b'b25',b'b26',b'b27',b'b28',b'b29',b'b30',b'b31',b'b32'],[b'c0',b'c1',b'c2',b'c3',b'c4',b'c5',b'c6',b'c7',b'c8',b'c9',b'c10',b'c11',b'c12',b'c13',b'c14',b'c15',b'c16',b'c17',b'c18',b'c19',b'c20',b'c21',b'c22',b'c23',b'c24',b'c25',b'c26',b'c27',b'c28',b'c29',b'c30',b'c31',b'c32'],[b'd0',b'd1',b'd2',b'd3',b'd4',b'd5',b'd6',b'd7',b'd8',b'd9',b'd10',b'd11',b'd12',b'd13',b'd14',b'd15',b'd16',b'd17',b'd18',b'd19',b'd20',b'd21',b'd22',b'd23',b'd24',b'd25',b'd26',b'd27',b'd28',b'd29',b'd30',b'd31',b'd32'],[b'e0',b'e1',b'e2',b'e3',b'e4',b'e5',b'e6',b'e7',b'e8',b'e9',b'e10',b'e11',b'e12',b'e13',b'e14',b'e15',b'e16',b'e17',b'e18',b'e19',b'e20',b'e21',b'e22',b'e23',b'e24',b'e25',b'e26',b'e27',b'e28',b'e29',b'e30',b'e31',b'e32'],[b'f0',b'f1',b'f2',b'f3',b'f4',b'f5',b'f6',b'f7',b'f8',b'f9',b'f10',b'f11',b'f12',b'f13',b'f14',b'f15',b'f16',b'f17',b'f18',b'f19',b'f20',b'f21',b'f22',b'f23',b'f24',b'f25',b'f26',b'f27',b'f28',b'f29',b'f30',b'f31',b'f32'],[b'g0',b'g1',b'g2',b'g3',b'g4',b'g5',b'g6',b'g7',b'g8',b'g9',b'g10',b'g11',b'g12',b'g13',b'g14',b'g15',b'g16',b'g17',b'g18',b'g19',b'g20',b'g21',b'g22',b'g23',b'g24',b'g25',b'g26',b'g27',b'g28',b'g29',b'g30',b'g31',b'g32'],[b'h0',b'h1',b'h2',b'h3',b'h4',b'h5',b'h6',b'h7',b'h8',b'h9',b'h10',b'h11',b'h12',b'h13',b'h14',b'h15',b'h16',b'h17',b'h18',b'h19',b'h20',b'h21',b'h22',b'h23',b'h24',b'h25',b'h26',b'h27',b'h28',b'h29',b'h30',b'h31',b'h32'],[b'i0',b'i1',b'i2',b'i3',b'i4',b'i5',b'i6',b'i7',b'i8',b'i9',b'i10',b'i11',b'i12',b'i13',b'i14',b'i15',b'i16',b'i17',b'i18',b'i19',b'i20',b'i21',b'i22',b'i23',b'i24',b'i25',b'i26',b'i27',b'i28',b'i29',b'i30',b'i31',b'i32'],[b'j0',b'j1',b'j2',b'j3',b'j4',b'j5',b'j6',b'j7',b'j8',b'j9',b'j10',b'j11',b'j12',b'j13',b'j14',b'j15',b'j16',b'j17',b'j18',b'j19',b'j20',b'j21',b'j22',b'j23',b'j24',b'j25',b'j26',b'j27',b'j28',b'j29',b'j30',b'j31',b'j32'],[b'k0',b'k1',b'k2',b'k3',b'k4',b'k5',b'k6',b'k7',b'k8',b'k9',b'k10',b'k11',b'k12',b'k13',b'k14',b'k15',b'k16',b'k17',b'k18',b'k19',b'k20',b'k21',b'k22',b'k23',b'k24',b'k25',b'k26',b'k27',b'k28',b'k29',b'k30',b'k31',b'k32'],[b'l0',b'l1',b'l2',b'l3',b'l4',b'l5',b'l6',b'l7',b'l8',b'l9',b'l10',b'l11',b'l12',b'l13',b'l14',b'l15',b'l16',b'l17',b'l18',b'l19',b'l20',b'l21',b'l22',b'l23',b'l24',b'l25',b'l26',b'l27',b'l28',b'l29',b'l30',b'l31',b'l32'],[b'm0',b'm1',b'm2',b'm3',b'm4',b'm5',b'm6',b'm7',b'm8',b'm9',b'm10',b'm11',b'm12',b'm13',b'm14',b'm15',b'm16',b'm17',b'm18',b'm19',b'm20',b'm21',b'm22',b'm23',b'm24',b'm25',b'm26',b'm27',b'm28',b'm29',b'm30',b'm31',b'm32'],[b'n0',b'n1',b'n2',b'n3',b'n4',b'n5',b'n6',b'n7',b'n8',b'n9',b'n10',b'n11',b'n12',b'n13',b'n14',b'n15',b'n16',b'n17',b'n18',b'n19',b'n20',b'n21',b'n22',b'n23',b'n24',b'n25',b'n26',b'n27',b'n28',b'n29',b'n30',b'n31',b'n32'],[b'o0',b'o1',b'o2',b'o3',b'o4',b'o5',b'o6',b'o7',b'o8',b'o9',b'o10',b'o11',b'o12',b'o13',b'o14',b'o15',b'o16',b'o17',b'o18',b'o19',b'o20',b'o21',b'o22',b'o23',b'o24',b'o25',b'o26',b'o27',b'o28',b'o29',b'o30',b'o31',b'o32'],[b'p0',b'p1',b'p2',b'p3',b'p4',b'p5',b'p6',b'p7',b'p8',b'p9',b'p10',b'p11',b'p12',b'p13',b'p14',b'p15',b'p16',b'p17',b'p18',b'p19',b'p20',b'p21',b'p22',b'p23',b'p24',b'p25',b'p26',b'p27',b'p28',b'p29',b'p30',b'p31',b'p32'],[b'q0',b'q1',b'q2',b'q3',b'q4',b'q5',b'q6',b'q7',b'q8',b'q9',b'q10',b'q11',b'q12',b'q13',b'q14',b'q15',b'q16',b'q17',b'q18',b'q19',b'q20',b'q21',b'q22',b'q23',b'q24',b'q25',b'q26',b'q27',b'q28',b'q29',b'q30',b'q31',b'q32'],[b'r0',b'r1',b'r2',b'r3',b'r4',b'r5',b'r6',b'r7',b'r8',b'r9',b'r10',b'r11',b'r12',b'r13',b'r14',b'r15',b'r16',b'r17',b'r18',b'r19',b'r20',b'r21',b'r22',b'r23',b'r24',b'r25',b'r26',b'r27',b'r28',b'r29',b'r30',b'r31',b'r32'],[b's0',b's1',b's2',b's3',b's4',b's5',b's6',b's7',b's8',b's9',b's10',b's11',b's12',b's13',b's14',b's15',b's16',b's17',b's18',b's19',b's20',b's21',b's22',b's23',b's24',b's25',b's26',b's27',b's28',b's29',b's30',b's31',b's32'],[b't0',b't1',b't2',b't3',b't4',b't5',b't6',b't7',b't8',b't9',b't10',b't11',b't12',b't13',b't14',b't15',b't16',b't17',b't18',b't19',b't20',b't21',b't22',b't23',b't24',b't25',b't26',b't27',b't28',b't29',b't30',b't31',b't32'],[b'u0',b'u1',b'u2',b'u3',b'u4',b'u5',b'u6',b'u7',b'u8',b'u9',b'u10',b'u11',b'u12',b'u13',b'u14',b'u15',b'u16',b'u17',b'u18',b'u19',b'u20',b'u21',b'u22',b'u23',b'u24',b'u25',b'u26',b'u27',b'u28',b'u29',b'u30',b'u31',b'u32'],[b'v0',b'v1',b'v2',b'v3',b'v4',b'v5',b'v6',b'v7',b'v8',b'v9',b'v10',b'v11',b'v12',b'v13',b'v14',b'v15',b'v16',b'v17',b'v18',b'v19',b'v20',b'v21',b'v22',b'v23',b'v24',b'v25',b'v26',b'v27',b'v28',b'v29',b'v30',b'v31',b'v32'],[b'w0',b'w1',b'w2',b'w3',b'w4',b'w5',b'w6',b'w7',b'w8',b'w9',b'w10',b'w11',b'w12',b'w13',b'w14',b'w15',b'w16',b'w17',b'w18',b'w19',b'w20',b'w21',b'w22',b'w23',b'w24',b'w25',b'w26',b'w27',b'w28',b'w29',b'w30',b'w31',b'w32'],[b'x0',b'x1',b'x2',b'x3',b'x4',b'x5',b'x6',b'x7',b'x8',b'x9',b'x10',b'x11',b'x12',b'x13',b'x14',b'x15',b'x16',b'x17',b'x18',b'x19',b'x20',b'x21',b'x22',b'x23',b'x24',b'x25',b'x26',b'x27',b'x28',b'x29',b'x30',b'x31',b'x32'],[b'y0',b'y1',b'y2',b'y3',b'y4',b'y5',b'y6',b'y7',b'y8',b'y9',b'y10',b'y11',b'y12',b'y13',b'y14',b'y15',b'y16',b'y17',b'y18',b'y19',b'y20',b'y21',b'y22',b'y23',b'y24',b'y25',b'y26',b'y27',b'y28',b'y29',b'y30',b'y31',b'y32'],[b'z0',b'z1',b'z2',b'z3',b'z4',b'z5',b'z6',b'z7',b'z8',b'z9',b'z10',b'z11',b'z12',b'z13',b'z14',b'z15',b'z16',b'z17',b'z18',b'z19',b'z20',b'z21',b'z22',b'z23',b'z24',b'z25',b'z26',b'z27',b'z28',b'z29',b'z30',b'z31',b'z32']]+[None]*5
_T[10] = _T[13] = [b""] * 33  # CR/LF sentinels encode to nothing
_LONG_PAT = bytes(15)  # 15 zero xor bytes <=> a run of at least 16


def _encode(data):
    """Byte-loop run-length encoding of bytes `data` (may end in CR/LF)."""
    out = []
    ap = out.append
    T = _T
    prev = data[0]
    cnt = 1
    for ch in data[1:]:
        if ch == prev:
            cnt += 1
        else:
            try:
                ap(T[prev][cnt])
            except IndexError:
                ap(bytes([prev]) + str(cnt).encode())
            prev = ch
            cnt = 1
    try:
        ap(T[prev][cnt])
    except IndexError:
        ap(bytes([prev]) + str(cnt).encode())
    return b"".join(out)


def _xor_adjacent(data):
    """Byte i is data[i] ^ data[i+1] (0 iff equal); last byte is data[-1]."""
    x = int.from_bytes(data, "little")
    return (x ^ (x >> 8)).to_bytes(len(data), "little")


def _run_end(data, i, c):
    """End index of the run of byte c starting at i (run length >= 16)."""
    j = i + 16
    cb = bytes([c])
    n = len(data)
    size = 4096
    while j < n:
        chunk = data[j:j + size]
        stripped = chunk.lstrip(cb)
        j += len(chunk) - len(stripped)
        if stripped:
            break
        size = min(size * 4, 262144)
    return j


def _encode_long_runs(data):
    """Encode, skipping runs of 16+ located via zero bytes in the xor."""
    yb = _xor_adjacent(data)
    pat = _LONG_PAT
    runs = []
    i = yb.find(pat)
    while i != -1:
        c = data[i]
        e = _run_end(data, i, c)
        runs.append((i, e, c))
        i = yb.find(pat, e)
    if not runs:
        return _encode(data)
    out = []
    prev = 0
    for s, e, c in runs:
        if s > prev:
            out.append(_encode(data[prev:s]))
        cnt = e - s
        try:
            out.append(_T[c][cnt])
        except IndexError:
            out.append(bytes([c]) + str(cnt).encode())
        prev = e
    if prev < len(data):
        out.append(_encode(data[prev:]))
    return b"".join(out)


def solve(data):
    n = len(data)
    if n > 4096:
        sample = data[:4096]
        if sample == sample[:1] * 4096:
            # First run is at least 4096 long; maybe it is the whole line.
            stripped = data.rstrip(b"\r\n")
            c = data[0]
            if stripped == bytes([c]) * len(stripped):
                return bytes([c]) + str(len(stripped)).encode()
            return _encode_long_runs(data)
        if b"\x00" not in _xor_adjacent(sample)[:-1]:
            # No equal adjacents in the sample; confirm for the whole line.
            if b"\x00" not in _xor_adjacent(data)[:-1]:
                line = data.rstrip(b"\r\n")
                out = bytearray(len(line) * 2)
                out[0::2] = line
                out[1::2] = b"1" * len(line)
                return bytes(out)
            return _encode(data)
        if _LONG_PAT in _xor_adjacent(data[:131072]):
            return _encode_long_runs(data)
    return _encode(data)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read()
    result = solve(data) if data else b""
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
