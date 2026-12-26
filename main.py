# 音声参照
#  guiから実行
#  音源をテキストに変換(voice_rm)
#  変換したデータをAIに投げる
#  出力

import voice_rm as vr
import gemini_api as gemini_llm
import openai_api as openai_llm

# GUIのドロップダウン表示名 -> (プロバイダ, モデルID)
MODELS: dict[str, tuple[str, str]] = {
    "GPT-6.3 Astra": ("openai", "gpt-6.3-astra"),
    "gpt-6-luna": ("openai", "gpt-6-luna"),
    "gemini 4 hydrogen": ("gemini", "gemini-4-hydrogen"),
    "gemini 4 Helium": ("gemini", "gemini-4-helium"),
}


# AIで要約した出力ファイル(md)の保存
def save(file_path: str, content: str) -> None:
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


# guiから受け取りvoice処理
def mainf(
    audio_path: str,
    output_path: str,
    model_name: str = "gemini 4 Helium",
    api_key: str | None = None,
) -> None:
    if model_name not in MODELS:
        raise ValueError(f"未対応のモデルです: {model_name}")

    provider, model_id = MODELS[model_name]
    generate_voice = vr.main(audio_path)

    if provider == "openai":
        result_text = openai_llm.chatgpt(generate_voice, model=model_id, api_key=api_key)
    elif provider == "gemini":
        result_text = gemini_llm.gemini(generate_voice, model=model_id, api_key=api_key)
    else:
        raise ValueError(f"未対応のプロバイダです: {provider}")

    save(output_path, result_text)
