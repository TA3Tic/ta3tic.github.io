"""Read material diffuse colours straight out of a binary FBX.

Blender's FBX importer leaves every material at default grey for these files,
so the colours have to come from the file itself. Minimal binary FBX reader:
enough of the node tree to find Material records and their Properties70 blocks.
"""

import struct


def _read_props(buf, pos, count):
    """Read `count` property values; returns (values, new_pos)."""
    vals = []
    for _ in range(count):
        code = buf[pos:pos + 1].decode("latin-1")
        pos += 1
        if code == "Y":
            vals.append(struct.unpack_from("<h", buf, pos)[0]); pos += 2
        elif code == "C":
            vals.append(bool(buf[pos])); pos += 1
        elif code == "I":
            vals.append(struct.unpack_from("<i", buf, pos)[0]); pos += 4
        elif code == "F":
            vals.append(struct.unpack_from("<f", buf, pos)[0]); pos += 4
        elif code == "D":
            vals.append(struct.unpack_from("<d", buf, pos)[0]); pos += 8
        elif code == "L":
            vals.append(struct.unpack_from("<q", buf, pos)[0]); pos += 8
        elif code in "SR":
            n = struct.unpack_from("<I", buf, pos)[0]; pos += 4
            raw = buf[pos:pos + n]; pos += n
            vals.append(raw.decode("latin-1") if code == "S" else raw)
        elif code in "fdlib":
            length, encoding, comp_len = struct.unpack_from("<III", buf, pos)
            pos += 12
            payload = buf[pos:pos + comp_len]; pos += comp_len
            if encoding == 1:
                import zlib
                payload = zlib.decompress(payload)
            fmt = {"f": "f", "d": "d", "l": "q", "i": "i", "b": "?"}[code]
            try:
                vals.append(list(struct.unpack_from("<%d%s" % (length, fmt), payload, 0)))
            except Exception:
                vals.append([])
        else:
            raise ValueError("unknown FBX property code %r at %d" % (code, pos - 1))
    return vals, pos


def _walk(buf, pos, end, wide, out, ctx):
    """Walk sibling records between pos and end."""
    while pos < end:
        if wide:
            if pos + 25 > len(buf):
                return
            end_off, nprops, _plen = struct.unpack_from("<QQQ", buf, pos)
            hdr = pos + 25
            name_len = buf[pos + 24]
        else:
            if pos + 13 > len(buf):
                return
            end_off, nprops, _plen = struct.unpack_from("<III", buf, pos)
            hdr = pos + 13
            name_len = buf[pos + 12]

        if end_off == 0:                      # null record terminates the list
            return

        name = buf[hdr:hdr + name_len].decode("latin-1")
        p = hdr + name_len
        try:
            props, p = _read_props(buf, p, nprops)
        except Exception:
            props, p = [], p

        if name == "Material":
            raw = props[1] if len(props) > 1 and isinstance(props[1], str) else ""
            ctx = raw.split("\x00")[0] or raw          # "Name\x00\x01Material"
        elif name == "P" and ctx and len(props) >= 7:
            if props[0] in ("DiffuseColor", "Diffuse", "3dsMax|Parameters|base_color"):
                nums = [v for v in props[4:] if isinstance(v, float)]
                if len(nums) >= 3:
                    out.setdefault(ctx, tuple(nums[:3]))

        if p < end_off:                        # nested children
            _walk(buf, p, end_off, wide, out, ctx)
        pos = end_off


def colors(path):
    with open(path, "rb") as fh:
        buf = fh.read()
    if not buf.startswith(b"Kaydara FBX Binary"):
        return {}
    version = struct.unpack_from("<I", buf, 23)[0]
    out = {}
    _walk(buf, 27, len(buf), version >= 7500, out, None)
    return out


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        print("---", f)
        for k, v in colors(f).items():
            print("   %-24s %s" % (k, tuple(round(c, 3) for c in v)))
