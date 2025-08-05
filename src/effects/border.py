"""
视频边框效果模块
提供各种边框样式和动态边框效果
"""

import cv2
import numpy as np
import random
import math
import logging
from typing import Tuple, List, Dict, Any, Optional
from ..utils.gpu_utils import gpu_utils

class BorderEffect:
    """视频边框效果类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化边框效果
        
        Args:
            config: 边框配置
        """
        self.config = config
        self.enabled = config.get('enabled', False)
        self.width = config.get('width', 10)
        self.color = config.get('color', [255, 255, 255])
        self.style = config.get('style', 'solid')
        self.random_color = config.get('random_color', False)
        
        # 支持的边框样式
        self.styles = {
            'solid': self._solid_border,
            'dashed': self._dashed_border,
            'dotted': self._dotted_border,
            'double': self._double_border,
            'gradient': self._gradient_border,
            'shadow': self._shadow_border,
            'rounded': self._rounded_border,
            'decorative': self._decorative_border
        }
    
    def apply(self, frame: np.ndarray, frame_number: int = 0) -> np.ndarray:
        """
        对帧应用边框效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号（用于动画效果）
            
        Returns:
            添加边框后的帧
        """
        if not self.enabled:
            return frame
            
        try:
            # 动态颜色变化
            border_color = self._get_border_color(frame_number)
            
            # 应用对应的边框样式
            style_func = self.styles.get(self.style, self._solid_border)
            return style_func(frame, border_color, frame_number)
            
        except Exception as e:
            logging.error(f"边框处理失败: {e}")
            return frame
    
    def _get_border_color(self, frame_number: int) -> Tuple[int, int, int]:
        """
        获取边框颜色
        
        Args:
            frame_number: 帧编号
            
        Returns:
            边框颜色 (B, G, R)
        """
        if self.random_color:
            # 每100帧变化一次颜色
            if frame_number % 100 == 0:
                return (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            
        # 动态色彩变化（呼吸效果）
        if self.config.get('breathing_effect', False):
            intensity = (math.sin(frame_number * 0.1) + 1) * 0.5  # 0-1之间
            base_color = np.array(self.color)
            return tuple((base_color * intensity).astype(int))
            
        return tuple(self.color)
    
    def _solid_border(self, frame: np.ndarray, color: Tuple[int, int, int], 
                     frame_number: int) -> np.ndarray:
        """
        实心边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        
        # 创建带边框的画布
        bordered_frame = np.full((h + 2*border_width, w + 2*border_width, 3), 
                               color, dtype=np.uint8)
        
        # 将原图放在中央
        bordered_frame[border_width:h+border_width, border_width:w+border_width] = frame
        
        return bordered_frame
    
    def _dashed_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                      frame_number: int) -> np.ndarray:
        """
        虚线边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加虚线边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        dash_length = border_width * 2
        
        # 先创建实心边框
        bordered_frame = self._solid_border(frame, color, frame_number)
        
        # 绘制虚线效果
        for y in range(0, h + 2*border_width, dash_length * 2):
            for x in range(0, w + 2*border_width, dash_length * 2):
                # 上边框
                if y < border_width:
                    cv2.rectangle(bordered_frame, 
                                (x, 0), (x + dash_length, border_width),
                                (0, 0, 0), -1)
                # 下边框
                if y > h:
                    cv2.rectangle(bordered_frame,
                                (x, h + border_width), (x + dash_length, h + 2*border_width),
                                (0, 0, 0), -1)
                
        return bordered_frame
    
    def _dotted_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                      frame_number: int) -> np.ndarray:
        """
        点状边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加点状边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        dot_spacing = border_width
        
        # 先创建黑色边框
        bordered_frame = self._solid_border(frame, (0, 0, 0), frame_number)
        
        # 绘制点状效果
        for y in range(border_width//2, h + 2*border_width, dot_spacing):
            for x in range(border_width//2, w + 2*border_width, dot_spacing):
                if (y < border_width or y > h + border_width or 
                    x < border_width or x > w + border_width):
                    cv2.circle(bordered_frame, (x, y), border_width//3, color, -1)
                    
        return bordered_frame
    
    def _double_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                      frame_number: int) -> np.ndarray:
        """
        双层边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加双层边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        
        # 外层边框
        bordered_frame = np.full((h + 2*border_width, w + 2*border_width, 3),
                               color, dtype=np.uint8)
        
        # 内层边框（稍浅的颜色）
        inner_color = tuple(min(255, c + 50) for c in color)
        inner_width = border_width // 3
        
        cv2.rectangle(bordered_frame,
                     (inner_width, inner_width),
                     (w + 2*border_width - inner_width, h + 2*border_width - inner_width),
                     inner_color, inner_width)
        
        # 放置原图
        bordered_frame[border_width:h+border_width, border_width:w+border_width] = frame
        
        return bordered_frame
    
    def _gradient_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                        frame_number: int) -> np.ndarray:
        """
        渐变边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加渐变边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        
        # 创建画布
        bordered_frame = np.zeros((h + 2*border_width, w + 2*border_width, 3), dtype=np.uint8)
        
        # 创建渐变
        for i in range(border_width):
            intensity = 1.0 - (i / border_width)
            gradient_color = tuple(int(c * intensity) for c in color)
            
            # 绘制渐变层
            cv2.rectangle(bordered_frame,
                         (i, i),
                         (w + 2*border_width - i, h + 2*border_width - i),
                         gradient_color, 1)
        
        # 放置原图
        bordered_frame[border_width:h+border_width, border_width:w+border_width] = frame
        
        return bordered_frame
    
    def _shadow_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                      frame_number: int) -> np.ndarray:
        """
        阴影边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加阴影边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        shadow_offset = border_width // 2
        
        # 创建画布
        bordered_frame = np.zeros((h + 2*border_width, w + 2*border_width, 3), dtype=np.uint8)
        
        # 绘制阴影
        shadow_color = (50, 50, 50)  # 深灰色阴影
        cv2.rectangle(bordered_frame,
                     (shadow_offset, shadow_offset),
                     (w + border_width + shadow_offset, h + border_width + shadow_offset),
                     shadow_color, -1)
        
        # 绘制主边框
        cv2.rectangle(bordered_frame,
                     (0, 0), (w + border_width, h + border_width),
                     color, border_width//2)
        
        # 放置原图
        bordered_frame[border_width//2:h+border_width//2, border_width//2:w+border_width//2] = frame
        
        return bordered_frame
    
    def _rounded_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                       frame_number: int) -> np.ndarray:
        """
        圆角边框
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加圆角边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        radius = border_width * 2
        
        # 创建带边框的画布
        bordered_frame = np.full((h + 2*border_width, w + 2*border_width, 3),
                               color, dtype=np.uint8)
        
        # 创建圆角遮罩
        mask = np.zeros((h + 2*border_width, w + 2*border_width), dtype=np.uint8)
        
        # 绘制圆角矩形
        cv2.rectangle(mask, (radius, 0), (w + 2*border_width - radius, h + 2*border_width), 255, -1)
        cv2.rectangle(mask, (0, radius), (w + 2*border_width, h + 2*border_width - radius), 255, -1)
        
        # 绘制四个圆角
        cv2.circle(mask, (radius, radius), radius, 255, -1)
        cv2.circle(mask, (w + 2*border_width - radius, radius), radius, 255, -1)
        cv2.circle(mask, (radius, h + 2*border_width - radius), radius, 255, -1)
        cv2.circle(mask, (w + 2*border_width - radius, h + 2*border_width - radius), radius, 255, -1)
        
        # 应用遮罩
        bordered_frame[mask == 0] = 0
        
        # 放置原图
        bordered_frame[border_width:h+border_width, border_width:w+border_width] = frame
        
        return bordered_frame
    
    def _decorative_border(self, frame: np.ndarray, color: Tuple[int, int, int],
                          frame_number: int) -> np.ndarray:
        """
        装饰性边框（带图案）
        
        Args:
            frame: 输入帧
            color: 边框颜色
            frame_number: 帧编号
            
        Returns:
            添加装饰边框的帧
        """
        h, w = frame.shape[:2]
        border_width = self.width
        
        # 先创建基础边框
        bordered_frame = self._solid_border(frame, color, frame_number)
        
        # 添加装饰图案
        pattern_size = border_width // 2
        
        # 在边框上绘制装饰图案
        for x in range(pattern_size, w + 2*border_width, pattern_size * 2):
            # 上边框装饰
            cv2.circle(bordered_frame, (x, border_width//2), pattern_size//2, (255, 255, 255), -1)
            # 下边框装饰
            cv2.circle(bordered_frame, (x, h + border_width + border_width//2), pattern_size//2, (255, 255, 255), -1)
            
        for y in range(pattern_size, h + 2*border_width, pattern_size * 2):
            # 左边框装饰
            cv2.circle(bordered_frame, (border_width//2, y), pattern_size//2, (255, 255, 255), -1)
            # 右边框装饰
            cv2.circle(bordered_frame, (w + border_width + border_width//2, y), pattern_size//2, (255, 255, 255), -1)
        
        return bordered_frame
    
    def animate_border(self, frame: np.ndarray, frame_number: int,
                      animation_type: str = 'pulse') -> np.ndarray:
        """
        动画边框效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号
            animation_type: 动画类型 ('pulse', 'rotate', 'wave')
            
        Returns:
            带动画边框的帧
        """
        if animation_type == 'pulse':
            # 脉冲效果
            pulse_factor = (math.sin(frame_number * 0.2) + 1) * 0.5
            self.width = int(self.config.get('width', 10) * (0.5 + pulse_factor))
            
        elif animation_type == 'rotate':
            # 旋转效果（改变颜色）
            angle = (frame_number * 5) % 360
            r = int(128 + 127 * math.sin(math.radians(angle)))
            g = int(128 + 127 * math.sin(math.radians(angle + 120)))
            b = int(128 + 127 * math.sin(math.radians(angle + 240)))
            self.color = [b, g, r]  # BGR格式
            
        elif animation_type == 'wave':
            # 波浪效果
            wave_offset = int(10 * math.sin(frame_number * 0.1))
            self.width = max(1, self.config.get('width', 10) + wave_offset)
        
        return self.apply(frame, frame_number)
    
    def get_border_preview(self, frame: np.ndarray, 
                          styles: List[str] = None) -> Dict[str, np.ndarray]:
        """
        生成不同样式的边框预览
        
        Args:
            frame: 输入帧
            styles: 要预览的样式列表
            
        Returns:
            样式预览字典
        """
        if styles is None:
            styles = list(self.styles.keys())
            
        previews = {}
        original_style = self.style
        
        for style in styles:
            self.style = style
            try:
                preview = self.apply(frame, 0)
                previews[style] = preview
            except Exception as e:
                logging.error(f"样式 {style} 预览失败: {e}")
                
        self.style = original_style  # 恢复原始样式
        return previews