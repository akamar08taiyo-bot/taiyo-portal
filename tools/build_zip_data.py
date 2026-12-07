#!/usr/bin/env python3
"""書類送付状作成（soufujo）の郵便番号データを作る。

日本郵便の郵便番号データ（KEN_ALL）を、posuto（PyPI・MIT）が整えた
postaldata.db から読み、soufujo/zip/ に都道府県ごとの JSON を書き出す。
事業所の個別郵便番号は入れない（住所の郵便番号だけ）。

更新のしかた（日本郵便のデータは毎月末に更新される）:

    pip download posuto --no-deps -d /tmp/posuto
    python3 tools/build_zip_data.py /tmp/posuto/posuto-*.whl

書き出すもの:
  soufujo/zip/index.json  … 版・都道府県名・郵便番号の上3桁→都道府県・都道府県ごとの市区町村
  soufujo/zip/01.json〜47.json … {"p":都道府県名, "c":[[市区町村, [[郵便番号, 町域, 注記?], ...]], ...]}
    注記 "*" … 以下に掲載がない場合（市区町村の代表の番号）
    注記 "#" … 市区町村名の次に番地がくる場合
    それ以外 … 日本郵便のかっこ書き（例 "1〜19丁目"、"丁目"、"大字"、"その他"）
"""
import json
import os
import re
import sqlite3
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'soufujo', 'zip')

PREFS = ['北海道', '青森県', '岩手県', '宮城県', '秋田県', '山形県', '福島県', '茨城県', '栃木県', '群馬県',
         '埼玉県', '千葉県', '東京都', '神奈川県', '新潟県', '富山県', '石川県', '福井県', '山梨県', '長野県',
         '岐阜県', '静岡県', '愛知県', '三重県', '滋賀県', '京都府', '大阪府', '兵庫県', '奈良県', '和歌山県',
         '鳥取県', '島根県', '岡山県', '広島県', '山口県', '徳島県', '香川県', '愛媛県', '高知県', '福岡県',
         '佐賀県', '長崎県', '熊本県', '大分県', '宮崎県', '鹿児島県', '沖縄県']


def open_db(src):
    """posuto の whl か postaldata.db のパスを受け取り、sqlite の接続を返す。"""
    if src.endswith('.whl'):
        tmp = tempfile.mkdtemp()
        with zipfile.ZipFile(src) as zf:
            zf.extract('posuto/postaldata.db', tmp)
        src = os.path.join(tmp, 'posuto', 'postaldata.db')
    return sqlite3.connect('file:%s?mode=ro' % src, uri=True)


def version_of(src):
    m = re.search(r'posuto-([0-9.]+)', os.path.basename(src))
    return m.group(1) if m else ''


def row_of(rec):
    zipcode = rec['postal_code']
    city = rec['city']
    town = rec['neighborhood'] or ''
    note = rec.get('note') or ''
    if note == '以下に掲載がない場合':
        town, note = '', '*'
    elif town and city.endswith(town):
        # 「○○村の次に番地がくる場合」→ posuto では町域が市区町村名になる
        town, note = '', '#'
    return zipcode, int(rec['jisx0402'][:2]), city, town, note


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    db = open_db(src)
    prefs = {}   # code -> {city: [rows]}（順番は日本郵便のデータの順）
    prefix = {}  # 上3桁 -> set(都道府県コード)
    for (data,) in db.execute('select data from postal_data order by rowid'):
        base = json.loads(data)
        for rec in [base] + list(base.get('alternates') or []):
            zipcode, code, city, town, note = row_of(rec)
            if PREFS[code - 1] != rec['prefecture']:
                raise SystemExit('都道府県コードが合いません: %s' % zipcode)
            row = [zipcode, town] + ([note] if note else [])
            rows = prefs.setdefault(code, {}).setdefault(city, [])
            if row not in rows:
                rows.append(row)
            prefix.setdefault(zipcode[:3], set()).add(code)

    os.makedirs(OUT, exist_ok=True)
    total = 0
    for code in range(1, 48):
        cities = prefs[code]
        body = {'p': PREFS[code - 1], 'c': [[city, rows] for city, rows in cities.items()]}
        total += sum(len(rows) for rows in cities.values())
        with open(os.path.join(OUT, '%02d.json' % code), 'w', encoding='utf-8') as f:
            json.dump(body, f, ensure_ascii=False, separators=(',', ':'))
            f.write('\n')
    index = {
        'v': version_of(src),
        'p': PREFS,
        'z': {k: sorted(v) for k, v in sorted(prefix.items())},
        'c': {'%02d' % code: list(prefs[code].keys()) for code in range(1, 48)},
    }
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print('rows', total, 'prefixes', len(prefix), '->', OUT)


if __name__ == '__main__':
    main()
