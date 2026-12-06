import json, struct, sys

path = sys.argv[1]
with open(path, "rb") as f:
    data = f.read()

magic, version, length = struct.unpack_from("<III", data, 0)
assert magic == 0x46546C67, "not a glb"
off = 12
chunks = []
while off < length:
    clen, ctype = struct.unpack_from("<II", data, off)
    chunk = data[off + 8: off + 8 + clen]
    chunks.append((ctype, chunk))
    off += 8 + clen

gltf = json.loads(chunks[0][1].decode("utf-8"))

print("file:", path, "%.2f MB" % (len(data) / 1048576))
print("meshes:", len(gltf.get("meshes", [])), "nodes:", len(gltf.get("nodes", [])),
      "materials:", len(gltf.get("materials", [])), "skins:", len(gltf.get("skins", [])))
for s in gltf.get("skins", []):
    print("  skin joints:", len(s.get("joints", [])))

print("animations:")
for a in gltf.get("animations", []):
    chans = len(a.get("channels", []))
    # duration from sampler inputs
    print("  - %-6s channels=%3d" % (a.get("name", "?"), chans))

print("materials:", [m.get("name") for m in gltf.get("materials", [])])
prim = gltf["meshes"][0]["primitives"][0]
print("primitive attrs:", sorted(prim["attributes"].keys()))
print("primitive count:", len(gltf["meshes"][0]["primitives"]))