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
        contents=f"""以下の文章は文字起こしをしたデータです。
この文字起こしをした文章を5要素に分けて整理・要約しマークダウンとして生成してください。
構成
- 議題
- 会議をした日程
- 会議にて決定した内容や意見(会議の話にあれば追加し柔軟に追加してok)
- 役割(会議の話にあれば)
- 次回の予定など日程

文字起こし文章
- {prompt}
""",
    )
    return response.text
