# 語音轉文字 AI 助手

一個功能完整的語音轉文字工具，具備說話者識別與 AI 智能分析功能，並提供現代化的圖形介面。

## 功能特色

### 核心功能
- 🎙️ **高準確度語音辨識** - 使用 OpenAI Whisper 模型
- 👥 **說話者識別** - 使用 Pyannote.audio 自動辨識不同說話者
- 🌏 **多語言支援** - 支援中文、英文等多種語言
- ⏱️ **時間戳記** - 自動標記每段對話的時間點
- 🚀 **GPU 加速** - 支援 CUDA GPU 加速處理

### UI 介面
- 🎨 **現代化圖形介面** - 使用 tkinter 打造的美觀易用介面
- 📊 **即時進度顯示** - 清楚顯示處理進度與狀態
- 📁 **檔案管理** - 直觀的檔案選擇與輸出設定
- 🔑 **API 金鑰管理** - 集中管理所有 API 金鑰

### AI 分析
- 🤖 **Gemini AI 分析** - 自動分析會議內容並產生摘要
- 📋 **智能摘要** - 提取會議重點、決議事項和待辦事項
- 💡 **深度洞察** - AI 提供額外觀察和建議

### 輸出格式範例
```
SPEAKER_00 [00:00:02]: 今天天氣真好
SPEAKER_01 [00:00:05]: 對阿
SPEAKER_00 [00:00:07]: 要出去玩嗎
SPEAKER_02 [00:00:10]: 我們去海邊好不好
```

## 安裝步驟

### 1. 系統需求
- Python 3.11+
- (可選) NVIDIA GPU with CUDA 12.4+ 支援，用於加速處理

### 2. 安裝必要套件

使用 requirements.txt 安裝:
```bash
pip install -r requirements.txt
```

或手動安裝所有套件:
```bash
# 核心套件
pip install openai-whisper pyannote.audio soundfile pydub

# PyTorch (GPU 版本)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# AI 分析
pip install google-genai

# FFmpeg (用於音訊處理)
pip install ffmpeg-python
```

### 3. 設定 API 金鑰

在專案目錄下建立 `api_key.json` 檔案:
```json
{
    "gemini_Key": "your_gemini_api_key_here",
    "Hugging_face_key": "your_huggingface_token_here"
}
```

#### 取得 Hugging Face Token
說話者辨識功能需要 Hugging Face token:
1. 前往 https://huggingface.co/ 註冊帳號
2. 接受 pyannote 使用條款: https://huggingface.co/pyannote/speaker-diarization-3.1
3. 取得 token: https://huggingface.co/settings/tokens
4. 將 token 填入 `api_key.json` 的 `Hugging_face_key` 欄位

#### 取得 Gemini API Key
AI 分析功能需要 Google Gemini API:
1. 前往 https://ai.google.dev/
2. 申請 Gemini API 金鑰
3. 將金鑰填入 `api_key.json` 的 `gemini_Key` 欄位

## 使用方式

### 方法一: 圖形介面 (推薦)

啟動 UI 介面:
```bash
python ui.py
```

使用步驟:
1. 啟動後會看到現代化的圖形介面
2. (可選) 在 API 設定區域確認 HuggingFace Token
3. 點擊「選擇檔案」選擇要轉換的音訊檔案
4. 點擊「開始轉換」進行語音辨識
5. 查看即時進度與轉換結果
6. 點擊「AI 分析」使用 Gemini AI 分析會議內容

### 方法二: 命令列使用

直接指定檔案執行:
```bash
python voiceDetect.py path/to/your/audio.mp3
```

或執行後選擇檔案:
```bash
python voiceDetect.py
```

### 方法三: 程式碼整合

```python
from voiceDetect import VoiceToTextConverter
from aiAnalyze import AIAnalyzer

# 建立轉換器（會自動從 api_key.json 讀取 token）
converter = VoiceToTextConverter()

# 轉換音檔
result = converter.transcribe_audio(
    audio_file="conversation.wav",
    output_file="transcript.txt"
)

print(result)

# 使用 AI 分析結果
analyzer = AIAnalyzer()
analysis = analyzer.analyze_meeting(result)
print(analysis)
```

## 支援的音訊格式

- 🎵 WAV
- 🎵 MP3
- 🎵 M4A
- 🎵 FLAC
- 🎵 OGG
- 🎵 AAC
- 🎵 WMA
- 🎵 其他 FFmpeg 支援的格式

## 進階設定

### Whisper 模型選擇

程式預設使用 `base` 模型，可在 [voiceDetect.py:44](voiceDetect.py#L44) 修改:

```python
self.whisper_model = whisper.load_model("base", device=self.device)
```

可選擇的模型:
- `tiny`: 最快，準確度較低 (~39M 參數)
- `base`: 平衡速度與準確度 (~74M 參數) ⭐ 預設
- `small`: 較準確 (~244M 參數)
- `medium`: 更準確但較慢 (~769M 參數)
- `large`: 最準確但最慢 (~1550M 參數)

### 語言設定

在 [voiceDetect.py:125](voiceDetect.py#L125) 可修改語言:

```python
result = self.whisper_model.transcribe(
    audio_file,
    language="zh",  # "zh" 中文, "en" 英文, None 自動偵測
    task="transcribe"
)
```

### GPU 加速

程式會自動偵測並使用 CUDA GPU：
- 有 GPU: 自動使用 CUDA 加速
- 無 GPU: 自動切換到 CPU 模式

查看使用的裝置，會在轉換開始時顯示:
```
Using device: cuda  # 或 cpu
```

## 專案結構

```
voice/
├── ui.py                   # 圖形使用者介面（主程式）
├── voiceDetect.py         # 語音辨識核心模組
├── aiAnalyze.py           # AI 分析模組
├── api_key.json           # API 金鑰設定檔
├── requirements.txt       # Python 套件相依性
└── README.md             # 說明文件
```

## 注意事項

- ⚡ 首次執行會下載 Whisper 模型 (約 150MB-3GB，視模型大小而定)
- 🔐 API 金鑰請妥善保管，不要上傳到公開的版本控制系統
- 🌐 說話者辨識需要網路連線和 Hugging Face token
- 🚀 GPU 可大幅加速處理速度（建議使用）
- ⏱️ 建議音檔長度不要太長（單次處理建議 < 30 分鐘）
- 💾 轉換結果會自動儲存為 `原檔名_transcript.txt`

## 常見問題

### Q: 沒有 GPU 可以使用嗎？
A: 可以！程式會自動偵測，沒有 GPU 會使用 CPU 模式，但處理速度會較慢。

### Q: 可以不使用說話者辨識嗎？
A: 可以。在 UI 中將 HuggingFace Token 留空，或在 `api_key.json` 中不設定 `Hugging_face_key`，程式會跳過說話者辨識，僅進行語音轉文字。

### Q: AI 分析功能是否必要？
A: 不是必要的。如果不需要 AI 分析，可以不設定 Gemini API Key，仍可正常使用語音辨識功能。

### Q: 支援即時語音辨識嗎？
A: 目前版本僅支援音訊檔案處理，不支援即時串流辨識。

### Q: 轉換很慢怎麼辦？
A: 可以嘗試：
- 使用更小的 Whisper 模型（如 `tiny` 或 `small`）
- 使用 GPU 加速
- 將長音檔分割成較短的段落

### Q: 辨識準確度不高怎麼辦？
A: 可以嘗試：
- 使用更大的 Whisper 模型（如 `medium` 或 `large`）
- 確保音訊品質良好（清晰、無雜訊）
- 正確設定語言參數

## 技術架構

- **語音辨識**: OpenAI Whisper
- **說話者辨識**: pyannote.audio 3.1
- **AI 分析**: Google Gemini 2.0 Flash
- **深度學習框架**: PyTorch (CUDA 12.4+)
- **圖形介面**: tkinter
- **音訊處理**: pydub, soundfile, FFmpeg

## 授權

本專案使用的主要套件授權:
- Whisper: MIT License
- Pyannote.audio: MIT License
- Google Generative AI: Apache License 2.0

## 貢獻

歡迎提交 Issue 或 Pull Request！

## 更新日誌

### v2.0 (最新)
- ✨ 新增現代化圖形介面
- 🤖 整合 Gemini AI 分析功能
- 🚀 新增 GPU 自動偵測與加速
- 🔑 集中式 API 金鑰管理
- 📊 即時進度顯示
- 🎨 美化 UI 設計

### v1.0
- 🎙️ 基礎語音辨識功能
- 👥 說話者識別功能
- ⏱️ 時間戳記標註
