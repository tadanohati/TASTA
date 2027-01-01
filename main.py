# 音声参照
#  guiから実行
#  音源をテキストに変換(voice_rm)
#  変換したデータをAIに投げる
#  出力
from collections.abc import Callable
import csv
import io
import unicodedata
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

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

HEADER_FILL = PatternFill(start_color="A4C2F4", end_color="A4C2F4", fill_type="solid")
TOP_LEVEL_FILL = PatternFill(start_color="EFEFEF", end_color="EFEFEF", fill_type="solid")
STATUS_FILLS: dict[str, PatternFill] = {
    "未着手": PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid"),
    "進行中": PatternFill(start_color="B6D7A8", end_color="B6D7A8", fill_type="solid"),
    "保留": PatternFill(start_color="D5A6BD", end_color="D5A6BD", fill_type="solid"),
}


def _strip_code_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    return stripped


def _display_width(value: str) -> int:
    width = 0
    for ch in value:
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F", "A") else 1
    return width


def _parse_cell_value(col_name: str, raw: str) -> int | str:
    value = raw.strip()
    if col_name == "progress" and value.isdigit():
        return int(value)
    return value


def save_xlsx(file_path: str, csv_content: str) -> None:
    cleaned = _strip_code_fence(csv_content)
    rows = list(csv.reader(io.StringIO(cleaned)))

    wb = Workbook()
    ws = wb.active
    ws.title = "WBS"

    if not rows:
        wb.save(file_path)
        return

    headers = [h.strip().lower() for h in rows[0]]
    id_col = headers.index("id") + 1 if "id" in headers else 1
    status_col = headers.index("status") + 1 if "status" in headers else None

    for row_idx, row in enumerate(rows, start=1):
        is_header = row_idx == 1
        id_value = row[id_col - 1].strip() if len(row) >= id_col else ""
        is_top_level = (not is_header) and id_value.isdigit()

        for col_idx, raw_val in enumerate(row, start=1):
            col_name = headers[col_idx - 1] if col_idx - 1 < len(headers) else ""
            cell_value = raw_val.strip() if is_header else _parse_cell_value(col_name, raw_val)
            cell = ws.cell(row=row_idx, column=col_idx, value=cell_value)
            # 数式インジェクション対策: 文字列先頭が = + - @ の場合は文字列型に固定
            if isinstance(cell_value, str) and cell_value.startswith(("=", "+", "-", "@")):
                cell.data_type = "s"

            if is_header:
                cell.fill = HEADER_FILL
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                if is_top_level:
                    cell.fill = TOP_LEVEL_FILL
                if col_idx == id_col:
                    cell.font = Font(bold=True)
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                if status_col is not None and col_idx == status_col:
                    status_fill = STATUS_FILLS.get(str(cell_value))
                    if status_fill is not None:
                        cell.fill = status_fill

    # 列幅を文字数に応じて自動調整
    max_cols = max(len(r) for r in rows)
    for col_idx in range(1, max_cols + 1):
        max_len = 0
        for row in rows:
            if col_idx - 1 < len(row):
                max_len = max(max_len, _display_width(str(row[col_idx - 1])))
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 10), 60)

    wb.save(file_path)


# AIで要約した出力ファイル(xlsx / csv)の保存
def save(file_path: str, content: str) -> None:
    if Path(file_path).suffix.lower() == ".xlsx":
        save_xlsx(file_path, content)
    else:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(_strip_code_fence(content))


# guiから受け取りvoice処理
def mainf(
    audio_path: str,
    output_path: str,
    model_name: str = "gemini 4 Helium",
    api_key: str | None = None,
    on_progress: Callable[[str, float], None] | None = None,
) -> None:
    if model_name not in MODELS:
        raise ValueError(f"未対応のモデルです: {model_name}")

    def report(stage: str, progress: float) -> None:
        if on_progress is not None:
            on_progress(stage, progress)

    provider, model_id = MODELS[model_name]

    report("文字起こし", 0.1)
    generate_voice = vr.main(audio_path)

    report("生成", 0.55)
    if provider == "openai":
        result_text = openai_llm.chatgpt(generate_voice, model=model_id, api_key=api_key)
    elif provider == "gemini":
        result_text = gemini_llm.gemini(generate_voice, model=model_id, api_key=api_key)
    else:
        raise ValueError(f"未対応のプロバイダです: {provider}")

    save(output_path, result_text)
    report("完了", 1.0)
