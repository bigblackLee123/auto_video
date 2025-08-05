"""
视频裁切效果模块
提供智能裁切和随机裁切功能
"""

import cv2
import numpy as np
import random
import logging
from typing import Tuple, Optional, Dict, Any, List
from ..utils.gpu_utils import gpu_utils

class CropEffect:
    """视频裁切效果类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化裁切效果
        
        Args:
            config: 裁切配置
        """
        self.config = config
        self.enabled = config.get('enabled', False)
        self.random_crop = config.get('random_crop', False)
        self.crop_percentage = config.get('crop_percentage', 0.9)
        
    def apply(self, frame: np.ndarray, 
              crop_params: Optional[Dict[str, int]] = None) -> np.ndarray:
        """
        对帧应用裁切效果
        
        Args:
            frame: 输入帧
            crop_params: 裁切参数 {'x': x, 'y': y, 'width': w, 'height': h}
            
        Returns:
            裁切后的帧
        """
        if not self.enabled:
            return frame
            
        try:
            if crop_params:
                return self._crop_with_params(frame, crop_params)
            elif self.random_crop:
                return self._random_crop(frame)
            else:
                return self._center_crop(frame)
                
        except Exception as e:
            logging.error(f"裁切处理失败: {e}")
            return frame
    
    def _crop_with_params(self, frame: np.ndarray, 
                         params: Dict[str, int]) -> np.ndarray:
        """
        使用指定参数裁切
        
        Args:
            frame: 输入帧
            params: 裁切参数
            
        Returns:
            裁切后的帧
        """
        h, w = frame.shape[:2]
        
        x = max(0, min(params.get('x', 0), w))
        y = max(0, min(params.get('y', 0), h))
        width = min(params.get('width', w), w - x)
        height = min(params.get('height', h), h - y)
        
        return frame[y:y+height, x:x+width]
    
    def _center_crop(self, frame: np.ndarray) -> np.ndarray:
        """
        中心裁切
        
        Args:
            frame: 输入帧
            
        Returns:
            裁切后的帧
        """
        h, w = frame.shape[:2]
        
        # 根据配置或默认值计算目标尺寸
        target_width = self.config.get('width', int(w * self.crop_percentage))
        target_height = self.config.get('height', int(h * self.crop_percentage))
        
        # 确保目标尺寸不超过原始尺寸
        target_width = min(target_width, w)
        target_height = min(target_height, h)
        
        # 计算裁切起始位置（中心对齐）
        start_x = (w - target_width) // 2
        start_y = (h - target_height) // 2
        
        return frame[start_y:start_y+target_height, start_x:start_x+target_width]
    
    def _random_crop(self, frame: np.ndarray) -> np.ndarray:
        """
        随机位置裁切
        
        Args:
            frame: 输入帧
            
        Returns:
            裁切后的帧
        """
        h, w = frame.shape[:2]
        
        # 计算裁切尺寸
        crop_ratio = random.uniform(0.7, self.crop_percentage)
        target_width = int(w * crop_ratio)
        target_height = int(h * crop_ratio)
        
        # 随机选择裁切起始位置
        max_x = w - target_width
        max_y = h - target_height
        
        start_x = random.randint(0, max(0, max_x))
        start_y = random.randint(0, max(0, max_y))
        
        return frame[start_y:start_y+target_height, start_x:start_x+target_width]
    
    def smart_crop(self, frame: np.ndarray, 
                   target_ratio: Optional[float] = None) -> np.ndarray:
        """
        智能裁切（保持重要内容）
        
        Args:
            frame: 输入帧
            target_ratio: 目标宽高比
            
        Returns:
            裁切后的帧
        """
        if not self.enabled:
            return frame
            
        try:
            h, w = frame.shape[:2]
            
            if target_ratio is None:
                target_ratio = self.config.get('target_ratio', w / h)
            
            # 计算新的尺寸
            if w / h > target_ratio:
                # 宽度过大，需要裁切宽度
                new_width = int(h * target_ratio)
                new_height = h
            else:
                # 高度过大，需要裁切高度
                new_width = w
                new_height = int(w / target_ratio)
            
            # 检测重要区域（简化的显著性检测）
            center_x, center_y = self._detect_important_region(frame)
            
            # 基于重要区域计算裁切位置
            start_x = max(0, min(center_x - new_width // 2, w - new_width))
            start_y = max(0, min(center_y - new_height // 2, h - new_height))
            
            return frame[start_y:start_y+new_height, start_x:start_x+new_width]
            
        except Exception as e:
            logging.error(f"智能裁切失败: {e}")
            return self._center_crop(frame)
    
    def _detect_important_region(self, frame: np.ndarray) -> Tuple[int, int]:
        """
        检测图像中的重要区域
        
        Args:
            frame: 输入帧
            
        Returns:
            重要区域的中心坐标 (x, y)
        """
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
            
            # 使用Sobel算子检测边缘
            sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            sobel = np.sqrt(sobel_x**2 + sobel_y**2)
            
            # 高斯模糊以平滑显著性图
            saliency = cv2.GaussianBlur(sobel, (15, 15), 0)
            
            # 找到最大显著性区域
            _, _, _, max_loc = cv2.minMaxLoc(saliency.astype(np.uint8))
            
            return max_loc
            
        except Exception as e:
            logging.error(f"重要区域检测失败: {e}")
            h, w = frame.shape[:2]
            return w // 2, h // 2  # 返回中心点
    
    def get_crop_suggestions(self, frame: np.ndarray, 
                           num_suggestions: int = 3) -> List[Dict[str, int]]:
        """
        生成多个裁切建议
        
        Args:
            frame: 输入帧
            num_suggestions: 建议数量
            
        Returns:
            裁切建议列表
        """
        suggestions = []
        h, w = frame.shape[:2]
        
        try:
            # 中心裁切
            center_crop = {
                'x': w // 4,
                'y': h // 4,
                'width': w // 2,
                'height': h // 2,
                'type': 'center'
            }
            suggestions.append(center_crop)
            
            # 智能裁切
            center_x, center_y = self._detect_important_region(frame)
            smart_crop = {
                'x': max(0, center_x - w // 4),
                'y': max(0, center_y - h // 4),
                'width': min(w // 2, w - max(0, center_x - w // 4)),
                'height': min(h // 2, h - max(0, center_y - h // 4)),
                'type': 'smart'
            }
            suggestions.append(smart_crop)
            
            # 随机裁切建议
            for i in range(num_suggestions - 2):
                crop_ratio = random.uniform(0.6, 0.9)
                crop_w = int(w * crop_ratio)
                crop_h = int(h * crop_ratio)
                
                random_crop = {
                    'x': random.randint(0, w - crop_w),
                    'y': random.randint(0, h - crop_h),
                    'width': crop_w,
                    'height': crop_h,
                    'type': f'random_{i+1}'
                }
                suggestions.append(random_crop)
                
        except Exception as e:
            logging.error(f"生成裁切建议失败: {e}")
            
        return suggestions[:num_suggestions]
    
    def preview_crop(self, frame: np.ndarray, 
                    crop_params: Dict[str, int]) -> np.ndarray:
        """
        预览裁切效果（添加裁切框）
        
        Args:
            frame: 输入帧
            crop_params: 裁切参数
            
        Returns:
            带裁切框的预览帧
        """
        preview_frame = frame.copy()
        
        x = crop_params.get('x', 0)
        y = crop_params.get('y', 0)
        width = crop_params.get('width', frame.shape[1])
        height = crop_params.get('height', frame.shape[0])
        
        # 绘制裁切框
        cv2.rectangle(preview_frame, (x, y), (x + width, y + height), (0, 255, 0), 2)
        
        # 添加半透明遮罩到裁切区域外
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        mask[y:y+height, x:x+width] = 255
        
        overlay = frame.copy()
        overlay[mask == 0] = overlay[mask == 0] * 0.5
        
        return overlay