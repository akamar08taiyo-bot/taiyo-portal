# 歩行器・住宅改修・特定福祉用具チラシ（両面）を、1つのExcelに「単位数あり」「単位数なし」のタブで入れる。
# 使い方: python3 -I build_walker.py 元のチラシ.xlsx 出力フォルダ
#  - チラシ表面の連絡先の営業所名のセルで、19営業所から選ぶと、住所・TEL・FAXと裏面の連絡先が切り替わる
#  - 担当者名・携帯番号は、チラシ表面のセルを直接書き換える（裏面は表面と同じものを表示）
#  - 「単位数あり」タブだけ、各商品名の下に「〇〇 単位／月」を出す（値は「単位数入力」シート）
import copy
import math
import os
import sys
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.drawing.image import Image
from openpyxl.worksheet.pagebreak import Break
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.cell_range import MultiCellRange
from openpyxl.worksheet.datavalidation import DataValidation

SRC, OUTDIR = sys.argv[1], sys.argv[2]
BASE = "歩行器・住宅改修・特定福祉用具チラシ"

FONT = "BIZ UDPゴシック"
NAVY = "00466580"        # チラシの帯の色
NAVY_TEXT = "00294760"   # チラシの見出し文字の色
CREAM = "00F8F2EA"       # 商品名の箱の色
UNIT_TEXT = "00A8522A"   # 単位数の文字（テラコッタを濃くした色）
INPUT = "00FFF2A8"       # 入力してほしいセル（前回のベッドのチラシと同じ黄色）
AUTO = "00E6EAEB"        # 自動で表示されるセル
LINE = Side(style="thin", color="00B7C3CC")
BOX = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)

# 全19営業所。ポータル（書類送付状アプリ）の登録情報と同じもの。
OFFICES = [
    ("小倉営業所", "802-0011", "福岡県北九州市小倉北区重住3丁目11-21", "093-952-1616", "093-952-1627"),
    ("小倉南営業所", "800-0226", "福岡県北九州市小倉南区田原新町1丁目3-34", "093-474-5670", "093-474-5671"),
    ("八幡西営業所", "807-0815", "福岡県北九州市八幡西区本城東2丁目4-8", "093-603-3512", "093-601-3593"),
    ("八幡東営業所", "805-0033", "福岡県北九州市八幡東区山路松尾町14-6", "093-654-8515", "093-654-8516"),
    ("行橋営業所", "824-0043", "福岡県行橋市大字流末1327番地", "0930-26-9640", "0930-26-9641"),
    ("田川営業所", "826-0042", "福岡県田川市大字川宮1200番地", "0947-44-1895", "0947-44-2372"),
    ("飯塚営業所", "820-0081", "福岡県飯塚市枝国510番地7", "0948-52-6360", "0948-52-6362"),
    ("福岡南営業所", "816-0912", "福岡県大野城市御笠川2丁目10-15", "092-504-9810", "092-504-9811"),
    ("福岡西営業所", "814-0032", "福岡県福岡市早良区小田部4丁目11-31", "092-833-0131", "092-833-0132"),
    ("福岡東営業所", "812-0064", "福岡県福岡市東区松田3丁目25-2", "092-627-1150", "092-627-1151"),
    ("久留米営業所", "838-0141", "福岡県小郡市小郡97番地19　オフィスパレア小郡Ⅰ（2号室＋3号室）", "0942-72-8822", "0942-72-8833"),
    ("大牟田営業所", "837-0924", "福岡県大牟田市大字歴木446-1", "0944-59-1488", "0944-59-1481"),
    ("佐賀営業所", "849-0937", "佐賀県佐賀市鍋島5丁目4-15", "0952-34-1224", "0952-34-1225"),
    ("長崎営業所", "851-0122", "長崎県長崎市界2丁目2番4号", "095-834-0535", "095-834-0536"),
    ("大村営業所", "856-0844", "長崎県大村市溝陸町643-1", "0957-49-6222", "0957-49-6333"),
    ("壱岐営業所", "811-5117", "長崎県壱岐市郷ノ浦町田中触1078", "0920-47-9005", "0920-47-9006"),
    ("熊本営業所", "862-0945", "熊本県熊本市東区画図町大字下無田1432-22", "096-377-7630", "096-377-7631"),
    ("熊本北営業所", "861-5517", "熊本県熊本市北区鶴羽田1丁目10番7号", "096-341-5765", "096-341-5766"),
    ("大分営業所", "870-0953", "大分県大分市下郡東1-4-35", "097-504-8001", "097-504-8002"),
]
DEFAULT_OFFICE = "行橋営業所"
TAB_ARI = "単位数あり"
TAB_NASHI = "単位数なし"
UNITS_SHEET = "単位数入力"
UNIT_BLANK = "（　　　）単位／月"   # 単位数が空欄のときの表示（下線はExcelで欠けるので括弧にする）

COMPANY = "太陽シルバーサービス株式会社 "
BLANK = "　"   # 担当者名・携帯番号の空欄（見出しの文字を表示させるため全角スペース1つ）
OFFICE_FIRST = 6
OFFICE_LAST = OFFICE_FIRST + len(OFFICES) - 1

NAME_ROWS = [8, 12, 16, 20, 24, 28]   # 元のチラシで商品名が並ぶ行
UNIT_ROW_HEIGHT = 11.5
NAME_ROW_HEIGHT_ONE_LINE = 18.0       # 単位数ありの版で、1行の商品名の行を少し詰める

# A4縦の印刷できる高さ（pt）。上下の余白を引き、少しゆとりを残す。
PRINTABLE = 841.89 - 72 * (0.2583333333333334 + 0.15) - 8


def font(size=11, bold=False, color="00000000"):
    return Font(name=FONT, size=size, bold=bold, color=color)


def fill(rgb):
    return PatternFill("solid", fgColor=rgb)


def wrap(h="left", v="center"):
    return Alignment(horizontal=h, vertical=v, wrap_text=True)


# ---------------------------------------------------------------- 行の挿入
def insert_row(ws, idx, height):
    """idx の行の前に1行入れる。写真・結合・行の高さ・改ページも一緒にずらす。"""
    last = ws.max_row
    heights = {r: ws.row_dimensions[r].height for r in range(1, last + 1)}
    ws.insert_rows(idx)
    for r in range(last + 1, idx, -1):
        ws.row_dimensions[r].height = heights.get(r - 1)
    ws.row_dimensions[idx].height = height
    ranges = []
    for mr in ws.merged_cells.ranges:
        if mr.min_row >= idx:
            mr.shift(row_shift=1)
        ranges.append(mr)
    ws.merged_cells = MultiCellRange(ranges)
    for im in ws._images:
        if im.anchor._from.row + 1 >= idx:   # _from.row は0始まり
            im.anchor._from.row += 1
    for brk in ws.row_breaks.brk:
        if brk.id >= idx:
            brk.id += 1


def row_merges(ws, row):
    """その行だけで閉じている結合セル（左端の列番号→右端の列番号）。"""
    out = {}
    for mr in ws.merged_cells.ranges:
        if mr.min_row == row and mr.max_row == row:
            out[mr.min_col] = mr.max_col
    return out


def find_cells(ws, prefix):
    return [c for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and c.value.startswith(prefix)]


# ---------------------------------------------------------------- 商品一覧
def read_products(ws):
    """商品名の行から、分類と商品名を左から順に読む（単位数シート用）。"""
    products = []
    for nr in NAME_ROWS:
        merges = row_merges(ws, nr)
        head = row_merges(ws, nr - 2)
        for col in range(1, ws.max_column + 1):
            v = ws.cell(nr, col).value
            if not isinstance(v, str) or not v.strip():
                continue
            # 見出し（2行上）のうち、この列を含むもの
            cat = ""
            for c1, c2 in head.items():
                if c1 <= col <= c2:
                    cat = ws.cell(nr - 2, c1).value or ""
            if nr == 8:
                cat = "人気シリーズ／" + cat
            cat = cat.split("　｜")[0]
            products.append(dict(row=nr, col=col, last_col=merges.get(col, col),
                                 name=v.replace("\n", " "), cat=cat))
    return products


# ---------------------------------------------------------------- シート作成
def title_block(ws, title, lines):
    ws["B2"] = title
    ws["B2"].font = font(15, True, NAVY_TEXT)
    for i, t in enumerate(lines):
        c = ws.cell(3 + i, 2, t)
        c.font = font(11)
        c.alignment = Alignment(vertical="center")


def header(ws, row, labels, first_col=2):
    for i, t in enumerate(labels):
        c = ws.cell(row, first_col + i, t)
        c.font = font(11, True, "00FFFFFF")
        c.fill = fill(NAVY)
        c.alignment = wrap("center")
        c.border = BOX


def make_office_sheet(wb):
    ws = wb.create_sheet("営業所マスタ")
    title_block(ws, "営業所マスタ（全19営業所）", [
        "チラシ表面の連絡先で、営業所名のセルを選ぶと▼が出て、ここの19営業所から選べます。選んだ営業所の住所・TEL・FAXが表示されます。",
        "住所や番号が変わったときは、黄色のセルを書き換えてください。G列（チラシの表示）は自動です。",
    ])
    header(ws, 5, ["営業所名", "郵便番号", "住所", "TEL", "FAX", "チラシの表示（自動）"])
    for i, rec in enumerate(OFFICES):
        r = OFFICE_FIRST + i
        for j, v in enumerate(rec):
            c = ws.cell(r, 2 + j, v)
            c.font = font(11, j == 0)
            c.fill = fill(INPUT)
            c.border = BOX
            c.alignment = Alignment(vertical="center")
        g = ws.cell(r, 7, f'="{COMPANY}"&B{r}')
        g.font = font(11)
        g.fill = fill(AUTO)
        g.border = BOX
        g.alignment = Alignment(vertical="center")
        ws.row_dimensions[r].height = 18
    r = OFFICE_LAST + 2
    ws.cell(r, 2, "出典：太陽ポータルの書類送付状アプリに登録している営業所情報（2026年11月26日時点）。").font = font(10, color="00516779")
    ws.cell(r + 1, 2, "住所が長い営業所は、チラシの連絡先欄で文字が自動で小さくなります。").font = font(10, color="00516779")
    for col, w in zip("ABCDEFG", (2, 16, 12, 64, 15, 15, 44)):
        ws.column_dimensions[col].width = w
    ws.sheet_view.showGridLines = False
    return ws


def make_units_sheet(wb, products):
    ws = wb.create_sheet(UNITS_SHEET)
    title_block(ws, "単位数の入力（黄色のセルに入力してください）", [
        f"ここに入力した単位数は、「{TAB_ARI}」タブの表面で、各商品名の下に「〇〇 単位／月」と表示されます。",
        "入力例：320（数字だけ）→「320 単位／月」。「245〜320」のように文字で入れても「245〜320 単位／月」と表示されます。",
        f"空欄の商品は「{UNIT_BLANK}」と表示されます。「{TAB_NASHI}」タブには単位数は出ません。",
    ])
    header(ws, 6, ["No", "分類", "商品名（チラシの表記）", "単位数（1か月）", "メモ"])
    first = 7
    for i, p in enumerate(products):
        r = first + i
        vals = [i + 1, p["cat"], p["name"], None, None]
        for j, v in enumerate(vals):
            c = ws.cell(r, 2 + j, v)
            c.border = BOX
            c.font = font(11, j == 2)
            c.alignment = Alignment(horizontal="center" if j in (0, 3) else "left", vertical="center")
            if j >= 3:
                c.fill = fill(INPUT)
        ws.cell(r, 5).number_format = "#,##0"
        ws.row_dimensions[r].height = 18
        p["unit_cell"] = f"'{UNITS_SHEET}'!$E${r}"
    for col, w in zip("ABCDEFG", (2, 6, 40, 30, 16, 36)):
        ws.column_dimensions[col].width = w
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "B7"
    return ws


# ---------------------------------------------------------------- チラシの連絡先
def wire_contacts(ws):
    """表面の連絡先の営業所名を一覧から選べるようにし、住所・TEL・FAXと裏面をそれに合わせる。
    担当者名・携帯番号は空欄で渡し、各担当者が表面のセルに自分で入力する（裏面は表面を表示）。
    「担当者 」「担当携帯 」の文字はセルの表示形式で付けるので、名前・番号だけ入力すればよい。"""
    office_cells = sorted(find_cells(ws, COMPANY.strip()), key=lambda c: c.row)
    assert len(office_cells) == 2, [c.coordinate for c in office_cells]
    front, back = office_cells[0].row, office_cells[1].row

    def col_of(row, prefix):
        cells = [c for c in find_cells(ws, prefix) if c.row == row]
        assert len(cells) == 1, (row, prefix)
        return cells[0].column_letter

    tel_c, fax_c = col_of(front, "TEL "), col_of(front, "FAX ")
    staff_c, mob_c = col_of(front + 1, "担当者 "), col_of(front + 1, "担当携帯 ")
    key = f"$B${front}"
    m = f"MATCH({key},'営業所マスタ'!$G${OFFICE_FIRST}:$G${OFFICE_LAST},0)"

    def pick(col):
        return f"INDEX('営業所マスタ'!${col}${OFFICE_FIRST}:${col}${OFFICE_LAST},{m})"

    # 表面：営業所名は一覧から選ぶ（今の文字のまま）。住所・TEL・FAXは自動。
    ws[f"B{front + 1}"] = f'=IFERROR("〒"&{pick("C")}&" "&{pick("D")},"")'
    ws[f"{tel_c}{front}"] = f'="TEL "&IFERROR({pick("E")}&"","")'
    ws[f"{fax_c}{front}"] = f'="FAX "&IFERROR({pick("F")}&"","")'
    dv = DataValidation(type="list", formula1=f"'営業所マスタ'!$G${OFFICE_FIRST}:$G${OFFICE_LAST}",
                        allow_blank=False, showErrorMessage=True,
                        errorTitle="営業所", error="▼の一覧から営業所を選んでください。",
                        showInputMessage=True, promptTitle="営業所を選ぶ",
                        prompt="▼を押して19営業所から選ぶと、住所・TEL・FAXと裏面の連絡先も切り替わります。")
    dv.add(key.replace("$", ""))
    ws.add_data_validation(dv)

    # 表面：担当者名・携帯番号は空欄（全角スペース1つ）。見出しは表示形式で付ける。
    labels = {staff_c: "担当者 ", mob_c: "担当携帯 "}
    prompts = {staff_c: ("担当者名", "自分の名前だけ入力します（例：山田 太郎）。「担当者」の文字は自動で付きます。裏面にも同じ名前が出ます。"),
               mob_c: ("担当携帯", "携帯電話の番号を入力します（例：090-1234-5678）。「担当携帯」の文字は自動で付きます。裏面にも同じ番号が出ます。")}
    for col, label in labels.items():
        c = ws[f"{col}{front + 1}"]
        c.value = BLANK
        c.number_format = f'"{label}"@'
        title, text = prompts[col]
        tip = DataValidation(allow_blank=True, showInputMessage=True, promptTitle=title, prompt=text)
        tip.add(f"{col}{front + 1}")
        ws.add_data_validation(tip)

    # 裏面：表面と同じものを表示
    ws[f"B{back}"] = f"={key}"
    ws[f"B{back + 1}"] = f"=$B${front + 1}"
    for col in (tel_c, fax_c):
        ws[f"{col}{back}"] = f"=${col}${front}"
    for col, label in labels.items():
        ws[f"{col}{back + 1}"] = f'="{label}"&${col}${front + 1}'

    # 住所などが長い営業所でも枠からはみ出さないよう、縮小して全体を表示
    for r in (front, front + 1, back, back + 1):
        for col in ("B", tel_c, fax_c, staff_c, mob_c):
            c = ws[f"{col}{r}"]
            if c.value is None:
                continue
            al = c.alignment
            c.alignment = Alignment(horizontal=al.horizontal, vertical=al.vertical, shrink_to_fit=True)
    return front, back


# ---------------------------------------------------------------- 単位数の行
def add_unit_rows(ws, products):
    style_src = ws.cell(NAME_ROWS[0], 1)
    # 下の行から入れると、上の行の番号がずれない
    for nr in sorted(NAME_ROWS, reverse=True):
        insert_row(ws, nr + 1, UNIT_ROW_HEIGHT)
    shift = {nr: i for i, nr in enumerate(sorted(NAME_ROWS))}   # 自分より上に入った行の数
    for p in products:
        name_row = p["row"] + shift[p["row"]]
        unit_row = name_row + 1
        if p["last_col"] > p["col"]:
            ws.merge_cells(start_row=unit_row, start_column=p["col"], end_row=unit_row, end_column=p["last_col"])
        ref = p["unit_cell"]
        c = ws.cell(unit_row, p["col"])
        c.value = (f'=IF({ref}="","{UNIT_BLANK}",IF(ISNUMBER({ref}),TEXT({ref},"#,##0")&" 単位／月",'
                   f'IF(ISNUMBER(SEARCH("単位",{ref})),{ref}&"",{ref}&" 単位／月")))')
        c.font = Font(name=FONT, size=8, bold=True, color=UNIT_TEXT)
        c.fill = fill(CREAM)
        c.alignment = Alignment(horizontal="center", vertical="center", shrink_to_fit=True)
        # 商品名の文字の位置は元のまま（2行の名前が写真に隠れないように）
        n = ws.cell(name_row, p["col"])
        if "\n" not in str(n.value):
            ws.row_dimensions[name_row].height = NAME_ROW_HEIGHT_ONE_LINE
    assert style_src is not None


def fit_scale(ws, last_row):
    brk = ws.row_breaks.brk[0].id
    page1 = sum(ws.row_dimensions[r].height or 15 for r in range(1, brk + 1))
    page2 = sum(ws.row_dimensions[r].height or 15 for r in range(brk + 1, last_row + 1))
    scale = min(96, math.floor(PRINTABLE / max(page1, page2) * 100))
    ws.page_setup.scale = scale
    return page1, page2, scale


def copy_flyer(wb, ws, title):
    """チラシのシートを、写真・改ページ・表示設定ごと複製する（openpyxlの複製は写真を写さない）。"""
    new = wb.copy_worksheet(ws)
    new.title = title
    for im in ws._images:
        data = im._data()          # 読むと元の画像のファイルが閉じるので、元にも新しい写しを渡す
        im.ref = BytesIO(data)
        pic = Image(BytesIO(data))
        pic.width, pic.height = im.width, im.height
        pic.anchor = copy.deepcopy(im.anchor)
        new.add_image(pic)
    for brk in ws.row_breaks.brk:
        new.row_breaks.append(Break(id=brk.id))
    new.sheet_view.showGridLines = ws.sheet_view.showGridLines
    new.print_options.horizontalCentered = ws.print_options.horizontalCentered
    new.page_setup.orientation = ws.page_setup.orientation
    new.page_setup.paperSize = ws.page_setup.paperSize
    new.page_setup.scale = ws.page_setup.scale
    return new


def finish_flyer(ws):
    wire_contacts(ws)
    last = ws.max_row
    ws.print_area = f"A1:P{last}"
    page1, page2, scale = fit_scale(ws, last)
    print(f"  {ws.title}: rows {last} page1 {page1:.1f} page2 {page2:.1f} scale {scale} pics {len(ws._images)}")


def build_one_file():
    """単位数あり・なしを1つのファイルに入れ、タブで切り替える。"""
    wb = load_workbook(SRC)
    ari = wb["両面チラシ"]
    products = read_products(ari)
    assert len(products) == 30, len(products)
    nashi = copy_flyer(wb, ari, TAB_NASHI)      # 行を足す前に複製する
    ari.title = TAB_ARI
    units = make_units_sheet(wb, products)
    office = make_office_sheet(wb)
    add_unit_rows(ari, products)
    finish_flyer(ari)
    finish_flyer(nashi)
    ari.sheet_properties.tabColor = "CE8550"
    nashi.sheet_properties.tabColor = "466580"
    wb._sheets = [ari, nashi, units, office]
    for s in wb.worksheets:
        s.sheet_view.tabSelected = s is ari
        if s not in (ari, nashi):   # 補助のシートは、印刷するなら横向き・横1ページ
            s.page_setup.orientation = "landscape"
            s.page_setup.paperSize = 9
            s.page_setup.fitToWidth = 1
            s.page_setup.fitToHeight = 0
            s.sheet_properties.pageSetUpPr.fitToPage = True
    wb.active = 0
    name = f"{BASE}（単位数あり・なし）.xlsx"
    path = os.path.join(OUTDIR, name)
    wb.save(path)
    print(name, "sheets", wb.sheetnames)
    return path


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    build_one_file()
