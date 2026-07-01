# -*- coding: utf-8 -*-
"""
视频消音工具 - 我是视频消音大王
Reconstructed from Python 3.11 .pyc bytecode (PyInstaller-compiled)
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
import threading
import subprocess
from tqdm import tqdm
import traceback
import re
import time as sysTime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def _get_ffmpeg_path():
    """Get the path to ffmpeg.exe, works both in dev and PyInstaller bundle."""
    if getattr(sys, 'frozen', False):
        return os.path.join(os.path.dirname(sys.executable), 'ffmpeg.exe')
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ffmpeg.exe')


FFMPEG_PATH = _get_ffmpeg_path()


def time_to_seconds(time_str):
    """Convert SRT timestamp (HH:MM:SS,ms) to float seconds."""
    time_str = time_str.replace(',', '.')
    h, m, s = time_str.split(':')
    seconds = float(h) * 3600 + float(m) * 60 + float(s)
    return seconds


def get_seconds(time):
    """Parse HH:MM:SS.ms format string to float seconds."""
    h = int(time[0:2])
    m = int(time[3:5])
    s = int(time[6:8])
    ms = int(time[9:12])
    ts = h * 60 * 60 + m * 60 + s + ms / 1000
    return ts


class VideoMuteTool:
    def __init__(self, root):
        self.root = root
        self.root.title('我是视频消音大王')
        self.video_path = None
        self.subtitle_path = None
        self.is_active = True
        self.words = []
        self.progress = 0
        self.progress_var = tk.IntVar()
        self.output_path = None
        self.zoom_window_opened = False
        self.text_select = tk.StringVar()
        self.create_widgets()

    def create_widgets(self):
        """Create all GUI widgets."""
        self.top_frame = tk.Frame(self.root)
        self.top_frame.pack()

        self.video_button = tk.Button(self.top_frame, text='选择视频文件',
                                      command=self.select_video_file)
        self.video_button.pack(pady=10)

        self.video_path_label = tk.Label(self.top_frame, text='')
        self.video_path_label.pack()

        frame_radio_buttons = tk.Frame(self.top_frame)
        frame_radio_buttons.pack()

        self.label = tk.Label(frame_radio_buttons, text='消音方式:')
        self.label.pack(side='left')

        self.subtitle_radio = tk.Radiobutton(frame_radio_buttons, text='整段消音',
                                              variable=self.text_select,
                                              value='整段消音')
        self.subtitle_radio.pack(side='left')

        self.feishu_radio = tk.Radiobutton(frame_radio_buttons, text='精确消音',
                                            variable=self.text_select,
                                            value='精确消音')
        self.feishu_radio.pack(side='left')

        self.subtitle_button_frame = tk.Frame(self.top_frame)
        self.subtitle_button_frame.pack()

        self.subtitle_button = tk.Button(self.subtitle_button_frame, text='选择字幕文件',
                                          command=self.select_subtitle_file)
        self.subtitle_button.pack(side='left', pady=10)

        self.subtitle_path_label = tk.Label(self.top_frame, text='')
        self.subtitle_path_label.pack()

        self.view_subtitle_button = tk.Button(self.top_frame, text='查看字幕内容',
                                               command=self.text_on_selection)
        self.view_subtitle_button.pack(pady=10)

        self.words_label = tk.Label(self.top_frame, text='输入要消音的词语（每行一个）:')
        self.words_label.pack()

        self.words_text = ScrolledText(self.top_frame, height=5, width=40)
        self.words_text.pack(pady=5)

        self.start_button = tk.Button(self.top_frame, text='开始处理',
                                       command=self.start_processing)
        self.start_button.pack(pady=10)

        self.progress_bar = tk.Label(self.top_frame, text='', width=40)
        self.progress_bar.pack(pady=10)

    def select_video_file(self):
        """Open file dialog to select a video file."""
        self.video_path = filedialog.askopenfilename()
        self.video_path_label.config(text=self.video_path)

    def select_subtitle_file(self):
        """Open file dialog to select a subtitle file."""
        self.subtitle_path = filedialog.askopenfilename()
        self.subtitle_path_label.config(text=self.subtitle_path)

    def text_on_selection(self):
        """Handle text selection radio button change."""
        selected_value = self.text_select.get()
        self.show_subtitle_content()



    def zoom_in_text(self):
        """Open a zoomed text editing window."""
        if self.zoom_window_opened:
            return

        zoom_window = tk.Toplevel()
        zoom_window.title('输入消音的词语,或短句')

        def save_changes():
            edited_text = zoom_text.get(1.0, tk.END)
            self.words_text.delete(1.0, tk.END)
            self.words_text.insert(tk.END, edited_text)
            zoom_window.destroy()
            self.zoom_window_opened = False

        def cancel_changes():
            zoom_window.destroy()
            self.zoom_window_opened = False

        zoom_text = ScrolledText(zoom_window, height=20, width=60)
        zoom_text.pack()

        current_content = self.words_text.get(1.0, tk.END)
        zoom_text.insert(tk.END, current_content)

        save_button = tk.Button(zoom_window, text='保存更改', command=save_changes)
        save_button.pack()

        cancel_button = tk.Button(zoom_window, text='取消', command=cancel_changes)
        cancel_button.pack()

    def update_words_text(self):
        """Update words text widget with subtitle content."""
        self.words_text.delete(1.0, tk.END)
        self.words_text.insert(tk.END, '')
        self.zoom_in_text()

    def start_processing(self):
        """Start the video processing thread."""
        if not self.video_path:
            messagebox.showerror('错误', '请选择视频文件')
            return None

        selected_value = self.text_select.get()
        if selected_value != '精确消音' and selected_value != '整段消音':
            messagebox.showerror('错误', '请选择消音模式')
            return None

        if not self.subtitle_path:
            messagebox.showerror('错误', '请选择字幕文件')
            return None

        words_str = self.words_text.get(1.0, tk.END)
        if not words_str.strip():
            messagebox.showerror('错误', '请输入要消音的词语')
            return None

        self.words = [word.strip() for word in words_str.split('\n') if word.strip()]
        self.progress = 0

        self.start_button.config(state=tk.DISABLED)

        processing_thread = threading.Thread(target=self.process_video)
        processing_thread.start()

    def process_video(self):
        """Main video processing logic."""
        audio_filename = 'temp_audio.wav'
        muted_audio_filename = 'muted_audio.wav'
        output_filename = 'output' + str(int(sysTime.time() * 1000)) + '.mp4'

        try:
            # Extract audio from video
            subprocess.run(
                [FFMPEG_PATH, '-i', self.video_path, '-vn',
                 '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2',
                 audio_filename],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )

            self.word_timestamps = []
            selected_value = self.text_select.get()

            subtitles = self.load_subtitles(self.subtitle_path)
            for subtitle in subtitles:
                start_time, end_time, text = subtitle
                start_time_seconds = time_to_seconds(start_time)
                end_time_seconds = time_to_seconds(end_time)
                segment_duration = end_time_seconds - start_time_seconds
                
                for word in self.words:
                    word_len = len(word)
                    start_pos = 0
                    while True:
                        idx = text.find(word, start_pos)
                        if idx == -1:
                            break
                            
                        if selected_value == '整段消音':
                            self.word_timestamps.append((start_time_seconds, end_time_seconds))
                        else:
                            text_length = len(text)
                            if text_length > 0:
                                char_duration = segment_duration / text_length
                                word_start_time = start_time_seconds + idx * char_duration - 0.1
                                word_end_time = start_time_seconds + (idx + word_len) * char_duration + 0.1
                                self.word_timestamps.append((max(word_start_time, start_time_seconds), min(word_end_time, end_time_seconds)))
                            
                        start_pos = idx + word_len

            total_segments = len(self.word_timestamps)
            processed_segments = 0

            # Process each time segment
            for start_time, end_time in tqdm(self.word_timestamps, desc='消音进度'):
                if processed_segments > 0:
                    os.remove(audio_filename)
                    audio_filename = muted_audio_filename
                    muted_audio_filename = 'muted_audio' + str(processed_segments) + '.wav'

                self.mute_word_in_audio(audio_filename, start_time, end_time,
                                        muted_audio_filename, processed_segments)
                processed_segments += 1
                self.progress = int(processed_segments / total_segments * 100)
                self.progress_bar.config(text='消音处理进度: ' + str(self.progress) + '%')
                self.progress_bar.update()

            # Ask user for output location
            output_dir = filedialog.askdirectory()
            if not output_dir:
                messagebox.showerror('错误', '未选择保存目录')
                return None

            output_path = os.path.join(output_dir, output_filename)
            self.progress_bar.config(text='视屏合成中请勿关闭...')

            # Merge video and muted audio - re-encode audio to AAC for MP4 compatibility
            merge_result = subprocess.run(
                [FFMPEG_PATH, '-i', self.video_path, '-i', muted_audio_filename,
                 '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-y', output_path],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )

            if merge_result.returncode != 0:
                error_msg = merge_result.stderr.decode() if merge_result.stderr else 'unknown error'
                messagebox.showerror('错误', f'视频合成失败:\n{error_msg[:500]}')
                return None

            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                messagebox.showinfo('完成', f'消音完成，视频保存在: {output_path}')
                self.start_button.config(text='开始处理')
            else:
                messagebox.showerror('错误', '视频合成失败，输出文件为空')

        except Exception as e:
            traceback.print_exc()
            messagebox.showerror('错误', str(e))

        finally:
            # Reset UI
            self.progress_bar.config(text='')
            self.start_button.config(state=tk.NORMAL)
            # Clean up temp files
            if os.path.exists(audio_filename):
                os.remove(audio_filename)
            if os.path.exists(muted_audio_filename):
                os.remove(muted_audio_filename)

    def load_subtitles(self, subtitle_path):
        """Load and parse SRT subtitle file."""
        with open(subtitle_path, 'r', encoding='utf-8-sig') as subtitle_file:
            subtitle_content = subtitle_file.read()

        subtitle_lines = subtitle_content.split('\n\n')
        subtitles = []

        for line in subtitle_lines:
            if not line.strip():
                continue
            lines = line.split('\n')
            if len(lines) < 3:
                continue
            # lines[1] is the timestamp line: 00:00:01,000 --> 00:00:05,000
            start_time, end_time = lines[1].split(' --> ')
            text = '\n'.join(lines[2:])
            subtitles.append((start_time, end_time, text))

        return subtitles

    def mute_word_in_audio(self, audio_filename, start_time, end_time,
                           output_filename, processed_segments):
        """Mute a specific time segment in the audio file using ffmpeg."""
        subprocess.run(
            [FFMPEG_PATH, '-i', audio_filename,
             '-af', f"volume=enable='between(t,{start_time},{end_time})':volume=0",
             '-y', output_filename],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

    def show_subtitle_content(self):
        """Display subtitle content in a separate window."""
        if not self.subtitle_path:
            messagebox.showerror('错误', '请选择字幕文件')
            return None

        try:
            with open(self.subtitle_path, 'r', encoding='utf-8') as subtitle_file:
                subtitle_content = subtitle_file.read()

            subtitle_window = tk.Toplevel()
            subtitle_window.title('字幕内容')

            subtitle_text = ScrolledText(subtitle_window, height=20, width=60)
            subtitle_text.pack()

            subtitle_text.insert(tk.END, subtitle_content)
            subtitle_text.config(state=tk.DISABLED)
        except Exception as e:
            messagebox.showerror('错误', str(e))
            self.subtitle_path_label.config(text='')
            self.words_text.config(state=tk.DISABLED)


if __name__ == '__main__':
    try:
        root = tk.Tk()
        root.geometry('600x500')
        root.resizable(False, False)
        root.config(bg='#F0F0F0')
        app = VideoMuteTool(root)
        root.mainloop()
    except Exception as e:
        log_path = os.path.join(os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(__file__), 'error_log.txt')
        with open(log_path, 'w', encoding='utf-8') as f:
            f.write(f'Error: {str(e)}\n\n')
            f.write(traceback.format_exc())
        messagebox.showerror('错误', f'程序启动失败!\n\n{str(e)}\n\n详情请查看 error_log.txt')
