@echo off
echo ============================================================
echo              视频自动编辑系统 一键安装脚本
echo                  Video Auto Edit System
echo ============================================================
echo.

echo 正在检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python未安装或未添加到PATH
    echo 请先安装Python 3.8+并添加到系统PATH
    pause
    exit /b 1
)

echo ✅ Python环境检测通过
echo.

echo 正在安装Python依赖包...
echo ============================================================

echo 安装基础依赖...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ❌ 依赖安装失败，尝试使用国内镜像源...
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/
)

echo.
echo 检查GPU支持...
echo ============================================================

python -c "import cupy; print('✅ CuPy (GPU加速) 可用')" 2>nul
if errorlevel 1 (
    echo ⚠️ CuPy未安装，将安装CUDA支持...
    
    echo 检测CUDA版本...
    nvcc --version >nul 2>&1
    if errorlevel 1 (
        echo 未检测到CUDA，安装CPU版本的CuPy...
        pip install cupy-cpu
    ) else (
        echo 检测到CUDA，安装GPU版本的CuPy...
        pip install cupy-cuda11x
    )
)

echo.
echo 创建必要目录...
echo ============================================================

if not exist "input" mkdir input
if not exist "output" mkdir output
if not exist "assets\temp" mkdir assets\temp
if not exist "assets\textures" mkdir assets\textures

echo ✅ 目录创建完成

echo.
echo 运行系统检测...
echo ============================================================

python test_system.py

echo.
echo ============================================================
echo                    🎉 安装完成！
echo.
echo 使用方法：
echo   - 图形界面：双击 run_gui.bat
echo   - 命令行：双击 run_cli.bat
echo.
echo 注意事项：
echo   - 支持格式：MP4, AVI, MOV, MKV等
echo   - 建议使用GPU加速获得最佳性能
echo   - 输入文件请放入 input 文件夹
echo   - 处理结果将保存到 output 文件夹
echo ============================================================
echo.

pause