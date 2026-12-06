---
name: taiyo-soufujo
description: 太陽ポータルの「書類送付状作成」アプリ（soufujo/index.html）を使う・直す。送付状の作成、発行元の営業所の切り替え、口座振替依頼書の書き方ページの更新。「送付状」「FAX送付状」「書類を送る」「口座振替依頼書の書き方」「発行元の営業所」と言われたら使う。
---

# 書類送付状アプリ（soufujo）

- 場所：リポジトリ taiyo-portal の `soufujo/index.html`（1ファイルのHTMLアプリ、約110KB）。
- 発行元の営業所は全19営業所。営業所情報はこのファイルの中にあり、taiyo-office-master の `offices.md` と同じであること。
- 主な処理：宛先名（recipientName）、担当者名（personName）、日付（todayValue / formatDate）、郵便番号（formatZip）、レイアウト（currentLayout）、保存・読込（save / load、ブラウザ保存）。
- 口座振替依頼書の書き方ページ（kz-title）も同じファイルにある。
- 直したら、ブラウザで開いて「営業所を切り替える→宛先を入れる→印刷プレビュー」まで確かめる（Playwrightでスクリーンショット）。
- 営業所の住所・番号を直したときは、チラシ（taiyo-flyer-excel）の営業所マスタも同じに直す。
- コミット・プッシュは利用者に頼まれたときだけ。
