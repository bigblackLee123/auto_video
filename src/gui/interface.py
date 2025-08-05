#!/usr/bin/env python
"""
视频自动编辑系统GUI界面
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from pathlib import Path
import threading
import logging
from typing import Optional, List, Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.settings import ConfigManager
from src.video_processor import VideoProcessor


class VideoEditGUI:
    """视频编辑GUI界面"""
    
    def __init__(self):
        # 初始化配置
        self.config_manager = ConfigManager()
        self.config = self.config_manager.config
        self.video_processor = None
        
        # 设置主题
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # 创建主窗口
        self.root = ctk.CTk()
        self.root.title("视频自动编辑系统 v1.0 - GPU加速版")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 初始化变量
        self.input_files: List[str] = []
        self.output_dir = ""
        self.processing = False
        
        # 创建界面
        self.create_widgets()
        
        # 初始化处理器
        self.init_processor()
    
    def init_processor(self):
        """初始化视频处理器"""
        try:
            self.video_processor = VideoProcessor(self.config)
            gpu_info = "GPU加速可用" if self.video_processor.gpu_utils.gpu_available else "仅CPU模式"
            self.status_label.configure(text=f"系统就绪 - {gpu_info}")
            
            # 更新GPU信息
            if self.video_processor.gpu_utils.gpu_available:
                gpu_devices = self.video_processor.gpu_utils.gpu_devices
                if gpu_devices:
                    gpu_name = gpu_devices[0]['name']
                    gpu_memory = gpu_devices[0]['total_memory'] // 1024 // 1024
                    self.gpu_info_label.configure(text=f"GPU: {gpu_name} ({gpu_memory} MB)")
                else:
                    self.gpu_info_label.configure(text="GPU: 未检测到")
            else:
                self.gpu_info_label.configure(text="GPU: 不可用")
                
        except Exception as e:
            self.status_label.configure(text=f"初始化失败: {e}")
            logging.error(f"处理器初始化失败: {e}")
    
    def create_widgets(self):
        """创建界面组件"""
        # 主标题
        title_frame = ctk.CTkFrame(self.root)
        title_frame.pack(fill="x", padx=20, pady=10)
        
        title_label = ctk.CTkLabel(
            title_frame, 
            text="🎬 视频自动编辑系统 - GPU加速版",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=15)
        
        # 系统信息框
        info_frame = ctk.CTkFrame(self.root)
        info_frame.pack(fill="x", padx=20, pady=5)
        
        self.status_label = ctk.CTkLabel(info_frame, text="正在初始化...", font=ctk.CTkFont(size=12))
        self.status_label.pack(side="left", padx=10, pady=5)
        
        self.gpu_info_label = ctk.CTkLabel(info_frame, text="GPU: 检测中...", font=ctk.CTkFont(size=12))
        self.gpu_info_label.pack(side="right", padx=10, pady=5)
        
        # 主内容区域
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # 左侧：文件选择和输出设置
        left_frame = ctk.CTkFrame(main_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(10, 5), pady=10)
        
        self.create_file_section(left_frame)
        self.create_output_section(left_frame)
        
        # 右侧：效果设置
        right_frame = ctk.CTkFrame(main_frame)
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 10), pady=10)
        
        self.create_effects_section(right_frame)
        self.create_performance_section(right_frame)
        
        # 底部：控制按钮和进度
        bottom_frame = ctk.CTkFrame(self.root)
        bottom_frame.pack(fill="x", padx=20, pady=10)
        
        self.create_control_section(bottom_frame)
    
    def create_file_section(self, parent):
        """创建文件选择区域"""
        # 文件选择标题
        file_title = ctk.CTkLabel(parent, text="📁 输入文件", font=ctk.CTkFont(size=16, weight="bold"))
        file_title.pack(anchor="w", padx=15, pady=(15, 5))
        
        # 文件选择按钮
        file_button_frame = ctk.CTkFrame(parent)
        file_button_frame.pack(fill="x", padx=15, pady=5)
        
        self.select_files_btn = ctk.CTkButton(
            file_button_frame,
            text="选择视频文件",
            command=self.select_input_files,
            font=ctk.CTkFont(size=12)
        )
        self.select_files_btn.pack(side="left", padx=5, pady=10)
        
        self.clear_files_btn = ctk.CTkButton(
            file_button_frame,
            text="清空列表",
            command=self.clear_input_files,
            font=ctk.CTkFont(size=12),
            fg_color="transparent",
            border_width=2
        )
        self.clear_files_btn.pack(side="right", padx=5, pady=10)
        
        # 文件列表
        self.file_listbox = tk.Listbox(parent, height=6, bg="#2b2b2b", fg="white", selectbackground="#1f538d")
        self.file_listbox.pack(fill="x", padx=15, pady=5)
    
    def create_output_section(self, parent):
        """创建输出设置区域"""
        # 输出设置标题
        output_title = ctk.CTkLabel(parent, text="📤 输出设置", font=ctk.CTkFont(size=16, weight="bold"))
        output_title.pack(anchor="w", padx=15, pady=(20, 5))
        
        # 输出目录选择
        output_frame = ctk.CTkFrame(parent)
        output_frame.pack(fill="x", padx=15, pady=5)
        
        self.output_entry = ctk.CTkEntry(output_frame, placeholder_text="选择输出目录...")
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=10)
        
        self.select_output_btn = ctk.CTkButton(
            output_frame,
            text="浏览",
            command=self.select_output_dir,
            width=80
        )
        self.select_output_btn.pack(side="right", padx=(5, 10), pady=10)
    
    def create_effects_section(self, parent):
        """创建效果设置区域"""
        # 效果设置标题
        effects_title = ctk.CTkLabel(parent, text="🎨 视频效果", font=ctk.CTkFont(size=16, weight="bold"))
        effects_title.pack(anchor="w", padx=15, pady=(15, 5))
        
        # 效果选项 - 调整高度，给性能设置留出空间
        effects_frame = ctk.CTkScrollableFrame(parent, height=200)
        effects_frame.pack(fill="x", padx=15, pady=5)
        
        # 视频裁切
        self.crop_var = ctk.BooleanVar(value=self.config.get("effects", {}).get("crop", {}).get("enabled", False))
        crop_checkbox = ctk.CTkCheckBox(effects_frame, text="视频裁切", variable=self.crop_var)
        crop_checkbox.pack(anchor="w", pady=5)
        
        crop_frame = ctk.CTkFrame(effects_frame)
        crop_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(crop_frame, text="裁切参数 (x,y,w,h):").pack(anchor="w", padx=5)
        self.crop_entry = ctk.CTkEntry(crop_frame, placeholder_text="50,50,800,600")
        self.crop_entry.pack(fill="x", padx=5, pady=5)
        
        # 边框添加
        self.border_var = ctk.BooleanVar(value=self.config.get("effects", {}).get("border", {}).get("enabled", False))
        border_checkbox = ctk.CTkCheckBox(effects_frame, text="添加边框", variable=self.border_var)
        border_checkbox.pack(anchor="w", pady=5)
        
        border_frame = ctk.CTkFrame(effects_frame)
        border_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(border_frame, text="边框宽度:").pack(anchor="w", padx=5)
        self.border_width = ctk.CTkSlider(border_frame, from_=1, to=50, number_of_steps=49)
        self.border_width.pack(fill="x", padx=5, pady=5)
        self.border_width.set(self.config.get("effects", {}).get("border", {}).get("width", 10))
        
        # 噪声插帧
        self.noise_var = ctk.BooleanVar(value=self.config.get("effects", {}).get("noise_frame", {}).get("enabled", False))
        noise_checkbox = ctk.CTkCheckBox(effects_frame, text="噪声插帧", variable=self.noise_var)
        noise_checkbox.pack(anchor="w", pady=5)
        
        noise_frame = ctk.CTkFrame(effects_frame)
        noise_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(noise_frame, text="噪声强度:").pack(anchor="w", padx=5)
        self.noise_intensity = ctk.CTkSlider(noise_frame, from_=0.01, to=0.5, number_of_steps=49)
        self.noise_intensity.pack(fill="x", padx=5, pady=5)
        self.noise_intensity.set(self.config.get("effects", {}).get("noise_frame", {}).get("intensity", 0.1))
        
        # 纹理遮盖
        self.texture_var = ctk.BooleanVar(value=self.config.get("effects", {}).get("texture_overlay", {}).get("enabled", False))
        texture_checkbox = ctk.CTkCheckBox(effects_frame, text="纹理遮盖", variable=self.texture_var)
        texture_checkbox.pack(anchor="w", pady=5)
        
        texture_frame = ctk.CTkFrame(effects_frame)
        texture_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(texture_frame, text="透明度:").pack(anchor="w", padx=5)
        self.texture_alpha = ctk.CTkSlider(texture_frame, from_=0.1, to=1.0, number_of_steps=9)
        self.texture_alpha.pack(fill="x", padx=5, pady=5)
        self.texture_alpha.set(self.config.get("effects", {}).get("texture_overlay", {}).get("opacity", 0.3))
        
        # MD5修改
        self.md5_var = ctk.BooleanVar(value=self.config.get("md5_modification", {}).get("enabled", True))
        md5_checkbox = ctk.CTkCheckBox(effects_frame, text="修改MD5", variable=self.md5_var)
        md5_checkbox.pack(anchor="w", pady=5)
    
    def create_performance_section(self, parent):
        """创建性能设置区域"""
        # 性能设置标题
        perf_title = ctk.CTkLabel(parent, text="⚡ 性能设置", font=ctk.CTkFont(size=16, weight="bold"))
        perf_title.pack(anchor="w", padx=15, pady=(20, 5))
        
        perf_frame = ctk.CTkFrame(parent)
        perf_frame.pack(fill="x", padx=15, pady=5)
        
        # GPU加速
        self.gpu_var = ctk.BooleanVar(value=True)
        gpu_checkbox = ctk.CTkCheckBox(perf_frame, text="GPU加速", variable=self.gpu_var)
        gpu_checkbox.pack(anchor="w", padx=10, pady=5)
        
        # 异步处理
        self.async_var = ctk.BooleanVar(value=True)
        async_checkbox = ctk.CTkCheckBox(perf_frame, text="异步处理", variable=self.async_var)
        async_checkbox.pack(anchor="w", padx=10, pady=5)
        
        # 批处理大小
        ctk.CTkLabel(perf_frame, text="批处理大小:").pack(anchor="w", padx=10, pady=(10, 0))
        self.batch_size = ctk.CTkSlider(perf_frame, from_=4, to=64, number_of_steps=15)
        self.batch_size.pack(fill="x", padx=10, pady=5)
        self.batch_size.set(16)
        
        # 线程数
        ctk.CTkLabel(perf_frame, text="处理线程数:").pack(anchor="w", padx=10, pady=(10, 0))
        self.thread_count = ctk.CTkSlider(perf_frame, from_=1, to=16, number_of_steps=15)
        self.thread_count.pack(fill="x", padx=10, pady=5)
        self.thread_count.set(4)
    
    def create_control_section(self, parent):
        """创建控制区域"""
        # 控制按钮
        control_frame = ctk.CTkFrame(parent)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        self.start_btn = ctk.CTkButton(
            control_frame,
            text="🚀 开始处理",
            command=self.start_processing,
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40
        )
        self.start_btn.pack(side="left", padx=10, pady=10)
        
        self.stop_btn = ctk.CTkButton(
            control_frame,
            text="⏹️ 停止处理",
            command=self.stop_processing,
            font=ctk.CTkFont(size=14),
            height=40,
            fg_color="red",
            hover_color="darkred",
            state="disabled"
        )
        self.stop_btn.pack(side="left", padx=10, pady=10)
        
        self.preview_btn = ctk.CTkButton(
            control_frame,
            text="👁️ 预览效果",
            command=self.preview_effects,
            font=ctk.CTkFont(size=14),
            height=40,
            fg_color="transparent",
            border_width=2
        )
        self.preview_btn.pack(side="right", padx=10, pady=10)
        
        # 进度条
        progress_frame = ctk.CTkFrame(parent)
        progress_frame.pack(fill="x", padx=10, pady=5)
        
        self.progress_label = ctk.CTkLabel(progress_frame, text="准备就绪", font=ctk.CTkFont(size=12))
        self.progress_label.pack(anchor="w", padx=10, pady=5)
        
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0)
    
    def select_input_files(self):
        """选择输入文件"""
        files = filedialog.askopenfilenames(
            title="选择视频文件",
            filetypes=[
                ("视频文件", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv"),
                ("所有文件", "*.*")
            ]
        )
        
        if files:
            self.input_files.extend(files)
            self.update_file_list()
    
    def clear_input_files(self):
        """清空输入文件列表"""
        self.input_files.clear()
        self.update_file_list()
    
    def update_file_list(self):
        """更新文件列表显示"""
        self.file_listbox.delete(0, tk.END)
        for file in self.input_files:
            filename = Path(file).name
            self.file_listbox.insert(tk.END, filename)
    
    def select_output_dir(self):
        """选择输出目录"""
        directory = filedialog.askdirectory(title="选择输出目录")
        if directory:
            self.output_dir = directory
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, directory)
    
    def get_current_config(self) -> Dict[str, Any]:
        """获取当前配置"""
        config = self.config.copy()
        
        # 更新效果设置
        config["effects"]["crop"]["enabled"] = self.crop_var.get()
        if self.crop_entry.get():
            try:
                x, y, w, h = map(int, self.crop_entry.get().split(","))
                config["effects"]["crop"]["params"] = {"x": x, "y": y, "width": w, "height": h}
            except:
                pass
        
        config["effects"]["border"]["enabled"] = self.border_var.get()
        config["effects"]["border"]["width"] = int(self.border_width.get())
        
        config["effects"]["noise_frame"]["enabled"] = self.noise_var.get()
        config["effects"]["noise_frame"]["intensity"] = self.noise_intensity.get()
        
        config["effects"]["texture_overlay"]["enabled"] = self.texture_var.get()
        config["effects"]["texture_overlay"]["opacity"] = self.texture_alpha.get()
        
        config["md5_modification"]["enabled"] = self.md5_var.get()
        
        # 更新性能设置
        config["performance"]["gpu_acceleration"] = self.gpu_var.get()
        config["performance"]["async_processing"] = self.async_var.get()
        config["performance"]["batch_size"] = int(self.batch_size.get())
        config["performance"]["max_workers"] = int(self.thread_count.get())
        
        return config
    
    def start_processing(self):
        """开始处理"""
        if not self.input_files:
            messagebox.showerror("错误", "请先选择输入文件")
            return
        
        if not self.output_dir:
            messagebox.showerror("错误", "请先选择输出目录")
            return
        
        if self.processing:
            messagebox.showwarning("警告", "正在处理中，请等待完成")
            return
        
        # 更新配置
        current_config = self.get_current_config()
        self.video_processor = VideoProcessor(current_config)
        
        # 启动处理线程
        self.processing = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        
        processing_thread = threading.Thread(
            target=self.process_videos_thread,
            args=(self.input_files.copy(), self.output_dir),
            daemon=True
        )
        processing_thread.start()
    
    def process_videos_thread(self, input_files: List[str], output_dir: str):
        """视频处理线程"""
        try:
            total_files = len(input_files)
            
            for i, input_file in enumerate(input_files):
                if not self.processing:
                    break
                
                # 更新进度
                self.root.after(0, lambda: self.progress_label.configure(
                    text=f"处理文件 {i+1}/{total_files}: {Path(input_file).name}"
                ))
                
                # 生成输出文件名
                input_path = Path(input_file)
                output_file = Path(output_dir) / f"processed_{input_path.name}"
                
                # 处理视频
                success = self.video_processor.process_video(input_file, str(output_file))
                
                if success:
                    self.root.after(0, lambda: self.progress_label.configure(
                        text=f"✅ 完成: {Path(input_file).name}"
                    ))
                else:
                    self.root.after(0, lambda: self.progress_label.configure(
                        text=f"❌ 失败: {Path(input_file).name}"
                    ))
                
                # 更新进度条
                progress = (i + 1) / total_files
                self.root.after(0, lambda p=progress: self.progress_bar.set(p))
            
            # 处理完成
            if self.processing:
                self.root.after(0, lambda: self.progress_label.configure(text="🎉 处理完成！"))
                self.root.after(0, lambda: messagebox.showinfo("完成", "所有视频处理完成！"))
            
        except Exception as e:
            self.root.after(0, lambda: self.progress_label.configure(text=f"❌ 错误: {e}"))
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理失败: {e}"))
        
        finally:
            self.processing = False
            self.root.after(0, lambda: self.start_btn.configure(state="normal"))
            self.root.after(0, lambda: self.stop_btn.configure(state="disabled"))
    
    def stop_processing(self):
        """停止处理"""
        self.processing = False
        self.progress_label.configure(text="⏹️ 处理已停止")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
    
    def preview_effects(self):
        """预览效果"""
        if not self.input_files:
            messagebox.showwarning("警告", "请先选择输入文件")
            return
        
        messagebox.showinfo("预览", "预览功能开发中...")
    
    def run(self):
        """运行GUI"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass
        except Exception as e:
            logging.error(f"GUI运行错误: {e}")


def main():
    """主函数"""
    try:
        app = VideoEditGUI()
        app.run()
    except Exception as e:
        logging.error(f"GUI启动失败: {e}")
        messagebox.showerror("错误", f"GUI启动失败: {e}")


if __name__ == "__main__":
    main()