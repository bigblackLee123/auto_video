# 🚀 快速开始指南

## 🎉 恭喜！视频自动编辑系统已成功安装

系统测试结果：**5/5 通过** ✅

---

## 📋 系统状态

- ✅ **OpenCV**: 已安装，版本 4.8.1.78
- ✅ **配置系统**: 正常工作
- ✅ **所有效果模块**: 正常工作
- ✅ **视频处理核心**: 正常工作
- ✅ **图形界面**: 可用
- ⚠️ **GPU加速**: 未启用（需要安装CuPy）

---

## 🎮 立即开始使用

### 方法1：图形界面（推荐新手）

```cmd
python main.py --gui
```

或者使用快捷脚本：
```cmd
run_gui.bat
```

### 方法2：命令行模式（推荐专业用户）

```cmd
# 查看所有选项
python main.py --help

# 基础视频处理
python main.py -i input.mp4 -o output.mp4

# 启用所有效果
python main.py -i input.mp4 -o output.mp4 --crop --border --noise --texture --md5
```

---

## 📁 项目目录说明

```
├── input/          # 📥 放入要处理的视频文件
├── output/         # 📤 处理完成的视频将保存在这里
├── config/         # ⚙️ 配置文件
├── assets/textures/# 🎨 放入纹理图片文件
└── main.py         # 🚀 主程序
```

---

## 🛠️ 功能特性

### ✨ 支持的效果

1. **🎬 视频裁切**
   - 智能裁切（自动检测重要区域）
   - 中心裁切
   - 随机位置裁切

2. **🖼️ 边框添加**
   - 8种边框样式：实心、虚线、点状、双层、渐变、阴影、圆角、装饰
   - 支持动画效果

3. **🔊 噪声插帧**
   - 8种噪声类型：高斯、椒盐、泊松、散斑等
   - 随机插帧或固定频率插帧

4. **🎨 纹理遮盖**
   - 12种混合模式
   - 支持透明度调节
   - 自动生成程序纹理

5. **🔐 MD5修改**
   - 自动修改输出文件MD5值
   - 支持元数据注入和文件填充两种方式

---

## 📖 使用示例

### 示例1：添加边框和噪声
```cmd
python main.py -i video.mp4 -o result.mp4 --border --noise
```

### 示例2：裁切并添加纹理
```cmd
python main.py -i video.mp4 -o result.mp4 --crop --texture
```

### 示例3：批量处理
```cmd
python main.py -i *.mp4 -o ./output/ --border --noise --md5
```

### 示例4：自定义配置
```cmd
python main.py -i video.mp4 -o result.mp4 -c config/example_config.json
```

### 示例5：预览效果
```cmd
python main.py -i video.mp4 --preview
```

---

## ⚙️ 配置优化

### 启用GPU加速（可选）

如果你有NVIDIA显卡：

1. 安装CUDA Toolkit
2. 安装CuPy：
   ```cmd
   pip install cupy-cuda12x
   ```
3. 重新运行程序，GPU加速将自动启用

### 性能调优

```cmd
# 增加工作线程数（适合多核CPU）
python main.py -i video.mp4 -o result.mp4 --workers 8

# 异步处理模式
python main.py -i *.mp4 -o ./output/ --async-mode

# 启用GPU加速
python main.py -i video.mp4 -o result.mp4 --gpu
```

---

## 🎨 自定义纹理

1. 将纹理图片（PNG/JPG）放入 `assets/textures/` 目录
2. 系统会自动加载并随机使用这些纹理
3. 支持的格式：PNG（推荐）、JPG、BMP、TIFF

---

## 🔧 故障排除

### 常见问题

1. **"No module named 'cv2'"**
   - 运行：`pip install opencv-python`

2. **FFmpeg相关错误**
   - 从 https://ffmpeg.org 下载FFmpeg
   - 添加到系统PATH或放入项目目录

3. **内存不足**
   - 减少工作线程数：`--workers 2`
   - 降低批处理大小：`--batch-size 2`

4. **处理速度慢**
   - 启用GPU加速：`--gpu`
   - 增加工作线程：`--workers 8`

---

## 📞 需要帮助？

- 运行 `python main.py --help` 查看所有选项
- 运行 `python test_system.py` 检查系统状态
- 查看 `README.md` 了解详细文档

---

## 🎯 下一步

1. **尝试图形界面**：`python main.py --gui`
2. **处理第一个视频**：将视频放入 `input/` 目录
3. **实验不同效果**：尝试各种参数组合
4. **自定义配置**：修改 `config/example_config.json`

---

**🎉 开始享受您的视频编辑之旅吧！**