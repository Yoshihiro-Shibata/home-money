import pandas as pd
import os
import shutil
import datetime
import glob
import re


def main():
    # 設定
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_dir = os.path.join(base_dir, "file")
    old_dir = os.path.join(base_dir, "old")

    # 1. fileにあるcsvファイルの名前を今日の日付にリネームする
    today = datetime.date.today()
    today_str = today.strftime("%Y-%m-%d")

    csv_files = glob.glob(os.path.join(file_dir, "*.csv"))

    if not csv_files:
        print("fileディレクトリにCSVファイルが見つかりません。")
        return

    # 複数のファイルがある場合は最初の1つを処理対象とする（要件に合わせて調整）
    original_csv_path = csv_files[0]
    renamed_csv_name = f"{today_str}.csv"
    renamed_csv_path = os.path.join(file_dir, renamed_csv_name)

    # 既に同名のファイルが存在する場合の考慮（上書きするか、エラーにするか）
    # ここではそのままリネーム（上書き）します
    if os.path.exists(renamed_csv_path) and original_csv_path != renamed_csv_path:
        os.remove(renamed_csv_path)

    os.rename(original_csv_path, renamed_csv_path)
    print(f"ファイルをリネームしました: {renamed_csv_path}")

    # データ読み込み
    # エンコーディングの自動判別（簡易的）
    encodings = ["cp932", "utf-8", "shift_jis"]
    df = None
    for enc in encodings:
        try:
            df = pd.read_csv(renamed_csv_path, encoding=enc)
            print(f"読み込み成功: encoding={enc}")
            break
        except UnicodeDecodeError:
            continue

    if df is None:
        print(
            "CSVファイルの読み込みに失敗しました。エンコーディングを確認してください。"
        )
        return

    # 2. 内容の＠、@、@など、アットマークを記す記号をすべて統一してください（正規化）数字も全角に統一してください。
    def normalize_text(text):
        if not isinstance(text, str):
            return str(text) if pd.notna(text) else ""

        # アットマークの統一 (全角＠に統一)
        # 正規表現で様々なアットマークと思われる記号を全角＠に置換
        text = re.sub(r"[@＠]", "＠", text)
        # CSVの仕様で先頭にシングルクォートがついている場合などのクリーニング（必要に応じて）
        # ここでは単純に文字としての置換を行います

        # 数字の全角統一
        table = str.maketrans(
            {
                "0": "０",
                "1": "１",
                "2": "２",
                "3": "３",
                "4": "４",
                "5": "５",
                "6": "６",
                "7": "７",
                "8": "８",
                "9": "９",
            }
        )
        text = text.translate(table)

        return text

    # 内容カラムが存在するか確認
    if "内容" not in df.columns:
        print("CSVに「内容」カラムが存在しません。")
        return

    df["内容"] = df["内容"].apply(normalize_text)

    # 3. 内容に「＠祥士弘」「＠奏南」「＠二人」「＠２人」と記載されている行を抽出してください。
    keywords = ["＠祥士弘", "＠奏南", "＠二人", "＠２人"]
    # 正規表現用にパイプで結合
    pattern = "|".join(keywords)

    # 抽出
    filtered_df = df[df["内容"].str.contains(pattern, na=False)].copy()

    # 4. ３列のデータフレームを作成してください。カラム名は左から、内容、祥士弘、奏南です。
    result_data = []

    # 5. 抽出したデータフレームに関して処理
    for index, row in filtered_df.iterrows():
        content = row["内容"]
        date = row["日付"]
        amount = row["金額（円）"]

        # 金額の数値化（カンマ除去など）
        try:
            if isinstance(amount, str):
                amount = float(amount.replace(",", ""))
            else:
                amount = float(amount)
        except ValueError:
            amount = 0

        # 符号を反転 (負の数を正の数へ)
        positive_amount = -1 * amount

        sho_val = 0
        kana_val = 0

        has_sho = "＠祥士弘" in content
        has_kana = "＠奏南" in content
        has_two = "＠二人" in content or "＠２人" in content

        # 判定ロジック
        if has_two:
            # 二人の場合は等分
            split_amount = positive_amount / 2
            sho_val = split_amount
            kana_val = split_amount
        elif has_sho and has_kana:
            # 両方記載されている場合も等分
            split_amount = positive_amount / 2
            sho_val = split_amount
            kana_val = split_amount
        elif has_sho:
            # 祥士弘のみ
            sho_val = positive_amount
        elif has_kana:
            # 奏南のみ
            kana_val = positive_amount

        # 新しいフレームの内容列には「日付_内容」という形で入力
        new_content = f"{date}_{content}"

        result_data.append({"内容": new_content, "祥士弘": sho_val, "奏南": kana_val})

    result_df = pd.DataFrame(result_data, columns=["内容", "祥士弘", "奏南"])

    print("\n--- 作成されたデータフレーム ---")
    print(result_df)

    # 7. 終了後、fileに残っているcsvファイルは、oldディレクトリに新しいディレクトリ（名前は日付でOK）を作成し、そこに移動させてください。
    target_old_dir = os.path.join(old_dir, today_str)
    os.makedirs(target_old_dir, exist_ok=True)

    # 結果をCSVとして保存
    result_csv_name = f"result_{today_str}.csv"
    result_csv_path = os.path.join(target_old_dir, result_csv_name)
    result_df.to_csv(result_csv_path, index=False, encoding="cp932")
    print(f"結果を保存しました: {result_csv_path}")

    shutil.move(renamed_csv_path, os.path.join(target_old_dir, renamed_csv_name))
    print(
        f"処理済みファイルを移動しました: {os.path.join(target_old_dir, renamed_csv_name)}"
    )


if __name__ == "__main__":
    main()
