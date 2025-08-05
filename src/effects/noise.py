"""
视频噪声插帧效果模块
提供各种噪声类型和随机插帧功能
"""

import cv2
import numpy as np
import random
import math
import logging
from typing import List, Dict, Any, Optional, Tuple
from ..utils.gpu_utils import gpu_utils

class NoiseEffect:
    """视频噪声插帧效果类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化噪声效果
        
        Args:
            config: 噪声配置
        """
        self.config = config
        self.enabled = config.get('enabled', False)
        self.probability = config.get('probability', 0.1)
        self.intensity = config.get('intensity', 0.3)
        self.noise_type = config.get('type', 'gaussian')
        self.insert_frequency = config.get('insert_frequency', 10)
        
        # 支持的噪声类型
        self.noise_types = {
            'gaussian': self._gaussian_noise,
            'salt_pepper': self._salt_pepper_noise,
            'poisson': self._poisson_noise,
            'speckle': self._speckle_noise,
            'uniform': self._uniform_noise,
            'impulse': self._impulse_noise,
            'periodic': self._periodic_noise,
            'film_grain': self._film_grain_noise
        }
        
        # 噪声帧缓存
        self.noise_frames_cache = []
        self.frame_counter = 0
    
    def should_insert_noise(self, frame_number: int) -> bool:
        """
        判断是否应该插入噪声帧
        
        Args:
            frame_number: 帧编号
            
        Returns:
            是否插入噪声
        """
        if not self.enabled:
            return False
            
        # 基于概率的随机插入
        if random.random() < self.probability:
            return True
            
        # 基于固定频率的插入
        if self.insert_frequency > 0 and frame_number % self.insert_frequency == 0:
            return True
            
        return False
    
    def apply(self, frame: np.ndarray, frame_number: int = 0) -> np.ndarray:
        """
        对帧应用噪声效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号
            
        Returns:
            添加噪声后的帧
        """
        if not self.enabled:
            return frame
            
        try:
            # 选择噪声类型
            noise_func = self.noise_types.get(self.noise_type, self._gaussian_noise)
            
            # 应用噪声
            noisy_frame = noise_func(frame, self.intensity)
            
            return noisy_frame
            
        except Exception as e:
            logging.error(f"噪声处理失败: {e}")
            return frame
    
    def _gaussian_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        高斯噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加高斯噪声的帧
        """
        if gpu_utils.gpu_available:
            return gpu_utils.add_noise_gpu(frame, intensity)
        
        # CPU版本
        noise = np.random.normal(0, intensity * 255, frame.shape).astype(np.float32)
        noisy_frame = frame.astype(np.float32) + noise
        return np.clip(noisy_frame, 0, 255).astype(np.uint8)
    
    def _salt_pepper_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        椒盐噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加椒盐噪声的帧
        """
        noisy_frame = frame.copy()
        h, w = frame.shape[:2]
        
        # 计算噪声点数量
        num_noise = int(intensity * h * w * 0.1)
        
        # 添加盐噪声（白点）
        for _ in range(num_noise // 2):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            noisy_frame[y, x] = 255
            
        # 添加胡椒噪声（黑点）
        for _ in range(num_noise // 2):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            noisy_frame[y, x] = 0
            
        return noisy_frame
    
    def _poisson_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        泊松噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加泊松噪声的帧
        """
        # 将图像归一化到0-1范围
        normalized = frame.astype(np.float32) / 255.0
        
        # 应用泊松噪声
        lambda_val = normalized * (1.0 / intensity)
        noisy = np.random.poisson(lambda_val) * intensity
        
        # 重新缩放到0-255
        noisy_frame = np.clip(noisy * 255, 0, 255).astype(np.uint8)
        
        return noisy_frame
    
    def _speckle_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        散斑噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加散斑噪声的帧
        """
        noise = np.random.randn(*frame.shape) * intensity
        noisy_frame = frame.astype(np.float32) * (1 + noise)
        return np.clip(noisy_frame, 0, 255).astype(np.uint8)
    
    def _uniform_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        均匀噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加均匀噪声的帧
        """
        noise_range = intensity * 255
        noise = np.random.uniform(-noise_range, noise_range, frame.shape)
        noisy_frame = frame.astype(np.float32) + noise
        return np.clip(noisy_frame, 0, 255).astype(np.uint8)
    
    def _impulse_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        脉冲噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加脉冲噪声的帧
        """
        noisy_frame = frame.copy()
        h, w = frame.shape[:2]
        
        # 随机选择像素位置
        mask = np.random.random((h, w)) < intensity * 0.1
        
        # 随机设置为0或255
        impulse_values = np.random.choice([0, 255], size=(h, w))
        
        if len(frame.shape) == 3:
            mask = np.stack([mask] * 3, axis=2)
            impulse_values = np.stack([impulse_values] * 3, axis=2)
            
        noisy_frame[mask] = impulse_values[mask]
        
        return noisy_frame
    
    def _periodic_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        周期性噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加周期性噪声的帧
        """
        h, w = frame.shape[:2]
        
        # 创建周期性噪声模式
        x = np.arange(w)
        y = np.arange(h)
        X, Y = np.meshgrid(x, y)
        
        # 多频率正弦波叠加
        noise = np.zeros((h, w))
        frequencies = [0.01, 0.02, 0.05]
        
        for freq in frequencies:
            noise += np.sin(2 * np.pi * freq * X) + np.sin(2 * np.pi * freq * Y)
        
        # 归一化并应用强度
        noise = (noise / len(frequencies)) * intensity * 127
        
        if len(frame.shape) == 3:
            noise = np.stack([noise] * 3, axis=2)
        
        noisy_frame = frame.astype(np.float32) + noise
        return np.clip(noisy_frame, 0, 255).astype(np.uint8)
    
    def _film_grain_noise(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """
        胶片颗粒噪声
        
        Args:
            frame: 输入帧
            intensity: 噪声强度
            
        Returns:
            添加胶片颗粒噪声的帧
        """
        # 胶片颗粒效果结合了多种噪声
        h, w = frame.shape[:2]
        
        # 基础高斯噪声
        base_noise = np.random.normal(0, intensity * 50, (h, w))
        
        # 添加一些大颗粒
        large_grain = np.random.normal(0, intensity * 100, (h//4, w//4))
        large_grain = cv2.resize(large_grain, (w, h), interpolation=cv2.INTER_CUBIC)
        
        # 组合噪声
        combined_noise = base_noise + large_grain * 0.3
        
        if len(frame.shape) == 3:
            combined_noise = np.stack([combined_noise] * 3, axis=2)
        
        noisy_frame = frame.astype(np.float32) + combined_noise
        return np.clip(noisy_frame, 0, 255).astype(np.uint8)
    
    def generate_noise_frame(self, reference_frame: np.ndarray, 
                           noise_intensity: float = None) -> np.ndarray:
        """
        生成纯噪声帧
        
        Args:
            reference_frame: 参考帧（用于确定尺寸）
            noise_intensity: 噪声强度，默认使用配置值
            
        Returns:
            噪声帧
        """
        intensity = noise_intensity or self.intensity
        h, w = reference_frame.shape[:2]
        channels = reference_frame.shape[2] if len(reference_frame.shape) == 3 else 1
        
        # 生成随机噪声作为基础
        if channels == 3:
            noise_frame = np.random.randint(0, 256, (h, w, 3), dtype=np.uint8)
        else:
            noise_frame = np.random.randint(0, 256, (h, w), dtype=np.uint8)
        
        # 应用指定的噪声类型
        noise_func = self.noise_types.get(self.noise_type, self._gaussian_noise)
        processed_noise = noise_func(noise_frame, intensity)
        
        return processed_noise
    
    def insert_noise_frames(self, frames: List[np.ndarray], 
                           insertion_pattern: str = 'random') -> List[np.ndarray]:
        """
        在帧序列中插入噪声帧
        
        Args:
            frames: 原始帧列表
            insertion_pattern: 插入模式 ('random', 'periodic', 'burst')
            
        Returns:
            插入噪声帧后的序列
        """
        if not self.enabled or not frames:
            return frames
            
        result_frames = []
        
        if insertion_pattern == 'random':
            for i, frame in enumerate(frames):
                result_frames.append(frame)
                
                if self.should_insert_noise(i):
                    noise_frame = self.generate_noise_frame(frame)
                    result_frames.append(noise_frame)
                    
        elif insertion_pattern == 'periodic':
            for i, frame in enumerate(frames):
                result_frames.append(frame)
                
                if i > 0 and i % self.insert_frequency == 0:
                    noise_frame = self.generate_noise_frame(frame)
                    result_frames.append(noise_frame)
                    
        elif insertion_pattern == 'burst':
            # 在随机位置插入连续的噪声帧
            burst_positions = random.sample(range(len(frames)), 
                                          min(3, len(frames) // 10))
            burst_length = 2
            
            i = 0
            while i < len(frames):
                result_frames.append(frames[i])
                
                if i in burst_positions:
                    for _ in range(burst_length):
                        noise_frame = self.generate_noise_frame(frames[i])
                        result_frames.append(noise_frame)
                        
                i += 1
        
        return result_frames
    
    def apply_temporal_noise(self, frames: List[np.ndarray]) -> List[np.ndarray]:
        """
        应用时域噪声（帧间闪烁等）
        
        Args:
            frames: 输入帧序列
            
        Returns:
            应用时域噪声后的帧序列
        """
        if not self.enabled or len(frames) < 2:
            return frames
            
        result_frames = []
        
        for i, frame in enumerate(frames):
            # 基础噪声
            noisy_frame = self.apply(frame, i)
            
            # 时域闪烁效果
            if i > 0 and random.random() < 0.05:  # 5%概率闪烁
                flicker_intensity = random.uniform(0.8, 1.2)
                noisy_frame = (noisy_frame.astype(np.float32) * flicker_intensity).clip(0, 255).astype(np.uint8)
            
            result_frames.append(noisy_frame)
            
        return result_frames
    
    def get_noise_preview(self, frame: np.ndarray) -> Dict[str, np.ndarray]:
        """
        生成不同噪声类型的预览
        
        Args:
            frame: 输入帧
            
        Returns:
            噪声预览字典
        """
        previews = {}
        
        for noise_type in self.noise_types.keys():
            try:
                noise_func = self.noise_types[noise_type]
                preview = noise_func(frame, self.intensity)
                previews[noise_type] = preview
            except Exception as e:
                logging.error(f"噪声类型 {noise_type} 预览失败: {e}")
                
        return previews
    
    def adjust_noise_by_content(self, frame: np.ndarray) -> float:
        """
        根据帧内容调整噪声强度
        
        Args:
            frame: 输入帧
            
        Returns:
            调整后的噪声强度
        """
        # 计算帧的复杂度（边缘密度）
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / (frame.shape[0] * frame.shape[1])
        
        # 复杂度高的区域减少噪声，简单区域增加噪声
        adjusted_intensity = self.intensity * (1.5 - edge_density)
        
        return max(0.1, min(1.0, adjusted_intensity))