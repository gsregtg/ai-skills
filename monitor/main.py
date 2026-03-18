#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
监控和OCR系统启动器
同时启动monitor.py和ocr-queue.py程序
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def clear_screen():
    """清屏函数"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    """打印标题"""
    print("=" * 50)
    print("           监控和OCR系统启动器")
    print("=" * 50)
    print()

def check_python_files():
    """检查必要的Python文件是否存在"""
    required_files = ['monitor.py', 'ocr-queue.py']
    missing_files = []

    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)

    if missing_files:
        print("错误：以下文件不存在:")
        for file in missing_files:
            print(f"   - {file}")
        return False

    return True

def start_monitor():
    """启动监控程序"""
    try:
        print(" 正在启动监控程序...")
        # 使用subprocess.Popen启动，不等待结束
        process = subprocess.Popen([
            sys.executable, 'monitor.py'
        ], creationflags=subprocess.CREATE_NEW_CONSOLE)
        print(" 监控程序已启动")
        return process
    except Exception as e:
        print(f" 启动监控程序失败: {e}")
        return None

def start_ocr_queue():
    """启动OCR队列程序"""
    try:
        print(" 正在启动OCR队列程序...")
        # 等待2秒确保监控程序先启动
        time.sleep(2)

        process = subprocess.Popen([
            sys.executable, 'ocr-queue.py'
        ], creationflags=subprocess.CREATE_NEW_CONSOLE)
        print(" OCR队列程序已启动")
        return process
    except Exception as e:
        print(f" 启动OCR队列程序失败: {e}")
        return None

def show_status(processes):
    """显示程序运行状态"""
    print("\n" + "=" * 30)
    print("程序运行状态:")
    print("=" * 30)

    programs = [
        ("监控程序", processes[0]),
        ("OCR队列程序", processes[1])
    ]

    for name, process in programs:
        if process and process.poll() is None:
            print(f" {name}: 运行中")
        elif process:
            print(f" {name}: 已停止 (返回码: {process.returncode})")
        else:
            print(f"  {name}: 未启动")

def main():
    """主函数"""
    clear_screen()
    print_header()

    # 切换到脚本所在目录
    script_dir = Path(__file__).parent
    os.chdir(script_dir)

    print(f" 当前工作目录: {os.getcwd()}")
    print()

    # 检查必要文件
    if not check_python_files():
        input("\n按回车键退出...")
        return

    # 启动程序
    monitor_process = start_monitor()
    ocr_process = start_ocr_queue()

    processes = [monitor_process, ocr_process]

    if any(processes):
        print("\n" + "=" * 50)
        print(" 系统启动完成！")
        print("=" * 50)
        print("程序说明:")
        print("监控程序: 监控屏幕颜色变化并执行相应操作")
        print("OCR队列程序: 识别图片文字并处理队列")
        print()
        print(" 提示:")
        print("程序已在独立窗口中运行")
        print("关闭此窗口不会影响程序运行")
        print("如需停止程序，请关闭对应的程序窗口")

        # 显示状态
        show_status(processes)

        print("\n按 Ctrl+C 或关闭此窗口来退出启动器")

        try:
            # 保持启动器运行，让用户可以看到状态
            while True:
                time.sleep(5)
                show_status(processes)

                # 检查是否有程序异常退出
                for i, process in enumerate(processes):
                    if process and process.poll() is not None:
                        program_names = ["监控程序", "OCR队列程序"]
                        print(f"\n  {program_names[i]} 已停止运行")

        except KeyboardInterrupt:
            print("\n\n👋 启动器已退出")
            print("程序将继续在后台运行")
    else:
        print("\n 所有程序启动失败")
        input("按回车键退出...")

if __name__ == "__main__":
    main()
