import os
import sys
import threading
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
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

STAGES = ("文字起こし", "生成", "完了")


class VoiceEncoderGUI:
    def __init__(self, root: ctk.CTk) -> None:
        self.root = root
        self.root.title("自動文字起こし - Voice Encoder")
        self.root.geometry("680x500")
        self.root.minsize(580, 460)

        self.audio_path_var = ctk.StringVar(value="未選択")
        self.output_path_var = ctk.StringVar(value="未選択")
        self.model_var = ctk.StringVar(value=next(iter(mn.MODELS)))
        self.api_key_var = ctk.StringVar(value="")
        self.show_key_var = ctk.BooleanVar(value=False)
        self.status_var = ctk.StringVar(value="待機中")
        self.message_var = ctk.StringVar(value="")

        self._audio_path: str = ""
        self._output_path: str = ""
        self._is_running: bool = False
        self._stage_labels: dict[str, ctk.CTkLabel] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self.root, corner_radius=12)
        container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        container.grid_columnconfigure(0, weight=1)

        # 音源系ファイルの参照先
        ctk.CTkLabel(
            container,
            text="音源系ファイルの参照先",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 4))

        ctk.CTkLabel(
            container,
            textvariable=self.audio_path_var,
            anchor="w",
            fg_color=("gray85", "gray20"),
            corner_radius=6,
            height=34,
            padx=10,
        ).grid(row=1, column=0, sticky="ew", padx=(20, 10))

        self.audio_btn = ctk.CTkButton(
            container,
            text="参照開始",
            width=110,
            command=self.select_audio_file,
        )
        self.audio_btn.grid(row=1, column=1, sticky="e", padx=(0, 20))

        # xlsxの保存先
        ctk.CTkLabel(
            container,
            text=".xlsxの保存先",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=20, pady=(14, 4))

        ctk.CTkLabel(
            container,
            textvariable=self.output_path_var,
            anchor="w",
            fg_color=("gray85", "gray20"),
            corner_radius=6,
            height=34,
            padx=10,
        ).grid(row=3, column=0, sticky="ew", padx=(20, 10))

        self.output_btn = ctk.CTkButton(
            container,
            text="参照開始",
            width=110,
            command=self.select_output_file,
        )
        self.output_btn.grid(row=3, column=1, sticky="e", padx=(0, 20))

        # モデル選択
        ctk.CTkLabel(
            container,
            text="使用モデル",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=20, pady=(14, 4))

        self.model_menu = ctk.CTkOptionMenu(
            container,
            variable=self.model_var,
            values=list(mn.MODELS.keys()),
            height=34,
        )
        self.model_menu.grid(row=5, column=0, columnspan=2, sticky="ew", padx=20)

        # APIキー入力（マスク表示・.env への保存に対応）
        ctk.CTkLabel(
            container,
            text="APIキー（空欄の場合は .env / 環境変数を使用）",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=6, column=0, columnspan=2, sticky="w", padx=20, pady=(14, 4))

        key_frame = ctk.CTkFrame(container, fg_color="transparent")
        key_frame.grid(row=7, column=0, columnspan=2, sticky="ew", padx=20)
        key_frame.grid_columnconfigure(0, weight=1)

        self.api_key_entry = ctk.CTkEntry(
            key_frame,
            textvariable=self.api_key_var,
            show="*",
            height=34,
            placeholder_text="APIキーを入力",
        )
        self.api_key_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkCheckBox(
            key_frame,
            text="表示",
            variable=self.show_key_var,
            width=60,
            command=self._toggle_api_key_visibility,
        ).grid(row=0, column=1, padx=(0, 10))

        self.save_key_btn = ctk.CTkButton(
            key_frame,
            text=".envに保存",
            width=110,
            command=self.save_api_key,
        )
        self.save_key_btn.grid(row=0, column=2)

        # 変換開始ボタン
        self.convert_btn = ctk.CTkButton(
            container,
            text="変換開始",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.on_convert,
        )
        self.convert_btn.grid(row=8, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 14))

        # 進行状況バー（文字起こし -> 生成 -> 完了）
        progress_frame = ctk.CTkFrame(container, fg_color=("gray88", "gray17"), corner_radius=8)
        progress_frame.grid(row=9, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 8))
        progress_frame.grid_columnconfigure(0, weight=1)

        header_frame = ctk.CTkFrame(progress_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_frame,
            text="進行状況",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header_frame,
            textvariable=self.status_var,
            font=ctk.CTkFont(size=12),
            text_color=("gray30", "gray75"),
            anchor="e",
        ).grid(row=0, column=1, sticky="e")

        self.progress_bar = ctk.CTkProgressBar(progress_frame, height=14, corner_radius=7)
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=14)
        self.progress_bar.set(0.0)

        steps_frame = ctk.CTkFrame(progress_frame, fg_color="transparent")
        steps_frame.grid(row=2, column=0, sticky="ew", padx=14, pady=(8, 10))
        steps_frame.grid_columnconfigure((0, 2, 4), weight=1)

        for idx, stage in enumerate(STAGES):
            label = ctk.CTkLabel(
                steps_frame,
                text=stage,
                font=ctk.CTkFont(size=12),
                text_color=("gray45", "gray55"),
            )
            label.grid(row=0, column=idx * 2)
            self._stage_labels[stage] = label

            if idx < len(STAGES) - 1:
                ctk.CTkLabel(
                    steps_frame,
                    text="→",
                    font=ctk.CTkFont(size=12),
                    text_color=("gray50", "gray50"),
                ).grid(row=0, column=idx * 2 + 1)

        # エラー / 完了メッセージ
        self.message_label = ctk.CTkLabel(
            container,
            textvariable=self.message_var,
            text_color="#ef4444",
            anchor="w",
            justify="left",
            wraplength=580,
        )
        self.message_label.grid(row=10, column=0, columnspan=2, sticky="ew", padx=20, pady=(4, 16))

    def _set_message(self, text: str, is_error: bool = False) -> None:
        self.message_label.configure(text_color="#ef4444" if is_error else "#22c55e")
        self.message_var.set(text)

    def _update_progress_ui(self, active_stage: str | None, progress: float, status_text: str) -> None:
        self.progress_bar.set(max(0.0, min(1.0, progress)))
        self.status_var.set(status_text)

        active_index = STAGES.index(active_stage) if active_stage in STAGES else -1
        for idx, stage in enumerate(STAGES):
            label = self._stage_labels[stage]
            if active_stage == "完了":
                label.configure(
                    text_color="#22c55e",
                    font=ctk.CTkFont(size=12, weight="bold"),
                )
            elif idx < active_index:
                label.configure(
                    text_color="#22c55e",
                    font=ctk.CTkFont(size=12, weight="bold"),
                )
            elif idx == active_index:
                label.configure(
                    text_color="#3b82f6",
                    font=ctk.CTkFont(size=12, weight="bold"),
                )
            else:
                label.configure(
                    text_color=("gray45", "gray55"),
                    font=ctk.CTkFont(size=12, weight="normal"),
                )

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.audio_btn.configure(state=state)
        self.output_btn.configure(state=state)
        self.model_menu.configure(state=state)
        self.save_key_btn.configure(state=state)
        self.convert_btn.configure(state=state)

    def _toggle_api_key_visibility(self) -> None:
        self.api_key_entry.configure(show="" if self.show_key_var.get() else "*")

    def save_api_key(self) -> None:
        api_key = self.api_key_var.get().strip()
        if not api_key:
            self._set_message("エラー: 保存するAPIキーを入力してください。", is_error=True)
            return
        if "\n" in api_key or "\r" in api_key:
            self._set_message("エラー: APIキーに改行を含めることはできません。", is_error=True)
            return

        model_name = self.model_var.get()
        if model_name not in mn.MODELS:
            self._set_message(f"エラー: 未対応のモデルです: {model_name}", is_error=True)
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
            self._set_message(f"{env_key} を .env に保存しました（パーミッション 600）。", is_error=False)
        except Exception as e:
            message = str(e).replace(api_key, "***")
            self._set_message(f"エラー: .env の保存に失敗しました: {message}", is_error=True)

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
            self._set_message("")

    def select_output_file(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="xlsxの保存先を選択",
            defaultextension=".xlsx",
            filetypes=[
                ("xlsx", "*.xlsx"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if file_path:
            self._output_path = file_path
            self.output_path_var.set(file_path)
            self._set_message("")

    def on_convert(self) -> None:
        if self._is_running:
            return
        if not self._audio_path:
            self._set_message("エラー: 音源ファイルを選択してください。", is_error=True)
            return
        if not os.path.isfile(self._audio_path):
            self._set_message("エラー: 指定された音源ファイルが見つかりません。", is_error=True)
            return
        if not self._output_path:
            self._set_message("エラー: xlsxの保存先を選択してください。", is_error=True)
            return

        self._is_running = True
        self._set_controls_enabled(False)
        self._set_message("")
        self._update_progress_ui("文字起こし", 0.05, "処理を開始しています...")

        audio_path = self._audio_path
        output_path = self._output_path
        model_name = self.model_var.get()
        api_key = self.api_key_var.get().strip() or None

        def on_progress(stage: str, progress: float) -> None:
            status = "完了" if stage == "完了" else f"{stage}中..."
            self.root.after(0, self._update_progress_ui, stage, progress, status)

        def worker() -> None:
            try:
                mn.mainf(
                    audio_path,
                    output_path,
                    model_name=model_name,
                    api_key=api_key,
                    on_progress=on_progress,
                )
            except Exception as e:
                # エラーメッセージにAPIキーが含まれないようマスクする
                message = str(e)
                if api_key:
                    message = message.replace(api_key, "***")
                self.root.after(0, self._on_convert_error, message)
            else:
                self.root.after(0, self._on_convert_success)

        threading.Thread(target=worker, daemon=True).start()

    def _on_convert_success(self) -> None:
        self._is_running = False
        self._set_controls_enabled(True)
        self._update_progress_ui("完了", 1.0, "完了")
        self._set_message("変換が完了しました。", is_error=False)

    def _on_convert_error(self, message: str) -> None:
        self._is_running = False
        self._set_controls_enabled(True)
        self.status_var.set("エラー")
        self._set_message(f"エラー: {message}", is_error=True)


def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    VoiceEncoderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
