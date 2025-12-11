# -*- coding: utf-8 -*-
"""
Voice to Text Converter with Speaker Diarization

Required packages:

Before using:
1. Register on Hugging Face and accept pyannote terms
2. Get Hugging Face token: https://huggingface.co/settings/tokens
"""

import whisper
import torch
from pyannote.audio import Pipeline
import soundfile as sf
import os
import sys
from datetime import timedelta
from tqdm import tqdm
import numpy as np
from pydub import AudioSegment
import json

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


class VoiceToTextConverter:
    def __init__(self, hf_token=None):
        """
        Initialize Voice to Text Converter

        Args:
            hf_token (str): Hugging Face token (for speaker diarization)
        """
        print("Loading Whisper model...")
        # Determine device (GPU if available, otherwise CPU)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Using device: {self.device}")

        # Load Whisper model (options: tiny, base, small, medium, large)
        self.whisper_model = whisper.load_model("base", device=self.device)

        if hf_token:
            print("Loading speaker diarization model...")
            # Load pyannote speaker diarization model
            # Note: use_auth_token was renamed to token in newer versions
            try:
                # Try newer version first
                self.diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    token=hf_token
                )
            except TypeError:
                # Fallback to old API
                self.diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    token=hf_token
                )

            # Use GPU if available
            if torch.cuda.is_available():
                self.diarization_pipeline.to(torch.device("cuda"))
        else:
            self.diarization_pipeline = None
            print("Warning: No Hugging Face token provided, speaker diarization will be disabled")

    def _convert_audio_to_wav(self, audio_file):
        """
        Convert audio file to WAV format if needed (for formats like m4a)

        Args:
            audio_file (str): Path to audio file

        Returns:
            tuple: (audio_data, sample_rate) or None if conversion fails
        """
        try:
            # Try reading directly with soundfile first
            return sf.read(audio_file)
        except Exception:
            print(f"  Note: Direct reading failed, converting {os.path.splitext(audio_file)[1]} to WAV format...")
            try:
                # Use pydub to convert to WAV (supports m4a, aac, etc.)
                audio = AudioSegment.from_file(audio_file)

                # Convert to numpy array
                samples = np.array(audio.get_array_of_samples())

                # Handle stereo audio
                if audio.channels == 2:
                    samples = samples.reshape((-1, 2))

                # Normalize to float32
                samples = samples.astype(np.float32) / (2**15)

                return samples, audio.frame_rate
            except Exception as conv_error:
                print(f"  Error converting audio: {conv_error}")
                raise

    def transcribe_audio(self, audio_file, output_file=None):
        """
        Convert audio file to text with speaker identification

        Args:
            audio_file (str): Path to audio file
            output_file (str): Path to output text file (optional)

        Returns:
            str: Transcribed conversation text
        """
        if not os.path.exists(audio_file):
            raise FileNotFoundError(f"Audio file not found: {audio_file}")

        # 確保 output 資料夾存在
        output_dir = os.path.join(os.path.dirname(__file__), 'output')
        os.makedirs(output_dir, exist_ok=True)

        # 如果沒有指定輸出檔案，自動生成檔名
        if not output_file:
            base_name = os.path.splitext(os.path.basename(audio_file))[0]
            output_file = os.path.join(output_dir, f"{base_name}_transcript.txt")
        else:
            # 如果指定了輸出檔案，也放到 output 資料夾內
            output_file = os.path.join(output_dir, os.path.basename(output_file))

        print(f"\nProcessing audio file: {audio_file}")

        # 1. Use Whisper for speech-to-text
        print("[1/3] Converting speech to text...")
        result = self.whisper_model.transcribe(
            audio_file,
            language="zh",  # "zh" for Chinese, "en" for English, None for auto-detect
            task="transcribe",
            verbose=False  # Disable Whisper's progress output
        )
        print("✓ Speech-to-text conversion completed")

        # 2. Perform speaker diarization
        conversation_text = ""

        if self.diarization_pipeline:
            print("[2/3] Identifying speakers...")
            # Load audio file into memory as required by pyannote.audio 4.0+
            # Use custom converter to handle m4a and other formats
            audio_data, sample_rate = self._convert_audio_to_wav(audio_file)
            # Convert to torch tensor and ensure correct shape (channels, samples)
            waveform = torch.from_numpy(audio_data.T).float()
            if waveform.dim() == 1:
                waveform = waveform.unsqueeze(0)  # Add channel dimension if mono
            audio_in_memory = {"waveform": waveform, "sample_rate": sample_rate}
            diarization = self.diarization_pipeline(audio_in_memory)

            # Match time segments with speakers
            speaker_segments = []
            # pyannote.audio 4.0+ pipeline returns DiarizeOutput object
            # Extract the Annotation object from DiarizeOutput.speaker_diarization
            if hasattr(diarization, 'speaker_diarization'):
                # New API (pyannote.audio 4.0+): DiarizeOutput object
                annotation = diarization.speaker_diarization
            else:
                # Old API (pyannote.audio 3.x): direct Annotation object
                annotation = diarization

            # Now iterate through the annotation
            for turn, _, speaker in annotation.itertracks(yield_label=True):
                speaker_segments.append({
                    'start': turn.start,
                    'end': turn.end,
                    'speaker': speaker
                })

            # Match text segments with speakers
            print("[3/3] Combining transcription with speaker labels...")
            total_segments = len(result['segments'])

            with tqdm(total=total_segments, desc="Processing segments", unit="segment") as pbar:
                for segment in result['segments']:
                    segment_start = segment['start']
                    segment_end = segment['end']
                    text = segment['text'].strip()

                    # Find the speaker for this time segment
                    speaker = "Unknown"
                    max_overlap = 0

                    for sp_seg in speaker_segments:
                        # Calculate overlap time
                        overlap_start = max(segment_start, sp_seg['start'])
                        overlap_end = min(segment_end, sp_seg['end'])
                        overlap = max(0, overlap_end - overlap_start)

                        if overlap > max_overlap:
                            max_overlap = overlap
                            speaker = sp_seg['speaker']

                    # Format output
                    time_str = self._format_timestamp(segment_start)
                    conversation_text += f"{speaker} [{time_str}]: {text}\n"
                    pbar.update(1)

            print("✓ Speaker diarization completed")

        else:
            # No speaker diarization, output text only
            for segment in result['segments']:
                text = segment['text'].strip()
                time_str = self._format_timestamp(segment['start'])
                conversation_text += f"[{time_str}]: {text}\n"

        # 3. Save to file
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(conversation_text)
            print(f"\nResult saved to: {output_file}")

        return conversation_text

    def _format_timestamp(self, seconds):
        """Convert seconds to timestamp format"""
        td = timedelta(seconds=seconds)
        hours = td.seconds // 3600
        minutes = (td.seconds % 3600) // 60
        secs = td.seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def load_api_keys():
    """從 api_key.json 載入 API 金鑰"""
    config_path = os.path.join(os.path.dirname(__file__), 'api_key.json')
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 找不到 {config_path}，將不使用說話者識別功能")
        return {}


def main():
    """Main program example"""

    # 從 api_key.json 載入 Hugging Face token
    api_keys = load_api_keys()
    HF_TOKEN = api_keys.get('Hugging_face_key', None)

    # Create converter
    converter = VoiceToTextConverter(hf_token=HF_TOKEN)

    print("\n" + "=" * 60)
    print("Voice to Text Converter with Speaker Diarization")
    print("=" * 60)

    # Ask user for audio file selection method
    import sys
    if len(sys.argv) > 1:
        # Audio file provided as command line argument
        audio_file = sys.argv[1]
    else:
        # Show file selection dialog
        from tkinter import Tk, filedialog

        print("\nOpening file selection dialog...")
        print("Please select an audio file.")

        # Hide the main tkinter window
        root = Tk()
        root.withdraw()
        root.attributes('-topmost', True)

        # Open file dialog
        audio_file = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=[
                ("Audio Files", "*.wav *.mp3 *.m4a *.flac *.ogg *.aac *.wma"),
                ("WAV files", "*.wav"),
                ("MP3 files", "*.mp3"),
                ("M4A files", "*.m4a"),
                ("FLAC files", "*.flac"),
                ("All files", "*.*")
            ]
        )

        root.destroy()

        if not audio_file:
            print("\nNo file selected. Exiting...")
            return


    # Generate output filename
    output_file = audio_file.rsplit('.', 1)[0] + "_transcript.txt"

    print(f"\nInput file: {audio_file}")
    print(f"Output file: {output_file}")

    # Run conversion
    try:
        result = converter.transcribe_audio(audio_file, output_file)
        print("\n=== Conversion Result ===")
        print(result)
        print("\n" + "=" * 60)
        print(f"SUCCESS! Transcript saved to: {output_file}")
        print("=" * 60)
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        print("\nPlease make sure the audio file exists and the path is correct.")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
