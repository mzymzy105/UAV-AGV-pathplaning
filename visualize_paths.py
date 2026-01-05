#!/usr/bin/env python3
"""
路径可视化脚本
从仿真结果中提取并可视化AGV和UAV的完整路径
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'agv_uav_simulation'))

try:
    from agv_uav_simulation.utils.visualization import create_path_visualization, export_paths_to_json
    VISUALIZATION_AVAILABLE = True
except ImportError as e:
    print(f"导入可视化模块失败: {e}")
    try:
        from agv_uav_simulation.utils.visualization import export_paths_to_json
        VISUALIZATION_AVAILABLE = False
    except ImportError:
        print("错误：无法导入必要的模块")
        VISUALIZATION_AVAILABLE = False


def main():
    """主函数"""
    results_file = "simulation_results/simulation_results.json"
    if not os.path.exists(results_file):
        print(f"错误：找不到仿真结果文件 {results_file}")
        print("请先运行仿真生成结果文件")
        return

    # 导出路径数据为JSON
    print("导出路径数据...")
    export_paths_to_json(results_file, "simulation_results/simulation_paths.json")

    if not VISUALIZATION_AVAILABLE:
        print("无法进行可视化，请先安装matplotlib")
        return

    # 生成可视化
    print("生成AGV-UAV路径可视化...")
    create_path_visualization(results_file, "simulation_results/simulation_paths.png")
    print("路径可视化完成！")


if __name__ == "__main__":
    main()
