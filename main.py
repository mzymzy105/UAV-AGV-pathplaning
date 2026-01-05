#!/usr/bin/env python3
"""
AGV-UAV协同路径规划仿真平台主程序
"""

import json
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'agv_uav_simulation'))

from agv_uav_simulation.core.warehouse_grid import WarehouseGrid
from agv_uav_simulation.core.agv import AGV
from agv_uav_simulation.core.unmanned_aerial_vehicle import UnmannedAerialVehicle
from agv_uav_simulation.core.task import Task
from agv_uav_simulation.simulation.simulation_engine import SimulationEngine
from agv_uav_simulation.simulation.metrics_collector import MetricsCollector

# 可选的可视化模块
try:
    from agv_uav_simulation.utils.visualization import SimulationVisualizer, plot_metrics_over_time
    VISUALIZATION_AVAILABLE = True
except ImportError:
    print("警告：matplotlib未安装，可视化功能不可用")
    VISUALIZATION_AVAILABLE = False


def load_simulation_config(config_file: str) -> dict:
    """加载仿真配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def setup_warehouse(config: dict, config_file_path: str) -> WarehouseGrid:
    """设置仓库"""
    warehouse_config = config['warehouse']['config_file']
    # 使用相对于配置文件的路径
    config_dir = os.path.dirname(config_file_path)
    warehouse_config_path = os.path.join(config_dir, warehouse_config)
    warehouse = WarehouseGrid(50, 50, 0.5)  # 默认尺寸
    warehouse.initialize_from_config(warehouse_config_path)
    return warehouse


def setup_agvs(config: dict) -> list:
    """设置AGV"""
    agvs = []
    for agv_config in config['agvs']:
        agv = AGV(agv_config['id'], tuple(agv_config['initial_position']))
        agvs.append(agv)
    return agvs


def setup_uavs(config: dict, agvs: list) -> list:
    """设置无人机"""
    uavs = []
    agv_dict = {agv.agv_id: agv for agv in agvs}

    for uav_config in config['uavs']:
        uav = UnmannedAerialVehicle(uav_config['id'], uav_config['max_payload'])

        # 分配给对应的AGV
        carrier_id = uav_config['carrier_agv']
        if carrier_id in agv_dict:
            agv_dict[carrier_id].carry_uav(uav)

        uavs.append(uav)
    return uavs


def setup_tasks(config: dict) -> list:
    """设置任务"""
    tasks = []
    for task_config in config['tasks']:
        # 将order_items的键从字符串转换为整数
        order_items = {int(k): int(v) for k, v in task_config['order_items'].items()}
        
        task = Task(
            task_config['id'],
            order_items,
            tuple(task_config['pickup_station']),
            tuple(task_config['delivery_station'])
        )
        task.priority = task_config.get('priority', 1)
        tasks.append(task)
    return tasks


def assign_tasks_to_agvs(tasks: list, agvs: list, warehouse):
    """将任务分配给AGV"""
    for i, task in enumerate(tasks):
        agv_index = i % len(agvs)
        agv = agvs[agv_index]

        # 分配任务
        agv.assign_task(task)

        # 开始执行任务：计算到取货站的路径
        if agv.current_task:
            print(f"AGV {agv.agv_id}: 开始执行任务 {agv.current_task.task_id}")

            # 计算到取货站的路径
            pickup_pos = agv.current_task.pickup_station
            agv.path = agv.calculate_path_to(pickup_pos, warehouse)

            if not agv.path:
                print(f"AGV {agv.agv_id}: 无法计算到取货站的路径")
                continue

            # 设置状态为移动中
            agv.status = 'moving'
            agv.path_index = 0
            agv.current_task.status = 'in_progress'

            print(f"AGV {agv.agv_id}: 路径规划完成，目标: {pickup_pos}, 路径长度: {len(agv.path)}")


def main():
    """主函数"""
    print("AGV-UAV协同路径规划仿真平台")
    print("=" * 50)

    # 加载配置
    config_file = os.path.join(os.path.dirname(__file__), "agv_uav_simulation", "config", "simulation_config.json")
    try:
        config = load_simulation_config(config_file)
        print(f"已加载配置: {config_file}")
        print(f"配置中的AGV数量: {len(config.get('agvs', []))}")
        print(f"配置中的UAV数量: {len(config.get('uavs', []))}")
        print(f"配置中的任务数量: {len(config.get('tasks', []))}")
        print(f"AGV IDs: {[agv['id'] for agv in config.get('agvs', [])]}")
        print(f"UAV IDs: {[uav['id'] for uav in config.get('uavs', [])]}")
        print(f"Task IDs: {[task['id'] for task in config.get('tasks', [])]}")
    except FileNotFoundError:
        print(f"错误：配置文件 {config_file} 未找到")
        return

    # 初始化系统
    print("初始化仓库系统...")
    warehouse = setup_warehouse(config, config_file)

    print("初始化AGV...")
    agvs = setup_agvs(config)

    print("初始化无人机...")
    uavs = setup_uavs(config, agvs)

    print("初始化任务...")
    tasks = setup_tasks(config)

    print("分配任务...")
    assign_tasks_to_agvs(tasks, agvs, warehouse)

    # 创建仿真引擎和指标收集器
    simulator = SimulationEngine(
        max_steps=config['simulation']['max_steps'],
        time_step=config['simulation']['time_step']
    )

    metrics = MetricsCollector()

    # 添加对象到仿真器
    for agv in agvs:
        simulator.add_agv(agv)
    for uav in uavs:
        simulator.add_uav(uav)
    for task in tasks:
        simulator.add_task(task)

    simulator.set_metrics_collector(metrics)

    # 显示初始状态
    print(f"\n仓库尺寸: {warehouse.width}x{warehouse.height}")
    print(f"AGV数量: {len(agvs)}")
    print(f"无人机数量: {len(uavs)}")
    print(f"任务数量: {len(tasks)}")
    print(f"货架数量: {len(warehouse.shelf_locations)}")

    # 运行仿真
    print("\n开始仿真...")
    final_stats = simulator.run_full_simulation(warehouse)

    # 输出结果
    print("\n仿真完成！")
    print("=" * 30)
    print(f"总步数: {final_stats['current_step']}")
    print(f"总时间: {final_stats['current_time']:.2f}")
    print(f"完成率: {final_stats['completion_rate']:.1%}")
    print(f"活跃AGV数: {final_stats['active_agvs']}")

    # 生成详细报告
    report = metrics.generate_report()
    if report:
        print("\n性能指标:")
        print(f"仿真持续时间: {report.get('simulation_duration', 0):.2f}")
        print(f"最终完成率: {report.get('final_completion_rate', 0):.2%}")
        print(f"AGV平均利用率: {report.get('average_agv_utilization', 0):.2%}")
        print(f"UAV平均利用率: {report.get('average_uav_utilization', 0):.1%}")
        print(f"平均任务完成时间: {report.get('task_completion_time', 0):.1f}")
    # 保存结果
    os.makedirs("simulation_results", exist_ok=True)
    metrics.save_to_file("simulation_results/simulation_results.json")
    print("\n结果已保存到 simulation_results/simulation_results.json")

    # 生成可视化
    if VISUALIZATION_AVAILABLE:
        print("生成可视化...")
        visualizer = SimulationVisualizer(warehouse)
        visualizer.create_snapshot(agvs, uavs, "仿真结束状态", "simulation_results/simulation_snapshot.png")

        # 绘制指标变化图
        plot_metrics_over_time(metrics.metrics_history, "simulation_results/metrics_over_time.png")

        # 生成路径可视化
        try:
            from agv_uav_simulation.utils.visualization import create_path_visualization
            print("生成路径可视化...")
            create_path_visualization("simulation_results/simulation_results.json", "simulation_results/simulation_paths.png")
        except Exception as e:
            print(f"路径可视化生成失败: {e}")
    else:
        print("跳过可视化（matplotlib未安装）")

    # 显示任务完成情况
    print("\n任务完成情况:")
    for task in tasks:
        status = "[完成]" if task.is_completed() else "[未完成]"
        print(f"任务 {task.task_id}: {status} - {task.status}")
if __name__ == "__main__":
    main()
