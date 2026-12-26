import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def chatgpt(prompt: str, model: str, api_key: str | None = None) -> str:
    key = (api_key or "").strip() or os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError(
            "OpenAI APIキーが設定されていません。GUIに入力するか、環境変数 OPENAI_API_KEY を設定してください。"
        )

    client = OpenAI(api_key=key)
    response = client.responses.create(
        model=model,
        input=f"""以下の文章は文字起こしをしたデータです。
この文字起こしをした文章を5要素に分けて整理・要約しマークダウンとして生成してください。
*がある項目は必須*のない項目は文字起こしをしたデータから柔軟に項目を追加してよい
構成
- * 議題
- * 会議をした日程
- * 会議内容や意見
- 役割(会議の話にあれば)
- * 次回の予定など日程

文字起こし文章
- {prompt}
""",
    )
    return response.output_text
