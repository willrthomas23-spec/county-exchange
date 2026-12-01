"""Turn the Census 2023 county boundary shapefile (data_raw zip) into data_clean/county_boundaries.geojson for the website map.

One feature per county, feature id = GEOID as text (five characters, leading zeros kept). Coordinates are rounded to 2 decimals
(about 1 km) to keep the file small. The zip is read in memory; nothing is extracted to disk.
Usage: python -I scripts/make_boundaries.py
"""
import json, struct, zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
zf = zipfile.ZipFile(HERE / "data_raw" / "cb_2023_us_county_20m_2026-12-01.zip")
shp = zf.read("cb_2023_us_county_20m.shp")
dbf = zf.read("cb_2023_us_county_20m.dbf")
nrec, hlen, rlen = struct.unpack("<IHH", dbf[4:12])
fields, off, p = [], 1, 32
while dbf[p] != 0x0D:
    fields.append((dbf[p:p + 11].split(b"\0")[0].decode(), dbf[p + 16], off))
    off += dbf[p + 16]
    p += 32
fg = next(f for f in fields if f[0] == "GEOID")
geoids = [dbf[hlen + i * rlen + fg[2]: hlen + i * rlen + fg[2] + fg[1]].decode().strip() for i in range(nrec)]
feats, pos = [], 100
for gid in geoids:
    clen = struct.unpack(">2i", shp[pos:pos + 8])[1] * 2
    body = shp[pos + 8: pos + 8 + clen]
    pos += 8 + clen
    if struct.unpack("<i", body[:4])[0] == 0:
        continue
    nparts, npts = struct.unpack("<2i", body[36:44])
    parts = list(struct.unpack(f"<{nparts}i", body[44:44 + 4 * nparts])) + [npts]
    pts = np.frombuffer(body, dtype="<f8", count=2 * npts, offset=44 + 4 * nparts).reshape(-1, 2).round(2)
    polys = []
    for a, b in zip(parts[:-1], parts[1:]):
        ring = pts[a:b]
        area = 0.5 * np.sum(ring[:-1, 0] * ring[1:, 1] - ring[1:, 0] * ring[:-1, 1])
        if area < 0 or not polys:          # shapefile outer rings run clockwise
            polys.append([ring.tolist()])
        else:
            polys[-1].append(ring.tolist())
    geom = {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}
    feats.append({"type": "Feature", "id": gid, "properties": {}, "geometry": geom})
out = HERE / "data_clean" / "county_boundaries.geojson"
out.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")), encoding="utf-8")
print(f"{len(feats)} counties, {out.stat().st_size / 1e6:.2f} MB; all ids 5 characters: {all(len(f['id']) == 5 for f in feats)}")
