# 视频自动编辑系统 Video Auto Edit System

一个功能强大的视频自动编辑工具，支持批量处理、GPU加速和多种视频效果。

## ✨ 主要功能

- 🎬 **视频裁切**: 智能裁切、中心裁切、随机裁切
- 🖼️ **边框添加**: 多种边框样式，支持动画效果
- 🔊 **噪声插帧**: 多种噪声类型，随机插帧
- 🎨 **纹理遮盖**: 透明度纹理叠加，多种混合模式
- 🔐 **MD5修改**: 自动修改输出文件MD5值
- 🚀 **GPU加速**: CUDA加速处理，显著提升性能
- ⚡ **异步处理**: 多线程批量处理
- 🎛️ **配置灵活**: JSON配置文件，支持自定义

## 🚀 快速开始

### 系统要求

- Windows 10/11
- Python 3.8+
- 4GB+ RAM
- NVIDIA GPU (可选，用于加速)

### 一键安装

1. 下载项目代码
2. 运行安装脚本：
```cmd
setup.bat
```

### 手动安装

```cmd
# 安装依赖
pip install -r requirements.txt

# 创建目录
mkdir input output assets\textures assets\temp
```

## 💻 使用方法

### 图形界面模式（推荐）

```cmd
# 启动GUI
run_gui.bat
```

或者：
```cmd
python main.py --gui
```

### 命令行模式

```cmd
# 处理单个视频
python main.py -i input.mp4 -o output.mp4

# 批量处理
python main.py -i *.mp4 -o ./output/

# 启用特定效果
python main.py -i input.mp4 -o output.mp4 --crop --border --noise --texture

# 使用自定义配置
python main.py -i input.mp4 -o output.mp4 -c my_config.json

# 预览效果
python main.py -i input.mp4 --preview

# GPU加速处理
python main.py -i input.mp4 -o output.mp4 --gpu --workers 8
```

### 参数说明

| 参数 | 说明 | 示例 |
|------|------|------|
| `-i, --input` | 输入视频文件 | `-i video.mp4` |
| `-o, --output` | 输出路径 | `-o result.mp4` |
| `-c, --config` | 配置文件 | `-c config.json` |
| `--crop` | 启用裁切 | `--crop` |
| `--border` | 启用边框 | `--border` |
| `--noise` | 启用噪声 | `--noise` |
| `--texture` | 启用纹理 | `--texture` |
| `--md5` | 启用MD5修改 | `--md5` |
| `--gpu` | 启用GPU加速 | `--gpu` |
| `--workers` | 工作线程数 | `--workers 8` |
| `--preview` | 预览模式 | `--preview` |

## ⚙️ 配置说明

项目使用JSON格式的配置文件，主要配置项：

### 视频处理配置
```json
{
  "video_processing": {
    "output_format": "mp4",
    "fps": 30,
    "resolution": {"width": 1920, "height": 1080},
    "codec": "h264_nvenc",
    "bitrate": "5M"
  }
}
```

### 效果配置
```json
{
  "effects": {
    "crop": {
      "enabled": true,
      "crop_percentage": 0.9,
      "random_crop": false
    },
    "border": {
      "enabled": true,
      "width": 10,
      "color": [255, 255, 255],
      "style": "solid"
    },
    "noise_frame": {
      "enabled": true,
      "probability": 0.1,
      "intensity": 0.3,
      "type": "gaussian"
    },
    "texture_overlay": {
      "enabled": true,
      "opacity": 0.3,
      "blend_mode": "overlay"
    }
  }
}
```

### GPU加速配置
```json
{
  "gpu_acceleration": {
    "enabled": true,
    "cuda_device": 0,
    "memory_limit": "4GB",
    "batch_size": 4
  }
}
```

## 🎨 效果说明

### 1. 视频裁切
- **中心裁切**: 从视频中心裁切指定尺寸
- **随机裁切**: 随机位置裁切，增加变化
- **智能裁切**: 基于内容的重要区域检测

### 2. 边框添加
支持多种边框样式：
- 实心边框 (solid)
- 虚线边框 (dashed)
- 点状边框 (dotted)
- 双层边框 (double)
- 渐变边框 (gradient)
- 阴影边框 (shadow)
- 圆角边框 (rounded)
- 装饰边框 (decorative)

### 3. 噪声插帧
支持多种噪声类型：
- 高斯噪声 (gaussian)
- 椒盐噪声 (salt_pepper)
- 泊松噪声 (poisson)
- 散斑噪声 (speckle)
- 均匀噪声 (uniform)
- 脉冲噪声 (impulse)
- 周期性噪声 (periodic)
- 胶片颗粒 (film_grain)

### 4. 纹理遮盖
支持多种混合模式：
- 正常 (normal)
- 正片叠底 (multiply)
- 滤色 (screen)
- 叠加 (overlay)
- 柔光 (soft_light)
- 强光 (hard_light)
- 颜色减淡 (color_dodge)
- 颜色加深 (color_burn)

## 🚀 性能优化

### GPU加速
- 使用CUDA进行图像处理加速
- 支持批量处理优化
- 自动内存管理

### 异步处理
- 多线程并行处理
- 智能任务调度
- 内存使用监控

### 批量处理
- 支持同时处理多个文件
- 进度监控和错误处理
- 资源自动管理

## 📁 项目结构

```
video_auto_edit_2/
├── main.py                 # 主程序入口
├── config/                 # 配置模块
│   ├── __init__.py
│   ├── settings.py
│   └── default_config.json
├── src/                    # 核心模块
│   ├── __init__.py
│   ├── video_processor.py  # 视频处理核心
│   ├── effects/            # 效果模块
│   │   ├── crop.py
│   │   ├── border.py
│   │   ├── noise.py
│   │   └── texture.py
│   ├── utils/              # 工具模块
│   │   ├── md5_utils.py
│   │   ├── gpu_utils.py
│   │   └── async_utils.py
│   └── gui/                # 图形界面
│       └── interface.py
├── assets/                 # 资源文件
│   ├── textures/           # 纹理文件
│   └── temp/               # 临时文件
├── input/                  # 输入目录
├── output/                 # 输出目录
├── requirements.txt        # 依赖包列表
├── setup.bat              # 安装脚本
└── README.md              # 项目说明
```

## 🛠️ 开发说明

### 添加自定义效果

1. 在 `src/effects/` 创建新的效果模块
2. 继承基础效果类并实现 `apply` 方法
3. 在 `__init__.py` 中注册新效果
4. 更新配置文件添加相关配置

### 添加自定义纹理

将纹理文件放入 `assets/textures/` 目录，支持格式：
- PNG (推荐，支持透明度)
- JPG/JPEG
- BMP
- TIFF
- TGA

### 配置GPU环境

1. 安装CUDA Toolkit 12.x
2. 安装对应版本的CuPy：
```cmd
pip install cupy-cuda12x
```

## ⚠️ 注意事项

1. **内存使用**: 处理大文件时注意内存使用情况
2. **GPU内存**: 启用GPU加速时监控显存使用
3. **文件格式**: 推荐使用MP4格式以获得最佳兼容性
4. **FFmpeg依赖**: 某些功能需要FFmpeg支持
5. **纹理文件**: 纹理文件会影响处理速度，建议使用适中分辨率

## 🐛 常见问题

### Q: 提示"GPU不可用"
A: 请检查CUDA和CuPy是否正确安装，或在配置中禁用GPU加速

### Q: FFmpeg相关错误
A: 请确保FFmpeg已安装并添加到系统PATH

### Q: 内存不足错误
A: 减少批处理大小或降低工作线程数

### Q: 处理速度很慢
A: 启用GPU加速，增加工作线程数，或减少效果复杂度

## 📝 更新日志

### v1.0.0 (2024-12-19)
- ✨ 首次发布
- 🎬 支持视频裁切、边框、噪声、纹理效果
- 🚀 GPU加速和异步处理
- 🎛️ 图形用户界面
- 📦 一键安装脚本

## 📄 许可证

本项目采用 MIT 许可证 - 详见 LICENSE 文件

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 联系方式

如有问题或建议，请通过以下方式联系：
- GitHub Issues: [项目地址]
- Email: [联系邮箱]

---

⭐ 如果这个项目对您有帮助，请给一个星标支持！"# auto_video" 
