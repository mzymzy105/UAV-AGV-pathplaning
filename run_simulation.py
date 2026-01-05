#!/usr/bin/env python3
"""
仿真运行脚本
"""

import subprocess
import sys
import os

def install_dependencies():
    """安装依赖"""
    print("安装依赖...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("依赖安装完成")
    except subprocess.CalledProcessError:
        print("依赖安装失败，请手动安装")
        return False
    return True

def run_simulation():
    """运行仿真"""
    print("启动仿真...")
    try:
        subprocess.check_call([sys.executable, "main.py"])
    except subprocess.CalledProcessError as e:
        print(f"仿真运行失败: {e}")
        return False
    return True

def main():
    """主函数"""
    print("AGV-UAV协同路径规划仿真平台")
    print("=" * 40)

    # 检查是否安装了依赖
    try:
        import numpy
        import matplotlib
        print("依赖检查通过")
    except ImportError:
        print("检测到缺少依赖，正在安装...")
        if not install_dependencies():
            return

    # 运行仿真
    if run_simulation():
        print("\n仿真运行完成！")
        print("结果文件: simulation_results.json")
    else:
        print("\n仿真运行失败")

if __name__ == "__main__":
    main()
