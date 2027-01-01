import os
from dotenv import load_dotenv
from google import genai
load_dotenv()
    
def gemini(prompt: str, model: str = "gemini-4-helium", api_key: str | None = None) -> str:
    key = (
        (api_key or "").strip()
        or os.getenv("GOOGLE_API")
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )
    if not key:
        raise ValueError(
            "Gemini APIキーが設定されていません。GUIに入力するか、環境変数 GOOGLE_API / GEMINI_API_KEY を設定してください。"
        )

    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=model,
        contents="""あなたはプロジェクト管理およびWBS作成の専門家です。

                    以下の文字起こしテキストを分析し、タスク情報をCSV形式で出力してください。

                    ## CSVカラム
                        - カラムのカラーは#a4c2f4に指定

                    id,task,assignee,start_date,end_date,progress,status

                    ## 各項目のルール

                    - id：WBS用の一意な階層型ID（例：1.0、1.1、1.1.1）
                        - idは太字にし中央寄りにしてください
                        - 小数点のない数値の列のカラー#efefef
                    - task：具体的な作業内容
                        - 列のサイズを文字数あたりで調整してください
                    - assignee：担当者。不明な場合は空欄
                    - start_date：開始日。YYYY-MM-DD形式。不明な場合は空欄
                    - end_date：終了日。YYYY-MM-DD形式。不明な場合は空欄
                    - progress：進捗率。0～100の整数。不明な場合は0
                    - status：未着手、進行中、完了、保留のいずれか
                        - 未着手は#ffd966 進行中は#b6d7a8 保留は#d5a6bd

                    ## 分析ルール

                    1. 文字起こしから具体的なタスクを抽出する。
                    2. 大きな作業は小さな作業単位に分解する。
                    3. WBSの階層構造を維持する。
                    4. 重複するタスクは統合する。
                    5. 発言から確認できない担当者や日付を推測しない。
                    6. 未確定の提案はステータスを「保留」にする。
                    7. タスクが存在しない場合はヘッダーのみ出力する。
                    8. 親タスクと子タスクを区別する。
                    9. CSVとして正しく読み込めるよう、必要に応じてフィールドをダブルクォーテーションで囲む。
                    10. フィールド内のダブルクォーテーションはCSV仕様に従ってエスケープする。

                    ## 出力ルール

                    - CSV以外の文章を出力しない。
                    - Markdownのコードブロックで囲まない。
                    - 文字コードはUTF-8を想定する。
                    - すべての行でカラム数を統一する。
                    - カラムの順番を変更しない。

                    ## 文字起こしテキスト
            """ + prompt,
    )
    return response.text
