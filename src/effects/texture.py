"""
视频纹理遮盖效果模块
提供透明度纹理叠加和各种混合模式
"""

import cv2
import numpy as np
import random
import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from ..utils.gpu_utils import gpu_utils

class TextureEffect:
    """视频纹理遮盖效果类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化纹理效果
        
        Args:
            config: 纹理配置
        """
        self.config = config
        self.enabled = config.get('enabled', False)
        self.texture_path = config.get('texture_path', 'assets/textures/')
        self.opacity = config.get('opacity', 0.3)
        self.blend_mode = config.get('blend_mode', 'overlay')
        self.random_texture = config.get('random_texture', True)
        self.scale_factor = config.get('scale_factor', 1.0)
        
        # 加载纹理库
        self.textures = self._load_textures()
        self.current_texture = None
        
        # 支持的混合模式
        self.blend_modes = {
            'normal': self._blend_normal,
            'multiply': self._blend_multiply,
            'screen': self._blend_screen,
            'overlay': self._blend_overlay,
            'soft_light': self._blend_soft_light,
            'hard_light': self._blend_hard_light,
            'color_dodge': self._blend_color_dodge,
            'color_burn': self._blend_color_burn,
            'darken': self._blend_darken,
            'lighten': self._blend_lighten,
            'difference': self._blend_difference,
            'exclusion': self._blend_exclusion
        }
    
    def _load_textures(self) -> List[np.ndarray]:
        """
        加载纹理文件
        
        Returns:
            纹理列表
        """
        textures = []
        texture_dir = Path(self.texture_path)
        
        if not texture_dir.exists():
            logging.warning(f"纹理目录不存在: {texture_dir}")
            # 创建一些程序生成的纹理
            textures.extend(self._generate_procedural_textures())
            return textures
        
        # 支持的图像格式
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tga'}
        
        try:
            for file_path in texture_dir.iterdir():
                if file_path.suffix.lower() in image_extensions:
                    try:
                        texture = cv2.imread(str(file_path), cv2.IMREAD_COLOR)
                        if texture is not None:
                            textures.append(texture)
                            logging.info(f"加载纹理: {file_path.name}")
                    except Exception as e:
                        logging.error(f"加载纹理失败 {file_path}: {e}")
                        
        except Exception as e:
            logging.error(f"遍历纹理目录失败: {e}")
        
        # 如果没有找到纹理文件，生成程序纹理
        if not textures:
            textures.extend(self._generate_procedural_textures())
            
        return textures
    
    def _generate_procedural_textures(self) -> List[np.ndarray]:
        """
        生成程序化纹理
        
        Returns:
            程序生成的纹理列表
        """
        textures = []
        size = (512, 512)
        
        try:
            # 噪声纹理
            noise_texture = self._generate_noise_texture(size)
            textures.append(noise_texture)
            
            # 条纹纹理
            stripe_texture = self._generate_stripe_texture(size)
            textures.append(stripe_texture)
            
            # 网格纹理
            grid_texture = self._generate_grid_texture(size)
            textures.append(grid_texture)
            
            # 波浪纹理
            wave_texture = self._generate_wave_texture(size)
            textures.append(wave_texture)
            
            # 云朵纹理
            cloud_texture = self._generate_cloud_texture(size)
            textures.append(cloud_texture)
            
            logging.info(f"生成了 {len(textures)} 个程序纹理")
            
        except Exception as e:
            logging.error(f"生成程序纹理失败: {e}")
            
        return textures
    
    def _generate_noise_texture(self, size: Tuple[int, int]) -> np.ndarray:
        """生成噪声纹理"""
        h, w = size
        noise = np.random.randint(0, 256, (h, w), dtype=np.uint8)
        return cv2.cvtColor(noise, cv2.COLOR_GRAY2BGR)
    
    def _generate_stripe_texture(self, size: Tuple[int, int]) -> np.ndarray:
        """生成条纹纹理"""
        h, w = size
        texture = np.zeros((h, w, 3), dtype=np.uint8)
        
        stripe_width = 20
        for i in range(0, h, stripe_width * 2):
            texture[i:i+stripe_width, :] = 255
            
        return texture
    
    def _generate_grid_texture(self, size: Tuple[int, int]) -> np.ndarray:
        """生成网格纹理"""
        h, w = size
        texture = np.zeros((h, w, 3), dtype=np.uint8)
        
        grid_size = 30
        line_width = 2
        
        # 垂直线
        for x in range(0, w, grid_size):
            texture[:, x:x+line_width] = 255
            
        # 水平线
        for y in range(0, h, grid_size):
            texture[y:y+line_width, :] = 255
            
        return texture
    
    def _generate_wave_texture(self, size: Tuple[int, int]) -> np.ndarray:
        """生成波浪纹理"""
        h, w = size
        texture = np.zeros((h, w, 3), dtype=np.uint8)
        
        for y in range(h):
            for x in range(w):
                value = int(128 + 127 * np.sin(2 * np.pi * x / 50) * np.cos(2 * np.pi * y / 50))
                texture[y, x] = [value, value, value]
                
        return texture
    
    def _generate_cloud_texture(self, size: Tuple[int, int]) -> np.ndarray:
        """生成云朵纹理"""
        h, w = size
        
        # 使用多个频率的噪声合成云朵效果
        cloud = np.zeros((h, w))
        
        for octave in range(4):
            freq = 2 ** octave
            amplitude = 1.0 / freq
            
            noise = np.random.rand(h // freq, w // freq)
            noise = cv2.resize(noise, (w, h), interpolation=cv2.INTER_CUBIC)
            cloud += noise * amplitude
            
        # 归一化到0-255
        cloud = (cloud / cloud.max() * 255).astype(np.uint8)
        return cv2.cvtColor(cloud, cv2.COLOR_GRAY2BGR)
    
    def apply(self, frame: np.ndarray, frame_number: int = 0) -> np.ndarray:
        """
        对帧应用纹理效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号
            
        Returns:
            应用纹理后的帧
        """
        if not self.enabled or not self.textures:
            return frame
            
        try:
            # 选择纹理
            texture = self._get_texture(frame_number)
            
            # 调整纹理尺寸
            texture_resized = self._resize_texture(texture, frame.shape[:2])
            
            # 应用混合模式
            blend_func = self.blend_modes.get(self.blend_mode, self._blend_overlay)
            blended = blend_func(frame, texture_resized, self.opacity)
            
            return blended
            
        except Exception as e:
            logging.error(f"纹理处理失败: {e}")
            return frame
    
    def _get_texture(self, frame_number: int) -> np.ndarray:
        """
        获取当前使用的纹理
        
        Args:
            frame_number: 帧编号
            
        Returns:
            纹理图像
        """
        if self.random_texture:
            # 每100帧换一次纹理
            texture_index = (frame_number // 100) % len(self.textures)
        else:
            texture_index = 0
            
        return self.textures[texture_index]
    
    def _resize_texture(self, texture: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
        """
        调整纹理尺寸
        
        Args:
            texture: 原始纹理
            target_size: 目标尺寸 (height, width)
            
        Returns:
            调整尺寸后的纹理
        """
        h, w = target_size
        
        # 应用缩放因子
        scaled_h = int(h * self.scale_factor)
        scaled_w = int(w * self.scale_factor)
        
        # 调整纹理尺寸
        if self.scale_factor != 1.0:
            texture_resized = cv2.resize(texture, (scaled_w, scaled_h), 
                                       interpolation=cv2.INTER_CUBIC)
        else:
            texture_resized = texture
            
        # 如果纹理太小，进行平铺
        if texture_resized.shape[0] < h or texture_resized.shape[1] < w:
            texture_resized = self._tile_texture(texture_resized, (h, w))
        else:
            # 如果纹理太大，进行裁切
            texture_resized = texture_resized[:h, :w]
            
        return texture_resized
    
    def _tile_texture(self, texture: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
        """
        平铺纹理以填充目标尺寸
        
        Args:
            texture: 纹理图像
            target_size: 目标尺寸
            
        Returns:
            平铺后的纹理
        """
        target_h, target_w = target_size
        tex_h, tex_w = texture.shape[:2]
        
        # 计算需要的重复次数
        repeat_h = (target_h + tex_h - 1) // tex_h
        repeat_w = (target_w + tex_w - 1) // tex_w
        
        # 平铺纹理
        tiled = np.tile(texture, (repeat_h, repeat_w, 1))
        
        # 裁切到目标尺寸
        return tiled[:target_h, :target_w]
    
    # 混合模式实现
    def _blend_normal(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """正常混合"""
        return cv2.addWeighted(base, 1 - opacity, overlay, opacity, 0)
    
    def _blend_multiply(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """正片叠底"""
        result = (base.astype(np.float32) * overlay.astype(np.float32) / 255.0).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_screen(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """滤色"""
        result = (255 - (255 - base.astype(np.float32)) * (255 - overlay.astype(np.float32)) / 255.0).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_overlay(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """叠加"""
        base_f = base.astype(np.float32) / 255.0
        overlay_f = overlay.astype(np.float32) / 255.0
        
        # 叠加公式
        mask = base_f < 0.5
        result = np.where(mask, 2 * base_f * overlay_f, 1 - 2 * (1 - base_f) * (1 - overlay_f))
        
        result = (result * 255).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_soft_light(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """柔光"""
        base_f = base.astype(np.float32) / 255.0
        overlay_f = overlay.astype(np.float32) / 255.0
        
        mask = overlay_f < 0.5
        result = np.where(mask, 
                         base_f - (1 - 2 * overlay_f) * base_f * (1 - base_f),
                         base_f + (2 * overlay_f - 1) * (np.sqrt(base_f) - base_f))
        
        result = np.clip(result * 255, 0, 255).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_hard_light(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """强光"""
        base_f = base.astype(np.float32) / 255.0
        overlay_f = overlay.astype(np.float32) / 255.0
        
        mask = overlay_f < 0.5
        result = np.where(mask, 2 * base_f * overlay_f, 1 - 2 * (1 - base_f) * (1 - overlay_f))
        
        result = (result * 255).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_color_dodge(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """颜色减淡"""
        base_f = base.astype(np.float32)
        overlay_f = overlay.astype(np.float32)
        
        result = np.where(overlay_f == 255, 255, np.minimum(255, base_f / (255 - overlay_f) * 255))
        result = result.astype(np.uint8)
        
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_color_burn(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """颜色加深"""
        base_f = base.astype(np.float32)
        overlay_f = overlay.astype(np.float32)
        
        result = np.where(overlay_f == 0, 0, np.maximum(0, 255 - (255 - base_f) / overlay_f * 255))
        result = result.astype(np.uint8)
        
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_darken(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """变暗"""
        result = np.minimum(base, overlay)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_lighten(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """变亮"""
        result = np.maximum(base, overlay)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_difference(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """差值"""
        result = np.abs(base.astype(np.int16) - overlay.astype(np.int16)).astype(np.uint8)
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def _blend_exclusion(self, base: np.ndarray, overlay: np.ndarray, opacity: float) -> np.ndarray:
        """排除"""
        base_f = base.astype(np.float32) / 255.0
        overlay_f = overlay.astype(np.float32) / 255.0
        
        result = (base_f + overlay_f - 2 * base_f * overlay_f) * 255
        result = result.astype(np.uint8)
        
        return cv2.addWeighted(base, 1 - opacity, result, opacity, 0)
    
    def apply_animated_texture(self, frame: np.ndarray, frame_number: int,
                             animation_type: str = 'scroll') -> np.ndarray:
        """
        应用动画纹理效果
        
        Args:
            frame: 输入帧
            frame_number: 帧编号
            animation_type: 动画类型 ('scroll', 'rotate', 'scale', 'wave')
            
        Returns:
            带动画纹理的帧
        """
        if not self.enabled or not self.textures:
            return frame
            
        texture = self._get_texture(frame_number)
        
        if animation_type == 'scroll':
            texture = self._animate_scroll(texture, frame_number)
        elif animation_type == 'rotate':
            texture = self._animate_rotate(texture, frame_number)
        elif animation_type == 'scale':
            texture = self._animate_scale(texture, frame_number)
        elif animation_type == 'wave':
            texture = self._animate_wave(texture, frame_number)
            
        texture_resized = self._resize_texture(texture, frame.shape[:2])
        blend_func = self.blend_modes.get(self.blend_mode, self._blend_overlay)
        
        return blend_func(frame, texture_resized, self.opacity)
    
    def _animate_scroll(self, texture: np.ndarray, frame_number: int) -> np.ndarray:
        """滚动动画"""
        scroll_speed = 2
        offset = (frame_number * scroll_speed) % texture.shape[1]
        
        scrolled = np.roll(texture, offset, axis=1)
        return scrolled
    
    def _animate_rotate(self, texture: np.ndarray, frame_number: int) -> np.ndarray:
        """旋转动画"""
        angle = (frame_number * 0.5) % 360
        center = (texture.shape[1] // 2, texture.shape[0] // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        rotated = cv2.warpAffine(texture, rotation_matrix, 
                               (texture.shape[1], texture.shape[0]),
                               borderMode=cv2.BORDER_WRAP)
        return rotated
    
    def _animate_scale(self, texture: np.ndarray, frame_number: int) -> np.ndarray:
        """缩放动画"""
        scale = 1.0 + 0.2 * np.sin(frame_number * 0.1)
        
        h, w = texture.shape[:2]
        new_h, new_w = int(h * scale), int(w * scale)
        
        scaled = cv2.resize(texture, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        
        # 裁切到原始尺寸
        if scale > 1.0:
            start_y = (new_h - h) // 2
            start_x = (new_w - w) // 2
            scaled = scaled[start_y:start_y+h, start_x:start_x+w]
        else:
            # 填充到原始尺寸
            scaled_padded = np.zeros_like(texture)
            start_y = (h - new_h) // 2
            start_x = (w - new_w) // 2
            scaled_padded[start_y:start_y+new_h, start_x:start_x+new_w] = scaled
            scaled = scaled_padded
            
        return scaled
    
    def _animate_wave(self, texture: np.ndarray, frame_number: int) -> np.ndarray:
        """波浪动画"""
        h, w = texture.shape[:2]
        waved = texture.copy()
        
        amplitude = 10
        frequency = 0.1
        
        for y in range(h):
            offset = int(amplitude * np.sin(2 * np.pi * frequency * y + frame_number * 0.1))
            waved[y, :] = np.roll(texture[y, :], offset, axis=0)
            
        return waved
    
    def get_texture_preview(self, frame: np.ndarray) -> Dict[str, np.ndarray]:
        """
        生成不同混合模式的纹理预览
        
        Args:
            frame: 输入帧
            
        Returns:
            混合模式预览字典
        """
        if not self.textures:
            return {}
            
        previews = {}
        texture = self.textures[0]
        texture_resized = self._resize_texture(texture, frame.shape[:2])
        
        for mode_name, blend_func in self.blend_modes.items():
            try:
                preview = blend_func(frame, texture_resized, self.opacity)
                previews[mode_name] = preview
            except Exception as e:
                logging.error(f"混合模式 {mode_name} 预览失败: {e}")
                
        return previews
    
    def add_custom_texture(self, texture_data: Union[np.ndarray, str, Path]) -> bool:
        """
        添加自定义纹理
        
        Args:
            texture_data: 纹理数据（NumPy数组）或文件路径
            
        Returns:
            是否成功添加
        """
        try:
            if isinstance(texture_data, (str, Path)):
                texture = cv2.imread(str(texture_data), cv2.IMREAD_COLOR)
                if texture is None:
                    logging.error(f"无法加载纹理文件: {texture_data}")
                    return False
            else:
                texture = texture_data
                
            self.textures.append(texture)
            logging.info("成功添加自定义纹理")
            return True
            
        except Exception as e:
            logging.error(f"添加自定义纹理失败: {e}")
            return False