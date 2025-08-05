@echo off
title 视频自动编辑系统 - GUI模式
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                   视频自动编辑系统 v1.0                       ║
echo ║                  Video Auto Edit System                     ║
echo ║                                                            ║
echo ║  功能: 视频裁切、边框添加、噪声插帧、纹理遮盖、MD5修改        ║
echo ║  支持: GPU加速、异步处理、批量操作                           ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🚀 启动图形界面...
python main.py --gui

if errorlevel 1 (
    echo.
    echo ❌ 启动失败，请检查：
    echo   1. Python是否正确安装
    echo   2. 依赖包是否完整安装
    echo   3. 运行 setup.bat 进行初始化
    echo.
    pause
)