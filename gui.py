import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk
from dotenv import load_dotenv
import main as mn

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent

ENV_PATH = APP_DIR / ".env"
load_dotenv(ENV_PATH)
PROVIDER_ENV_KEYS = {
    "openai": "OPENAI_API_KEY",
    "gemini": "GOOGLE_API",
}


class VoiceEncoderGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Voice Encoder")
        self.root.geometry("620x380")
        self.root.minsize(520, 360)

        self.audio_path_var = tk.StringVar(value="未選択")
        self.output_path_var = tk.StringVar(value="未選択")
        self.model_var = tk.StringVar(value=next(iter(mn.MODELS)))
        self.api_key_var = tk.StringVar(value="")
        self.show_key_var = tk.BooleanVar(value=False)
        self.error_var = tk.StringVar(value="")

        self._audio_path: str = ""
        self._output_path: str = ""

        self._build_ui()

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)

        # 音源系ファイルの参照先
        ttk.Label(frame, text="音源系ファイルの参照先").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        audio_label = ttk.Label(
            frame,
            textvariable=self.audio_path_var,
            relief="sunken",
            anchor="w",
            padding=(6, 4),
        )
        audio_label.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(frame, text="参照開始", command=self.select_audio_file).grid(
            row=1, column=1, sticky="ew"
        )

        # マークダウンファイルの保存先
        ttk.Label(frame, text="マークダウンファイルの保存先").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(14, 4)
        )
        output_label = ttk.Label(
            frame,
            textvariable=self.output_path_var,
            relief="sunken",
            anchor="w",
            padding=(6, 4),
        )
        output_label.grid(row=3, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(frame, text="参照開始", command=self.select_output_file).grid(
            row=3, column=1, sticky="ew"
        )

        # モデル選択
        ttk.Label(frame, text="使用モデル").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(14, 4)
        )
        model_combo = ttk.Combobox(
            frame,
            textvariable=self.model_var,
            values=list(mn.MODELS.keys()),
            state="readonly",
        )
        model_combo.grid(row=5, column=0, columnspan=2, sticky="ew")

        # APIキー入力（マスク表示・.env への保存に対応）
        ttk.Label(frame, text="APIキー（空欄の場合は .env / 環境変数を使用）").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(14, 4)
        )
        key_frame = ttk.Frame(frame)
        key_frame.grid(row=7, column=0, columnspan=2, sticky="ew")
        key_frame.columnconfigure(0, weight=1)

        self.api_key_entry = ttk.Entry(
            key_frame,
            textvariable=self.api_key_var,
            show="*",
        )
        self.api_key_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Checkbutton(
            key_frame,
            text="表示",
            variable=self.show_key_var,
            command=self._toggle_api_key_visibility,
        ).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(
            key_frame,
            text=".envに保存",
            command=self.save_api_key,
        ).grid(row=0, column=2)

        # 変換開始ボタン
        ttk.Button(frame, text="変換開始", command=self.on_convert).grid(
            row=8, column=0, columnspan=2, pady=(20, 10), ipadx=20, ipady=4
        )

        # エラーの表示
        error_label = ttk.Label(
            frame,
            textvariable=self.error_var,
            foreground="red",
            anchor="w",
            wraplength=560,
        )
        error_label.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(4, 0))

    def _toggle_api_key_visibility(self) -> None:
        self.api_key_entry.config(show="" if self.show_key_var.get() else "*")

    def save_api_key(self) -> None:
        api_key = self.api_key_var.get().strip()
        if not api_key:
            self.error_var.set("エラー: 保存するAPIキーを入力してください。")
            return
        if "\n" in api_key or "\r" in api_key:
            self.error_var.set("エラー: APIキーに改行を含めることはできません。")
            return

        model_name = self.model_var.get()
        if model_name not in mn.MODELS:
            self.error_var.set(f"エラー: 未対応のモデルです: {model_name}")
            return

        provider, _ = mn.MODELS[model_name]
        env_key = PROVIDER_ENV_KEYS[provider]

        try:
            lines: list[str] = []
            if ENV_PATH.exists():
                lines = ENV_PATH.read_text(encoding="utf-8").splitlines()

            updated = False
            new_lines: list[str] = []
            for line in lines:
                if line.startswith(f"{env_key}="):
                    new_lines.append(f"{env_key}={api_key}")
                    updated = True
                else:
                    new_lines.append(line)
            if not updated:
                new_lines.append(f"{env_key}={api_key}")

            ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
            os.chmod(ENV_PATH, 0o600)
            os.environ[env_key] = api_key
            self.api_key_var.set("")
            self.error_var.set(f"{env_key} を .env に保存しました（パーミッション 600）。")
        except Exception as e:
            message = str(e).replace(api_key, "***")
            self.error_var.set(f"エラー: .env の保存に失敗しました: {message}")

    def select_audio_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="音源ファイルを選択",
            filetypes=[
                ("音源ファイル", "*.wav *.mp3 *.m4a *.flac *.ogg *.aac *.wma"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if file_path:
            self._audio_path = file_path
            self.audio_path_var.set(file_path)
            self.error_var.set("")

    def select_output_file(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="マークダウンファイルの保存先を選択",
            defaultextension=".md",
            filetypes=[
                ("Markdownファイル", "*.md"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if file_path:
            self._output_path = file_path
            self.output_path_var.set(file_path)
            self.error_var.set("")

    def on_convert(self) -> None:
        if not self._audio_path:
            self.error_var.set("エラー: 音源ファイルを選択してください。")
            return
        if not os.path.isfile(self._audio_path):
            self.error_var.set("エラー: 指定された音源ファイルが見つかりません。")
            return
        if not self._output_path:
            self.error_var.set("エラー: マークダウンファイルの保存先を選択してください。")
            return

        self.error_var.set("")
        api_key = self.api_key_var.get().strip() or None
        try:
            mn.mainf(
                self._audio_path,
                self._output_path,
                model_name=self.model_var.get(),
                api_key=api_key,
            )
        except Exception as e:
            # エラーメッセージにAPIキーが含まれないようマスクする
            message = str(e)
            if api_key:
                message = message.replace(api_key, "***")
            self.error_var.set(f"エラー: {message}")


def main() -> None:
    root = tk.Tk()
    root.title("自動文字起こし")
    VoiceEncoderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
