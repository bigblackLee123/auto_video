"""
视频处理核心模块
整合所有效果处理和提供高级视频处理功能
"""

import cv2
import numpy as np
import asyncio
import logging
import time
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Callable, Tuple
import ffmpeg

from .effects.crop import CropEffect
from .effects.border import BorderEffect
from .effects.noise import NoiseEffect
from .effects.texture import TextureEffect
from .utils.md5_utils import MD5Utils
from .utils.gpu_utils import GPUUtils
from .utils.async_utils import AsyncUtils
from config.settings import ConfigManager

class VideoProcessor:
    """视频处理核心类"""
    
    def __init__(self, config):
        """
        初始化视频处理器
        
        Args:
            config: 配置字典或配置管理器
        """
        # 兼容处理配置管理器和配置字典
        if hasattr(config, 'config'):
            # 如果是ConfigManager对象
            self.config = config.config
            self.config_manager = config
        else:
            # 如果是配置字典
            self.config = config
            self.config_manager = None
        
        self.gpu_utils = GPUUtils()
        self.async_utils = AsyncUtils(
            max_workers=self._get_config_value("async_processing.max_workers", 4)
        )
        
        # 初始化效果处理器
        effects_config = self.config.get('effects', {})
        self.crop_effect = CropEffect(effects_config.get('crop', {}))
        self.border_effect = BorderEffect(effects_config.get('border', {}))
        self.noise_effect = NoiseEffect(effects_config.get('noise_frame', {}))
        self.texture_effect = TextureEffect(effects_config.get('texture_overlay', {}))
        
        # 处理统计
        self.stats = {
            'processed_frames': 0,
            'total_frames': 0,
            'processing_time': 0,
            'start_time': 0
        }
        
        # 临时文件管理
        temp_directory = self._get_config_value("paths.temp_directory", "assets/temp/")
        self.temp_dir = Path(temp_directory)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_config_value(self, key: str, default=None):
        """
        获取配置值，支持点号分隔的嵌套键
        
        Args:
            key: 配置键，支持如 "section.subsection.key" 格式
            default: 默认值
        
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
        
    def process_video(self, input_path: Union[str, Path], 
                     output_path: Union[str, Path],
                     progress_callback: Optional[Callable] = None) -> bool:
        """
        处理单个视频文件
        
        Args:
            input_path: 输入视频路径
            output_path: 输出视频路径
            progress_callback: 进度回调函数
            
        Returns:
            是否处理成功
        """
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            if not input_path.exists():
                logging.error(f"输入文件不存在: {input_path}")
                return False
            
            # 确保输出目录存在
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            logging.info(f"开始处理视频: {input_path} -> {output_path}")
            self.stats['start_time'] = time.time()
            
            # 获取视频信息
            video_info = self._get_video_info(input_path)
            if not video_info:
                return False
                
            self.stats['total_frames'] = video_info['frame_count']
            
            # 选择处理方法
            if self.config.get("video_processing.use_ffmpeg", True):
                success = self._process_with_ffmpeg(input_path, output_path, progress_callback)
            else:
                success = self._process_with_opencv(input_path, output_path, progress_callback)
            
            if success:
                # 修改MD5（如果启用）
                if self.config.get("md5_modification.enabled", False):
                    self._modify_output_md5(output_path)
                
                self.stats['processing_time'] = time.time() - self.stats['start_time']
                logging.info(f"视频处理完成，耗时: {self.stats['processing_time']:.2f}秒")
                
            return success
            
        except Exception as e:
            logging.error(f"视频处理失败: {e}")
            return False
    
    def _get_video_info(self, video_path: Path) -> Optional[Dict[str, Any]]:
        """
        获取视频信息
        
        Args:
            video_path: 视频路径
            
        Returns:
            视频信息字典
        """
        try:
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                logging.error(f"无法打开视频文件: {video_path}")
                return None
            
            info = {
                'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'fps': cap.get(cv2.CAP_PROP_FPS),
                'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                'codec': int(cap.get(cv2.CAP_PROP_FOURCC))
            }
            
            cap.release()
            
            # 计算视频时长
            info['duration'] = info['frame_count'] / info['fps'] if info['fps'] > 0 else 0
            
            logging.info(f"视频信息: {info['width']}x{info['height']}, {info['fps']:.2f}fps, {info['frame_count']}帧")
            
            return info
            
        except Exception as e:
            logging.error(f"获取视频信息失败: {e}")
            return None
    
    def _process_with_opencv(self, input_path: Path, output_path: Path,
                           progress_callback: Optional[Callable] = None) -> bool:
        """
        使用OpenCV处理视频
        
        Args:
            input_path: 输入路径
            output_path: 输出路径
            progress_callback: 进度回调
            
        Returns:
            是否成功
        """
        cap = None
        out = None
        
        try:
            # 打开输入视频
            cap = cv2.VideoCapture(str(input_path))
            if not cap.isOpened():
                return False
            
            # 获取视频参数
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # 设置输出编码器
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
            
            if not out.isOpened():
                logging.error("无法创建输出视频")
                return False
            
            frame_number = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 应用所有效果
                processed_frame = self._apply_effects(frame, frame_number)
                
                # 写入输出
                out.write(processed_frame)
                
                frame_number += 1
                self.stats['processed_frames'] = frame_number
                
                # 调用进度回调
                if progress_callback:
                    progress = frame_number / total_frames
                    progress_callback(progress, frame_number, total_frames)
                
                # 内存管理
                if frame_number % 100 == 0:
                    self.gpu_utils.clear_memory()
            
            return True
            
        except Exception as e:
            logging.error(f"OpenCV视频处理失败: {e}")
            return False
            
        finally:
            if cap:
                cap.release()
            if out:
                out.release()
    
    def _process_with_ffmpeg(self, input_path: Path, output_path: Path,
                           progress_callback: Optional[Callable] = None) -> bool:
        """
        使用FFmpeg处理视频（支持GPU加速）
        
        Args:
            input_path: 输入路径
            output_path: 输出路径
            progress_callback: 进度回调
            
        Returns:
            是否成功
        """
        try:
            # 创建临时处理目录
            temp_dir = self.temp_dir / f"process_{int(time.time())}"
            temp_dir.mkdir(exist_ok=True)
            
            # 第一步：提取帧
            frames_dir = temp_dir / "frames"
            frames_dir.mkdir(exist_ok=True)
            
            # 使用FFmpeg提取帧
            self._extract_frames_ffmpeg(input_path, frames_dir)
            
            # 第二步：处理帧
            processed_frames = self._process_frames_batch(frames_dir, progress_callback)
            
            # 第三步：重新编码视频
            success = self._encode_video_ffmpeg(processed_frames, output_path, input_path)
            
            # 清理临时文件
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            return success
            
        except Exception as e:
            logging.error(f"FFmpeg视频处理失败: {e}")
            return False
    
    def _extract_frames_ffmpeg(self, input_path: Path, output_dir: Path) -> bool:
        """使用FFmpeg提取帧"""
        try:
            stream = ffmpeg.input(str(input_path))
            stream = ffmpeg.output(stream, str(output_dir / 'frame_%06d.png'))
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            return True
        except Exception as e:
            logging.error(f"帧提取失败: {e}")
            return False
    
    def _process_frames_batch(self, frames_dir: Path, 
                            progress_callback: Optional[Callable] = None) -> List[Path]:
        """批量处理帧 - 优化版本"""
        frame_files = sorted(list(frames_dir.glob("*.png")))
        processed_frames = []
        
        total_frames = len(frame_files)
        
        # 优化批处理大小
        if self.config.get('gpu_acceleration.enabled', False):
            batch_size = 16  # GPU模式下使用大批次
        else:
            batch_size = 4   # CPU模式下使用小批次
        
        logging.info(f"使用批处理大小: {batch_size}")
        
        # 批量处理
        for i in range(0, total_frames, batch_size):
            batch_files = frame_files[i:i + batch_size]
            batch_frames = []
            
            # 读取批次帧
            for frame_file in batch_files:
                frame = cv2.imread(str(frame_file))
                if frame is not None:
                    batch_frames.append(frame)
            
            if not batch_frames:
                continue
            
            # 批量应用效果
            if self.config.get('gpu_acceleration.enabled', False):
                processed_batch = self._process_batch_gpu(batch_frames)
            else:
                processed_batch = self._process_batch_cpu(batch_frames)
            
            # 保存处理后的帧
            for j, processed_frame in enumerate(processed_batch):
                if i + j < len(frame_files):
                    output_file = frames_dir / f"processed_{frame_files[i + j].name}"
                    cv2.imwrite(str(output_file), processed_frame)
                    processed_frames.append(output_file)
            
            self.stats['processed_frames'] = min(i + batch_size, total_frames)
            
            # 更新进度
            if progress_callback:
                progress = self.stats['processed_frames'] / total_frames
                progress_callback(progress, self.stats['processed_frames'], total_frames)
            
            # 内存管理
            if self.config.get('gpu_acceleration.enabled', False):
                self.gpu_utils.clear_memory()
        
        return processed_frames
    
    def _process_batch_gpu(self, frames: List[np.ndarray]) -> List[np.ndarray]:
        """GPU批量处理帧"""
        try:
            # 确定要应用的效果
            effects = []
            if self.config.get('crop_effect.enabled', False):
                effects.append('crop')
            if self.config.get('border_effect.enabled', False):
                effects.append('border')
            if self.config.get('noise_effect.enabled', False):
                effects.append('noise')
            if self.config.get('texture_effect.enabled', False):
                effects.append('texture')
            
            # 转换为GPU操作
            operations = []
            params = {}
            
            for effect in effects:
                if effect == 'noise':
                    operations.append('noise')
                    params['noise_intensity'] = self.config.get('noise_effect.intensity', 0.1)
                elif effect == 'texture':
                    operations.append('brightness')  # 简化处理
                    params['brightness_factor'] = 1.1
                elif effect == 'crop':
                    operations.append('resize')
                    if frames:
                        params['resize_size'] = self._get_crop_size(frames[0])
            
            # 使用GPU批量处理
            if operations:
                return self.gpu_utils.process_batch_gpu(frames, operations, params)
            else:
                return frames
                
        except Exception as e:
            logging.error(f"GPU批量处理失败: {e}")
            return self._process_batch_cpu(frames)
    
    def _process_batch_cpu(self, frames: List[np.ndarray]) -> List[np.ndarray]:
        """CPU批量处理帧"""
        processed_frames = []
        
        for i, frame in enumerate(frames):
            processed_frame = self._apply_effects(frame, i)
            processed_frames.append(processed_frame)
        
        return processed_frames
    
    def _get_crop_size(self, frame: np.ndarray) -> Tuple[int, int]:
        """获取裁切后的尺寸"""
        height, width = frame.shape[:2]
        crop_percentage = self.config.get('crop_effect.crop_percentage', 0.8)
        
        new_width = int(width * crop_percentage)
        new_height = int(height * crop_percentage)
        
        return (new_width, new_height)
    
    def _encode_video_ffmpeg(self, frame_files: List[Path], output_path: Path,
                           reference_video: Path) -> bool:
        """使用FFmpeg编码视频 - 优化版本"""
        try:
            if not frame_files:
                return False
            
            # 创建视频流
            frame_pattern = str(frame_files[0].parent / "processed_frame_%06d.png")
            video_stream = ffmpeg.input(frame_pattern, framerate=self.config.get("video_processing.fps", 30))
            
            # 获取编码器设置
            codec = self.config.get("video_processing.codec", "libx264")
            if self.gpu_utils.gpu_available and "nvenc" in codec:
                video_codec = "h264_nvenc"  # 使用NVIDIA硬件编码
                encoding_params = {
                    'vcodec': video_codec,
                    'preset': 'fast',
                    'b:v': self.config.get("video_processing.bitrate", "5M"),
                    'maxrate': '10M',
                    'bufsize': '10M'
                }
            else:
                video_codec = "libx264"  # 使用CPU编码
                encoding_params = {
                    'vcodec': video_codec,
                    'preset': 'medium',
                    'crf': 23,
                    'b:v': self.config.get("video_processing.bitrate", "5M")
                }
            
            # 尝试包含音频（如果原视频有音频）
            try:
                input_stream = ffmpeg.input(str(reference_video))
                output = ffmpeg.output(
                    video_stream['v'],
                    input_stream['a'],
                    str(output_path),
                    **encoding_params
                )
            except:
                # 如果没有音频，只编码视频
                output = ffmpeg.output(
                    video_stream['v'],
                    str(output_path),
                    **encoding_params
                )
            
            # 运行FFmpeg命令
            ffmpeg.run(output, overwrite_output=True, quiet=True)
            logging.info(f"视频编码完成: {output_path}")
            return True
            
        except Exception as e:
            logging.error(f"视频编码失败: {e}")
            # 尝试使用更简单的编码设置
            try:
                logging.info("尝试使用简化编码设置...")
                frame_pattern = str(frame_files[0].parent / "processed_frame_%06d.png")
                video_stream = ffmpeg.input(frame_pattern, framerate=30)
                
                output = ffmpeg.output(
                    video_stream['v'],
                    str(output_path),
                    vcodec='libx264',
                    preset='ultrafast',
                    crf=28
                )
                
                ffmpeg.run(output, overwrite_output=True, quiet=True)
                logging.info(f"简化编码成功: {output_path}")
                return True
                
            except Exception as e2:
                logging.error(f"简化编码也失败: {e2}")
                return False
    
    def _apply_effects(self, frame: np.ndarray, frame_number: int) -> np.ndarray:
        """
        对帧应用所有效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号
            
        Returns:
            处理后的帧
        """
        processed_frame = frame.copy()
        
        try:
            # 裁切效果
            if self.crop_effect.enabled:
                processed_frame = self.crop_effect.apply(processed_frame)
            
            # 边框效果
            if self.border_effect.enabled:
                processed_frame = self.border_effect.apply(processed_frame, frame_number)
            
            # 纹理遮盖
            if self.texture_effect.enabled:
                processed_frame = self.texture_effect.apply(processed_frame, frame_number)
            
            # 噪声效果（可能插入噪声帧）
            if self.noise_effect.enabled:
                if self.noise_effect.should_insert_noise(frame_number):
                    processed_frame = self.noise_effect.apply(processed_frame, frame_number)
            
            return processed_frame
            
        except Exception as e:
            logging.error(f"效果应用失败 (帧 {frame_number}): {e}")
            return frame
    
    def _modify_output_md5(self, output_path: Path) -> bool:
        """修改输出文件的MD5值"""
        try:
            method = self.config.get("md5_modification.method", "metadata_injection")
            success = MD5Utils.modify_md5_smart(output_path, method=method)
            
            if success:
                logging.info(f"MD5修改成功: {output_path}")
            else:
                logging.warning(f"MD5修改失败: {output_path}")
                
            return success
            
        except Exception as e:
            logging.error(f"MD5修改异常: {e}")
            return False
    
    async def process_videos_async(self, input_paths: List[Union[str, Path]],
                                 output_dir: Union[str, Path],
                                 progress_callback: Optional[Callable] = None) -> List[bool]:
        """
        异步批量处理视频
        
        Args:
            input_paths: 输入文件路径列表
            output_dir: 输出目录
            progress_callback: 进度回调
            
        Returns:
            处理结果列表
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 准备任务
        tasks = []
        for input_path in input_paths:
            input_path = Path(input_path)
            output_path = output_dir / f"{input_path.stem}_processed{input_path.suffix}"
            
            async def process_task(inp, outp):
                return await self.async_utils.run_in_executor(
                    self.process_video, inp, outp, progress_callback
                )
            
            tasks.append(process_task(input_path, output_path))
        
        # 执行批量处理
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        success_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logging.error(f"异步处理失败 {input_paths[i]}: {result}")
                success_results.append(False)
            else:
                success_results.append(result)
        
        return success_results
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """
        获取处理统计信息
        
        Returns:
            统计信息字典
        """
        current_time = time.time()
        elapsed_time = current_time - self.stats['start_time'] if self.stats['start_time'] > 0 else 0
        
        fps = self.stats['processed_frames'] / elapsed_time if elapsed_time > 0 else 0
        
        return {
            'processed_frames': self.stats['processed_frames'],
            'total_frames': self.stats['total_frames'],
            'progress_percent': (self.stats['processed_frames'] / self.stats['total_frames'] * 100) 
                              if self.stats['total_frames'] > 0 else 0,
            'elapsed_time': elapsed_time,
            'fps': fps,
            'eta': (self.stats['total_frames'] - self.stats['processed_frames']) / fps if fps > 0 else 0
        }
    
    def preview_effects(self, frame: np.ndarray, 
                       effects: List[str] = None) -> Dict[str, np.ndarray]:
        """
        预览效果应用结果
        
        Args:
            frame: 输入帧
            effects: 要预览的效果列表
            
        Returns:
            效果预览字典
        """
        if effects is None:
            effects = ['crop', 'border', 'noise', 'texture']
        
        previews = {'original': frame.copy()}
        
        for effect_name in effects:
            try:
                if effect_name == 'crop' and self.crop_effect.enabled:
                    preview = self.crop_effect.apply(frame)
                    previews['crop'] = preview
                    
                elif effect_name == 'border' and self.border_effect.enabled:
                    preview = self.border_effect.apply(frame, 0)
                    previews['border'] = preview
                    
                elif effect_name == 'noise' and self.noise_effect.enabled:
                    preview = self.noise_effect.apply(frame, 0)
                    previews['noise'] = preview
                    
                elif effect_name == 'texture' and self.texture_effect.enabled:
                    preview = self.texture_effect.apply(frame, 0)
                    previews['texture'] = preview
                    
                elif effect_name == 'all':
                    preview = self._apply_effects(frame, 0)
                    previews['all_effects'] = preview
                    
            except Exception as e:
                logging.error(f"效果预览失败 {effect_name}: {e}")
        
        return previews
    
    def cleanup(self):
        """清理资源"""
        try:
            self.async_utils.cleanup()
            self.gpu_utils.clear_memory()
            
            # 清理临时文件
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir, ignore_errors=True)
                
        except Exception as e:
            logging.error(f"资源清理失败: {e}")