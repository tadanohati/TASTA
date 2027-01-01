# TASTA v 1.5
### 音声ファイルを文字起こしし xlsx 形式で保存するアプリケーション
<img width="682" height="536" alt="Screenshot From 2027-01-01 13-06-07" src="https://github.com/user-attachments/assets/55c637ce-a1b1-48fc-b573-afaf277b74cd" />

### 各種機能説明
  - 文字起こしをする録音データの指定
     - 音楽ファイルの指定:wav mp3に対応しています
  - 文字起こしをしたデータを生成AIによって xlsx（WBS 形式・色付け／列幅調整あり）に変換したデータの保存先
  - 文字起こしデータを生成AIで変換するために使うAIモデルの指定
    - 対応モデル [ Gemini 4 Hydrogen Gemini 4 Helium GPT 6.3 Astra GPT 6 luna ]
  - 生成AIのAPI Keyを入力 (環境変数保存です)
    - OpenAI : [https://openai.com/ja-JP/index/openai-api/]
    - Gemini AI Studio : [https://aistudio.google.com/welcome]
  - 進捗状況で各段階を表示
    - 1 文字起こし 2 文字起こし完了し生成中 3 生成完了

  ※注意 フロントエンドはGemini 4 Heliumを使用しています
