# 同じ写真を2つのタブで共有させ、ファイルを小さくする（見た目・中身は変わらない）。
# 使い方: python3 -I dedupe_media.py 入力.xlsx 出力.xlsx
import hashlib
import re
import sys
import zipfile

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
canon, dup = {}, {}
for n in zin.namelist():
    if n.startswith("xl/media/"):
        h = hashlib.sha256(zin.read(n)).hexdigest()
        if h in canon:
            dup[n] = canon[h]
        else:
            canon[h] = n
print("media", len(canon) + len(dup), "unique", len(canon), "dropped", len(dup))

with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        n = info.filename
        if n in dup:
            continue
        data = zin.read(n)
        if n.startswith("xl/drawings/_rels/") and n.endswith(".rels"):
            s = data.decode("utf-8")
            for d, c in dup.items():
                dn, cn = d.split("/")[-1], c.split("/")[-1]
                s = re.sub(rf'(Target="[^"]*/media/){re.escape(dn)}"', rf'\g<1>{cn}"', s)
            data = s.encode("utf-8")
        if n == "[Content_Types].xml":
            s = data.decode("utf-8")
            for d in dup:
                s = s.replace(f'<Override PartName="/{d}"', '<Override PartName="/__removed__"')
                s = re.sub(r'<Override PartName="/__removed__"[^>]*/>', "", s)
            data = s.encode("utf-8")
        zout.writestr(info, data)

# 残った参照がすべて存在するか確認
z = zipfile.ZipFile(dst)
names = set(z.namelist())
missing = []
for n in names:
    if n.startswith("xl/drawings/_rels/"):
        for t in re.findall(r'Target="([^"]+)"', z.read(n).decode()):
            path = "xl/" + t.replace("../", "") if t.startswith("../") else t.lstrip("/")
            if path not in names:
                missing.append((n, t))
print("missing refs:", missing)
