# -*- coding: utf-8 -*-
"""
Voice to Text Converter GUI
使用 tkinter 建立的圖形介面版本
"""

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import os
import sys
import io
import json
from voiceDetect import VoiceToTextConverter
from aiAnalyze import AIAnalyzer


def load_api_keys():
    """從 api_key.json 載入 API 金鑰"""
    config_path = os.path.join(os.path.dirname(__file__), 'api_key.json')
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 找不到 {config_path}，使用預設值")
        return {}


class PrintRedirector(io.StringIO):
    """重定向 print 輸出到 UI"""
    def __init__(self, text_widget, tag=None):
        super().__init__()
        self.text_widget = text_widget
        self.tag = tag

    def write(self, string):
        if string.strip():  # 忽略空白行
            self.text_widget.insert(tk.END, string)
            if self.tag:
                last_line = self.text_widget.index("end-2c linestart")
                self.text_widget.tag_add(self.tag, last_line, "end-1c")
            self.text_widget.see(tk.END)
            self.text_widget.update()
        return len(string)

    def flush(self):
        pass


class VoiceToTextGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🎙️ 語音轉文字轉換器")
        self.root.geometry("1000x750")
        self.root.resizable(True, True)

        # 設定視窗背景顏色 - 白色
        self.root.configure(bg='#ffffff')

        # 設定樣式
        self.style = ttk.Style()
        self.style.theme_use('clam')

        # 自訂樣式 - 現代化配色
        self.setup_custom_styles()

        # 載入 API 金鑰
        api_keys = load_api_keys()

        # 變數
        self.audio_file_path = tk.StringVar()
        self.output_file_path = tk.StringVar()
        self.hf_token = tk.StringVar(value=api_keys.get('Hugging_face_key', ''))
        self.is_processing = False
        self.converter = None
        self.transcription_result = ""  # 儲存轉錄結果

        # AI 分析相關變數
        self.selected_text_file = tk.StringVar()
        self.selected_rule = tk.StringVar()
        self.current_page = "main"  # 'main' 或 'ai_analysis'

        self.setup_ui()

    def setup_custom_styles(self):
        """設定自訂樣式"""
        # 按鈕樣式 - 主要按鈕（綠色）
        self.style.configure('Primary.TButton',
                           foreground='white',
                           background='#4CAF50',
                           font=('Microsoft YaHei UI', 10, 'bold'),
                           borderwidth=0,
                           focuscolor='none',
                           padding=10)
        self.style.map('Primary.TButton',
                      background=[('active', '#45a049'), ('disabled', '#cccccc')])

        # 按鈕樣式 - 危險按鈕（紅色）
        self.style.configure('Danger.TButton',
                           foreground='white',
                           background='#f44336',
                           font=('Microsoft YaHei UI', 10, 'bold'),
                           borderwidth=0,
                           focuscolor='none',
                           padding=10)
        self.style.map('Danger.TButton',
                      background=[('active', '#da190b'), ('disabled', '#cccccc')])

        # 按鈕樣式 - 次要按鈕（藍色）
        self.style.configure('Secondary.TButton',
                           foreground='white',
                           background='#2196F3',
                           font=('Microsoft YaHei UI', 10, 'bold'),
                           borderwidth=0,
                           focuscolor='none',
                           padding=10)
        self.style.map('Secondary.TButton',
                      background=[('active', '#0b7dda')])

        # 按鈕樣式 - 中性按鈕（灰色）
        self.style.configure('Neutral.TButton',
                           foreground='#333333',
                           background='#e0e0e0',
                           font=('Microsoft YaHei UI', 10),
                           borderwidth=0,
                           focuscolor='none',
                           padding=10)
        self.style.map('Neutral.TButton',
                      background=[('active', '#d0d0d0')])

        # LabelFrame 樣式
        self.style.configure('Custom.TLabelframe',
                           background='#ffffff',
                           borderwidth=2,
                           relief='solid')
        self.style.configure('Custom.TLabelframe.Label',
                           font=('Microsoft YaHei UI', 10, 'bold'),
                           foreground='#333333',
                           background='#ffffff')

        # Frame 樣式
        self.style.configure('Custom.TFrame',
                           background='#ffffff')

        # Entry 樣式
        self.style.configure('Custom.TEntry',
                           fieldbackground='#ffffff',
                           borderwidth=1,
                           relief='solid')

        # Progressbar 樣式
        self.style.configure('Custom.Horizontal.TProgressbar',
                           troughcolor='#e0e0e0',
                           background='#4CAF50',
                           thickness=20)

    def setup_ui(self):
        """建立 UI 元件"""
        # 主容器 - 白色背景
        self.root.configure(bg='#ffffff')
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # 建立 Notebook (分頁控制項)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        # 建立兩個頁面 - 白色背景
        self.main_page = tk.Frame(self.notebook, bg='#ffffff', padx=20, pady=20)
        self.ai_page = tk.Frame(self.notebook, bg='#ffffff', padx=20, pady=20)

        # 加入分頁
        self.notebook.add(self.main_page, text="🎙️ 語音轉文字")
        self.notebook.add(self.ai_page, text="🤖 AI 分析")

        # 設定各頁面的 UI
        self.setup_main_page()
        self.setup_ai_page()

    def setup_main_page(self):
        """建立主頁面 (語音轉文字)"""
        main_frame = self.main_page
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)

        # === 標題 ===
        title_frame = tk.Frame(main_frame, bg='#ffffff')
        title_frame.grid(row=0, column=0, columnspan=3, pady=(0, 25), sticky=(tk.W, tk.E))

        title_label = tk.Label(
            title_frame,
            text="🎙️ 語音轉文字 AI 助手",
            font=('Microsoft YaHei UI', 20, 'bold'),
            fg='#2196F3',
            bg='#ffffff'
        )
        title_label.pack()

        subtitle_label = tk.Label(
            title_frame,
            text="支援說話者識別 & AI 智能分析",
            font=('Microsoft YaHei UI', 10),
            fg='#666666',
            bg='#ffffff'
        )
        subtitle_label.pack(pady=(5, 0))

        # === Hugging Face Token 設定 ===
        token_frame = ttk.LabelFrame(
            main_frame,
            text="🔑 API 設定 (說話者識別)",
            padding="15",
            style='Custom.TLabelframe'
        )
        token_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        token_frame.columnconfigure(1, weight=1)

        ttk.Label(
            token_frame,
            text="HuggingFace Token:",
            font=('Microsoft YaHei UI', 9),
            background='#ffffff'
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 10))

        token_entry = ttk.Entry(
            token_frame,
            textvariable=self.hf_token,
            width=50,
            show="*",
            font=('Consolas', 9)
        )
        token_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))

        show_token_btn = ttk.Button(
            token_frame,
            text="👁️ 顯示",
            command=self.toggle_token_visibility,
            width=10,
            style='Neutral.TButton'
        )
        show_token_btn.grid(row=0, column=2)
        self.token_entry = token_entry

        # === 檔案選擇區域 ===
        file_frame = ttk.LabelFrame(
            main_frame,
            text="📁 檔案選擇",
            padding="15",
            style='Custom.TLabelframe'
        )
        file_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        file_frame.columnconfigure(1, weight=1)

        # 輸入檔案
        ttk.Label(
            file_frame,
            text="🎵 音訊檔案:",
            font=('Microsoft YaHei UI', 9),
            background='#ffffff'
        ).grid(row=0, column=0, sticky=tk.W, pady=8)

        ttk.Entry(
            file_frame,
            textvariable=self.audio_file_path,
            state='readonly',
            font=('Microsoft YaHei UI', 9)
        ).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=10, pady=8)

        ttk.Button(
            file_frame,
            text="📂 選擇檔案",
            command=self.select_audio_file,
            style='Secondary.TButton'
        ).grid(row=0, column=2, padx=5, pady=8)

        # 輸出檔案
        ttk.Label(
            file_frame,
            text="📄 輸出檔案:",
            font=('Microsoft YaHei UI', 9),
            background='#ffffff'
        ).grid(row=1, column=0, sticky=tk.W, pady=8)

        ttk.Entry(
            file_frame,
            textvariable=self.output_file_path,
            state='readonly',
            font=('Microsoft YaHei UI', 9)
        ).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=10, pady=8)

        # === 控制按鈕 ===
        button_frame = tk.Frame(main_frame, bg='#ffffff')
        button_frame.grid(row=3, column=0, columnspan=3, pady=15)

        self.start_btn = ttk.Button(
            button_frame,
            text="▶️ 開始轉換",
            command=self.start_conversion,
            style='Primary.TButton'
        )
        self.start_btn.grid(row=0, column=0, padx=8)

        self.stop_btn = ttk.Button(
            button_frame,
            text="⏹️ 停止",
            command=self.stop_conversion,
            state='disabled',
            style='Danger.TButton'
        )
        self.stop_btn.grid(row=0, column=1, padx=8)

        self.clear_btn = ttk.Button(
            button_frame,
            text="🗑️ 清除結果",
            command=self.clear_output,
            style='Neutral.TButton'
        )
        self.clear_btn.grid(row=0, column=2, padx=8)

        # AI 分析功能已移到獨立分頁，此處移除按鈕

        # === 進度條 ===
        progress_frame = tk.Frame(main_frame, bg='#ffffff')
        progress_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(
            progress_frame,
            mode='determinate',
            maximum=100,
            style='Custom.Horizontal.TProgressbar'
        )
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 15))

        self.progress_label = tk.Label(
            progress_frame,
            text="0%",
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg='#4CAF50',
            bg='#ffffff',
            width=6
        )
        self.progress_label.grid(row=0, column=1)

        self.status_label = tk.Label(
            progress_frame,
            text="✓ 就緒",
            font=('Microsoft YaHei UI', 10),
            fg='#4CAF50',
            bg='#ffffff'
        )
        self.status_label.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(8, 0))

        # === 輸出區域 ===
        output_frame = ttk.LabelFrame(
            main_frame,
            text="📋 轉換結果",
            padding="15",
            style='Custom.TLabelframe'
        )
        output_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)

        self.output_text = scrolledtext.ScrolledText(
            output_frame,
            wrap=tk.WORD,
            width=80,
            height=18,
            font=('Microsoft YaHei UI', 10),
            bg='#ffffff',
            fg='#333333',
            relief='flat',
            borderwidth=0,
            padx=10,
            pady=10
        )
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # === 底部資訊 ===
        info_frame = tk.Frame(main_frame, bg='#ffffff')
        info_frame.grid(row=6, column=0, columnspan=3, pady=(5, 0))

        info_label = tk.Label(
            info_frame,
            text="💡 支援格式: WAV • MP3 • M4A • FLAC • OGG • AAC • WMA",
            font=('Microsoft YaHei UI', 9),
            fg='#999999',
            bg='#ffffff'
        )
        info_label.pack()

    def toggle_token_visibility(self):
        """切換 token 顯示/隱藏"""
        if self.token_entry['show'] == '*':
            self.token_entry['show'] = ''
        else:
            self.token_entry['show'] = '*'

    def select_audio_file(self):
        """選擇音訊檔案"""
        filename = filedialog.askopenfilename(
            title="選擇音訊檔案",
            filetypes=[
                ("音訊檔案", "*.wav *.mp3 *.m4a *.flac *.ogg *.aac *.wma"),
                ("WAV 檔案", "*.wav"),
                ("MP3 檔案", "*.mp3"),
                ("M4A 檔案", "*.m4a"),
                ("FLAC 檔案", "*.flac"),
                ("所有檔案", "*.*")
            ]
        )

        if filename:
            self.audio_file_path.set(filename)
            # 自動設定輸出檔案名稱（存到 output 資料夾）
            base_name = os.path.splitext(os.path.basename(filename))[0]
            output_dir = os.path.join(os.path.dirname(__file__), 'output')
            output_file = os.path.join(output_dir, f"{base_name}_transcript.txt")
            self.output_file_path.set(output_file)

    def log_message(self, message, color=None):
        """在輸出區域顯示訊息"""
        self.output_text.insert(tk.END, message + "\n")
        if color:
            # 為最後一行設定顏色
            last_line = self.output_text.index("end-1c linestart")
            self.output_text.tag_add(color, last_line, "end-1c")
            self.output_text.tag_config(color, foreground=color)
        self.output_text.see(tk.END)
        self.root.update()

    def update_status(self, message, color="black"):
        """更新狀態列"""
        self.status_label.config(text=message, foreground=color)
        self.root.update()

    def update_progress(self, value, text=None):
        """更新進度條
        Args:
            value: 進度值 (0-100)
            text: 可選的進度文字
        """
        self.progress['value'] = value
        if text:
            self.progress_label.config(text=text)
        else:
            self.progress_label.config(text=f"{int(value)}%")
        self.root.update()

    def start_conversion(self):
        """開始轉換"""
        if not self.audio_file_path.get():
            messagebox.showwarning("警告", "請先選擇音訊檔案！")
            return

        if not os.path.exists(self.audio_file_path.get()):
            messagebox.showerror("錯誤", "音訊檔案不存在！")
            return

        if self.is_processing:
            messagebox.showinfo("提示", "正在處理中，請稍候...")
            return

        # 在新執行緒中執行轉換，避免凍結 UI
        self.is_processing = True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.update_progress(0, "0%")

        thread = threading.Thread(target=self.run_conversion, daemon=True)
        thread.start()

    def run_conversion(self):
        """執行轉換（在背景執行緒）"""
        # 儲存原始的 stdout 和 stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr

        try:
            # 重定向 print 輸出到 UI
            sys.stdout = PrintRedirector(self.output_text)
            sys.stderr = PrintRedirector(self.output_text, tag="error")

            # 階段 1: 初始化 (0-10%)
            self.update_progress(5, "5%")
            self.update_status("正在載入模型...", "blue")
            self.log_message("=" * 60)
            self.log_message("開始處理音訊檔案...", "blue")
            self.log_message(f"輸入檔案: {self.audio_file_path.get()}")
            self.log_message(f"輸出檔案: {self.output_file_path.get()}")
            self.log_message("=" * 60)

            # 階段 2: 載入模型 (10-20%)
            self.update_progress(10, "10%")
            token = self.hf_token.get().strip() if self.hf_token.get().strip() else None
            self.log_message("\n正在載入 Whisper 模型...")
            self.converter = VoiceToTextConverter(hf_token=token)
            self.update_progress(20, "20%")
            self.log_message("模型載入完成")

            # 階段 3: 執行轉換 (20-90%)
            self.update_progress(30, "30%")
            self.update_status("正在進行語音辨識...", "blue")
            self.log_message("\n開始語音轉文字...")

            result = self.converter.transcribe_audio(
                self.audio_file_path.get(),
                self.output_file_path.get()
            )

            # 儲存轉錄結果供 AI 分析使用
            self.transcription_result = result

            # 階段 4: 完成 (90-100%)
            self.update_progress(90, "90%")
            self.update_status("正在儲存結果...", "blue")

            # 顯示結果
            self.log_message("\n" + "=" * 60, "green")
            self.log_message("轉換完成！", "green")
            self.log_message("=" * 60, "green")
            self.log_message("\n轉換結果:\n")
            self.log_message(result)
            self.log_message("\n" + "=" * 60)
            self.log_message(f"結果已儲存至: {self.output_file_path.get()}", "green")
            self.log_message("=" * 60)

            self.update_progress(100, "100%")
            self.update_status("轉換完成！", "green")

            # 顯示完成對話框
            self.root.after(0, lambda: messagebox.showinfo(
                "完成",
                f"轉換完成！\n\n結果已儲存至:\n{self.output_file_path.get()}"
            ))

        except Exception as e:
            error_msg = f"錯誤: {str(e)}"
            self.log_message("\n" + error_msg, "red")
            self.update_status("轉換失敗", "red")

            import traceback
            self.log_message("\n詳細錯誤資訊:", "red")
            self.log_message(traceback.format_exc(), "red")

            self.root.after(0, lambda: messagebox.showerror("錯誤", error_msg))

        finally:
            # 恢復原始的 stdout 和 stderr
            sys.stdout = old_stdout
            sys.stderr = old_stderr

            self.is_processing = False
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')

    def stop_conversion(self):
        """停止轉換（目前只是標記停止）"""
        if messagebox.askyesno("確認", "確定要停止轉換嗎？\n\n注意：已開始的轉換可能無法立即停止。"):
            self.is_processing = False
            self.update_status("使用者取消", "orange")
            self.log_message("\n使用者取消轉換", "orange")

    def clear_output(self):
        """清除輸出區域"""
        self.output_text.delete(1.0, tk.END)
        self.update_progress(0, "0%")
        self.update_status("就緒", "green")

    def setup_ai_page(self):
        """建立 AI 分析頁面"""
        ai_frame = self.ai_page
        ai_frame.columnconfigure(0, weight=1)
        ai_frame.rowconfigure(2, weight=1)

        # 標題
        title_frame = tk.Frame(ai_frame, bg='#ffffff')
        title_frame.grid(row=0, column=0, pady=(0, 20), sticky=(tk.W, tk.E))

        title_label = tk.Label(
            title_frame,
            text="🤖 AI 智能分析",
            font=('Microsoft YaHei UI', 20, 'bold'),
            fg='#673AB7',
            bg='#ffffff'
        )
        title_label.pack()

        subtitle_label = tk.Label(
            title_frame,
            text="選擇文字檔案與分析規則，讓 AI 為你深度分析",
            font=('Microsoft YaHei UI', 10),
            fg='#666666',
            bg='#ffffff'
        )
        subtitle_label.pack(pady=(5, 0))

        # 檔案與規則選擇區域
        config_frame = ttk.LabelFrame(ai_frame, text="📁 設定", padding="20")
        config_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 15))
        config_frame.columnconfigure(1, weight=1)

        # 文字檔案選擇
        ttk.Label(
            config_frame,
            text="文字檔案:",
            font=('Microsoft YaHei UI', 10, 'bold')
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 10), pady=(0, 10))

        file_entry = ttk.Entry(
            config_frame,
            textvariable=self.selected_text_file,
            font=('Microsoft YaHei UI', 10)
        )
        file_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10), pady=(0, 10))

        ttk.Button(
            config_frame,
            text="瀏覽",
            command=self.browse_text_file,
            width=12
        ).grid(row=0, column=2, pady=(0, 10))

        # 分析規則選擇
        ttk.Label(
            config_frame,
            text="分析規則:",
            font=('Microsoft YaHei UI', 10, 'bold')
        ).grid(row=1, column=0, sticky=tk.W, padx=(0, 10))

        # 載入規則列表
        self.load_rules()
        self.rule_combo = ttk.Combobox(
            config_frame,
            textvariable=self.selected_rule,
            values=self.rule_list,
            state='readonly',
            font=('Microsoft YaHei UI', 10)
        )
        self.rule_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        if self.rule_list:
            self.rule_combo.current(0)

        ttk.Button(
            config_frame,
            text="🔍 開始分析",
            command=self.start_ai_analysis,
            style='Primary.TButton',
            width=12
        ).grid(row=1, column=2)

        # 分析結果顯示區域
        result_frame = ttk.LabelFrame(ai_frame, text="📊 分析結果", padding="15")
        result_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)

        self.ai_result_text = scrolledtext.ScrolledText(
            result_frame,
            wrap=tk.WORD,
            font=('Microsoft YaHei UI', 10),
            bg='#ffffff',
            fg='#333333',
            relief='flat',
            borderwidth=0,
            padx=15,
            pady=15
        )
        self.ai_result_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 進度條
        self.ai_progress = ttk.Progressbar(ai_frame, mode='indeterminate')
        self.ai_progress.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))

        # 狀態與按鈕
        bottom_frame = tk.Frame(ai_frame, bg='#ffffff')
        bottom_frame.grid(row=4, column=0, sticky=(tk.W, tk.E))
        bottom_frame.columnconfigure(0, weight=1)

        self.ai_status_label = ttk.Label(
            bottom_frame,
            text="請選擇檔案和規則後開始分析",
            foreground="gray",
            font=('Microsoft YaHei UI', 9)
        )
        self.ai_status_label.grid(row=0, column=0, sticky=tk.W)

        button_container = tk.Frame(bottom_frame, bg='#ffffff')
        button_container.grid(row=0, column=1, sticky=tk.E)

        ttk.Button(
            button_container,
            text="💾 儲存結果 (.md)",
            command=self.save_ai_result,
            style='Secondary.TButton'
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_container,
            text="🗑️ 清除",
            command=self.clear_ai_result,
            style='Neutral.TButton'
        ).pack(side=tk.LEFT, padx=5)

    def load_rules(self):
        """載入 rules 資料夾中的規則檔案"""
        rules_dir = os.path.join(os.path.dirname(__file__), 'rules')
        self.rule_list = []

        if os.path.exists(rules_dir):
            for file in os.listdir(rules_dir):
                if file.endswith('.md'):
                    self.rule_list.append(file)

        if not self.rule_list:
            self.rule_list = ["(無可用規則)"]

    def browse_text_file(self):
        """瀏覽並選擇文字檔案"""
        # 預設目錄為 output 資料夾
        output_dir = os.path.join(os.path.dirname(__file__), 'output')
        initial_dir = output_dir if os.path.exists(output_dir) else os.path.dirname(__file__)

        filename = filedialog.askopenfilename(
            title="選擇要分析的文字檔案",
            initialdir=initial_dir,
            filetypes=[
                ("文字檔案", "*.txt"),
                ("所有檔案", "*.*")
            ]
        )
        if filename:
            self.selected_text_file.set(filename)

    def start_ai_analysis(self):
        """開始 AI 分析"""
        # 驗證輸入
        if not self.selected_text_file.get():
            messagebox.showwarning("警告", "請選擇要分析的文字檔案")
            return

        if not self.selected_rule.get() or self.selected_rule.get() == "(無可用規則)":
            messagebox.showwarning("警告", "請選擇分析規則")
            return

        # 清空之前的結果
        self.ai_result_text.delete(1.0, tk.END)

        self.ai_progress.start(10)
        self.ai_result_text.insert(tk.END, "正在準備分析...\n\n")
        self.update_ai_status("正在分析中...", "blue")

        # 在背景執行緒中執行分析
        thread = threading.Thread(target=self.run_ai_analysis, daemon=True)
        thread.start()

    def run_ai_analysis(self):
        """執行 AI 分析"""
        try:
            # 讀取文字檔案
            file_path = self.selected_text_file.get()
            self.update_ai_result(f"📄 讀取檔案: {os.path.basename(file_path)}\n")

            with open(file_path, 'r', encoding='utf-8') as f:
                text_content = f.read()

            self.update_ai_result(f"✓ 檔案讀取完成 ({len(text_content)} 字元)\n\n")

            # 讀取規則檔案
            rule_file = self.selected_rule.get()
            rules_dir = os.path.join(os.path.dirname(__file__), 'rules')
            rule_path = os.path.join(rules_dir, rule_file)

            self.update_ai_result(f"📋 讀取規則: {rule_file}\n")

            with open(rule_path, 'r', encoding='utf-8') as f:
                rule_content = f.read()

            self.update_ai_result(f"✓ 規則讀取完成\n\n")

            # 組合提示詞
            self.update_ai_result("🤖 正在連接 Gemini AI...\n\n")

            prompt = f"""{rule_content}

會議記錄/對話內容：
{text_content}
"""

            # 使用 AIAnalyzer 進行分析
            analyzer = AIAnalyzer()
            result = analyzer.analyze_with_custom_prompt(prompt)

            # 儲存最後的分析結果
            self.last_ai_result = result
            self.last_ai_filename = os.path.splitext(os.path.basename(file_path))[0]

            # 顯示結果
            self.update_ai_result("=" * 80 + "\n")
            self.update_ai_result("AI 分析結果\n")
            self.update_ai_result("=" * 80 + "\n\n")
            self.update_ai_result(result)
            self.update_ai_result("\n\n" + "=" * 80 + "\n")
            self.update_ai_result("✓ 分析完成！\n")
            self.update_ai_result("=" * 80 + "\n")

            self.update_ai_status("分析完成！", "green")
            self.ai_progress.stop()

        except FileNotFoundError as e:
            error_msg = f"檔案不存在：{str(e)}"
            self.update_ai_result(f"\n❌ {error_msg}\n")
            self.update_ai_status("分析失敗", "red")
            self.ai_progress.stop()

        except Exception as e:
            error_msg = f"錯誤：{str(e)}"
            self.update_ai_result(f"\n❌ {error_msg}\n")
            self.update_ai_status("分析失敗", "red")
            self.ai_progress.stop()

            import traceback
            self.update_ai_result("\n詳細錯誤資訊:\n")
            self.update_ai_result(traceback.format_exc())

    def update_ai_result(self, text):
        """更新 AI 結果顯示"""
        self.ai_result_text.insert(tk.END, text)
        self.ai_result_text.see(tk.END)
        self.root.update()

    def update_ai_status(self, message, color="black"):
        """更新 AI 狀態"""
        self.ai_status_label.config(text=message, foreground=color)
        self.root.update()

    def save_ai_result(self):
        """儲存 AI 分析結果為 .md 檔案到 output 資料夾"""
        # 只儲存 AI 生成的內容,不包含進度訊息和格式化裝飾
        result_content = self.last_ai_result if hasattr(self, 'last_ai_result') else self.ai_result_text.get(1.0, tk.END).strip()

        if not result_content:
            messagebox.showwarning("警告", "沒有可儲存的內容")
            return

        # 確保 output 資料夾存在
        output_dir = os.path.join(os.path.dirname(__file__), 'output')
        os.makedirs(output_dir, exist_ok=True)

        # 生成預設檔名
        if hasattr(self, 'last_ai_filename'):
            default_name = f"{self.last_ai_filename}_AI分析.md"
        else:
            default_name = "AI分析結果.md"

        # 自動儲存到 output 資料夾
        save_path = os.path.join(output_dir, default_name)

        try:
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(result_content)
            messagebox.showinfo("成功", f"結果已儲存至:\n{save_path}")
            self.update_ai_status(f"✓ 已儲存: {default_name}", "green")
        except Exception as e:
            messagebox.showerror("錯誤", f"儲存失敗:\n{str(e)}")

    def clear_ai_result(self):
        """清除 AI 分析結果"""
        self.ai_result_text.delete(1.0, tk.END)
        self.update_ai_status("請選擇檔案和規則後開始分析", "gray")


# AIAnalysisWindow 類別已整合到 VoiceToTextGUI 的分頁中


def main():
    """主程式"""
    root = tk.Tk()
    app = VoiceToTextGUI(root)

    # 設定視窗圖示（如果有的話）
    try:
        # root.iconbitmap('icon.ico')
        pass
    except:
        pass

    root.mainloop()


if __name__ == "__main__":
    main()
