# チラシ表面の営業所名・担当者を変えたコピーを作り、再計算後に表と裏の連絡先を確かめる。
# 使い方: python3 -I footer_test.py 完成ファイル テスト用フォルダ recalc.pyのパス
import json, os, shutil, subprocess, sys
from openpyxl import load_workbook

SRC, TEST, RECALC = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(TEST, exist_ok=True)
FRONT = {"単位数あり": 38, "単位数なし": 32}
BACK = {"単位数あり": 57, "単位数なし": 51}
cases = [
    # (名前, {タブ: (営業所名のセル, 担当者, 携帯)}, 単位数{No: 値})
    ("a_yahatanishi_kurume", {"単位数あり": ("太陽シルバーサービス株式会社 八幡西営業所", "山田 太郎", "090-1111-2222"),
                               "単位数なし": ("太陽シルバーサービス株式会社 久留米営業所", None, None)}, {1: 320}),
    ("b_default", {}, {}),
]
for name, edits, units in cases:
    dst = os.path.join(TEST, name + ".xlsx")
    shutil.copy(SRC, dst)
    wb = load_workbook(dst)
    for tab, (office, staff, mobile) in edits.items():
        ws, f = wb[tab], FRONT[tab]
        ws[f"B{f}"] = office
        if staff: ws[f"K{f + 1}"] = staff
        if mobile: ws[f"M{f + 1}"] = mobile
    for no, v in units.items():
        wb["単位数入力"].cell(6 + no, 5, v)
    wb.save(dst)
    res = json.loads(subprocess.run(["python3", RECALC, dst, "90"], capture_output=True, text=True).stdout)
    print("==", name, res["status"], res["total_errors"])
    wb = load_workbook(dst, data_only=True)
    for tab in FRONT:
        ws = wb[tab]
        print("  [", tab, "] 単位数A9:", ws["A9"].value if tab == "単位数あり" else "-")
        rows = []
        for r0 in (FRONT[tab], BACK[tab]):
            rows.append([ws[f"{c}{r0 + d}"].value for d in (0, 1) for c in ("B", "K", "M")])
        front_disp = [ws[f"{c}{FRONT[tab] + d}"] for d in (0, 1) for c in ("B", "K", "M")]
        shown = [(c.number_format.split('"')[1] if c.number_format.startswith('"') else "") + str(c.value) for c in front_disp]
        print("     表（表示）:", shown)
        print("     裏:", rows[1])
        print("     裏と一致:", shown == rows[1])
    dvs = [(t, [str(d.sqref) for d in load_workbook(dst)[t].data_validations.dataValidation]) for t in FRONT]
    print("  入力規則:", dvs)
