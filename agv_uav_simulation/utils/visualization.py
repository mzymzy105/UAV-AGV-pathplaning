"""
仿真结果可视化工具
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import json
from typing import List, Dict, Tuple, TYPE_CHECKING

# 设置中文字体
import matplotlib.font_manager as fm
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 确保中文字体可用
try:
    # 检查是否有中文字体可用
    chinese_fonts = [f for f in fm.fontManager.ttflist if any(name in f.name for name in ['SimHei', 'Microsoft YaHei', 'KaiTi', 'SimSun'])]
    if chinese_fonts:
        plt.rcParams['font.sans-serif'] = [chinese_fonts[0].name]
        print(f"使用中文字体: {chinese_fonts[0].name}")
    else:
        print("未找到中文字体，将使用默认字体")
except Exception as e:
    print(f"字体设置失败: {e}")

if TYPE_CHECKING:
    from ..core.warehouse_grid import WarehouseGrid
    from ..core.agv import AGV
    from ..core.unmanned_aerial_vehicle import UnmannedAerialVehicle


class SimulationVisualizer:
    """仿真可视化器"""

    def __init__(self, warehouse: 'WarehouseGrid'):
        self.warehouse = warehouse
        self.fig, self.ax = plt.subplots(figsize=(12, 10))

    def draw_warehouse(self):
        """绘制仓库地图"""
        # 创建栅格 - 注意：imshow的坐标是(row, col)，对应(y, x)
        grid = np.zeros((self.warehouse.height, self.warehouse.width), dtype=int)

        # 绘制不同类型的区域
        for y in range(self.warehouse.height):
            for x in range(self.warehouse.width):
                cell = self.warehouse.grid_map[y][x]
                if cell.region_type == 'charging':
                    grid[y, x] = 1  # 充电站
                elif cell.region_type == 'workstation':
                    grid[y, x] = 2  # 工作站
                elif cell.region_type == 'shelf':
                    grid[y, x] = 3  # 货架
                elif cell.region_type == 'no_fly':
                    grid[y, x] = 4  # 禁飞区

        # 显示栅格 - 使用正确的坐标映射
        cmap = plt.cm.colors.ListedColormap(['white', 'yellow', 'blue', 'green', 'red'])
        bounds = [0, 1, 2, 3, 4, 5]
        norm = plt.cm.colors.BoundaryNorm(bounds, cmap.N)

        # 使用extent参数确保坐标正确映射
        extent = [0, self.warehouse.width, self.warehouse.height, 0]
        self.ax.imshow(grid, cmap=cmap, norm=norm, origin='upper', extent=extent)

        # 添加图例
        legend_elements = [
            patches.Patch(color='white', label='普通区域'),
            patches.Patch(color='yellow', label='充电站'),
            patches.Patch(color='blue', label='工作站'),
            patches.Patch(color='green', label='货架'),
            patches.Patch(color='red', label='禁飞区')
        ]
        self.ax.legend(handles=legend_elements, loc='upper right')

    def draw_agvs(self, agvs: List['AGV']):
        """绘制AGV"""
        for agv in agvs:
            x, y = agv.current_grid
            color = 'orange' if agv.carrying_uav else 'purple'
            self.ax.plot(x, y, 's', color=color, markersize=10, markeredgecolor='black')

            # 显示AGV ID和状态
            self.ax.text(x, y-0.5, f'{agv.agv_id}\n{agv.status}',
                        ha='center', va='center', fontsize=8,
                        bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))

    def draw_uavs(self, uavs: List['UnmannedAerialVehicle']):
        """绘制无人机"""
        for uav in uavs:
            x, y = uav.get_position_2d()
            color = 'red' if uav.status == 'flying' else 'gray'
            self.ax.plot(x, y, '^', color=color, markersize=8, markeredgecolor='black')

            # 显示UAV信息
            self.ax.text(x, y+0.5, f'{uav.uav_id}\n{uav.status}',
                        ha='center', va='center', fontsize=6,
                        bbox=dict(boxstyle='round,pad=0.1', facecolor='white', alpha=0.8))

    def draw_paths(self, paths: Dict[str, List[Tuple[int, int]]]):
        """绘制路径"""
        colors = ['blue', 'green', 'red', 'orange', 'purple']
        for i, (name, path) in enumerate(paths.items()):
            if len(path) > 1:
                xs, ys = zip(*path)
                self.ax.plot(xs, ys, color=colors[i % len(colors)],
                           linewidth=2, alpha=0.7, label=f'{name}路径')

    def draw_agv_paths(self, agv_paths: Dict[str, List[Tuple[int, int]]]):
        """绘制AGV路径"""
        colors = ['blue', 'cyan', 'navy', 'royalblue', 'steelblue']
        for i, (agv_id, path) in enumerate(agv_paths.items()):
            if len(path) > 1:
                xs, ys = zip(*path)
                self.ax.plot(xs, ys, color=colors[i % len(colors)],
                           linewidth=3, alpha=0.8, linestyle='-', marker='o',
                           markersize=3, label=f'{agv_id}路径')
                # 在路径起点和终点添加标记
                self.ax.plot(xs[0], ys[0], 'go', markersize=8, alpha=0.8, label=f'{agv_id}起点')
                self.ax.plot(xs[-1], ys[-1], 'ro', markersize=8, alpha=0.8, label=f'{agv_id}终点')

    def draw_uav_paths(self, uav_paths: Dict[str, List[Tuple[int, int, int]]]):
        """绘制UAV路径"""
        colors = ['red', 'orange', 'purple', 'brown', 'pink']
        for i, (uav_id, path) in enumerate(uav_paths.items()):
            if len(path) > 1:
                # 只显示2D投影
                xs, ys, zs = zip(*path)
                self.ax.plot(xs, ys, color=colors[i % len(colors)],
                           linewidth=2, alpha=0.8, linestyle='--', marker='^',
                           markersize=4, label=f'{uav_id}路径')
                # 在路径起点和终点添加标记
                self.ax.plot(xs[0], ys[0], 'g^', markersize=8, alpha=0.8, label=f'{uav_id}起点')
                self.ax.plot(xs[-1], ys[-1], 'r^', markersize=8, alpha=0.8, label=f'{uav_id}终点')

    def setup_plot(self, title: str = "AGV-UAV仿真状态"):
        """设置绘图参数"""
        self.ax.set_title(title, fontsize=14, fontweight='bold')
        self.ax.set_xlabel('X 坐标')
        self.ax.set_ylabel('Y 坐标')
        self.ax.grid(True, alpha=0.3)
        self.ax.set_xlim(-0.5, self.warehouse.width - 0.5)
        self.ax.set_ylim(-0.5, self.warehouse.height - 0.5)
        self.ax.invert_yaxis()  # 使原点在左上角

    def show(self):
        """显示图像"""
        plt.tight_layout()
        plt.show()

    def save(self, filename: str):
        """保存图像"""
        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"图像已保存到 {filename}")

    def create_snapshot(self, agvs: List['AGV'], uavs: List['UnmannedAerialVehicle'],
                       title: str = "仿真快照", save_path: str = None):
        """创建仿真快照"""
        self.ax.clear()
        self.draw_warehouse()
        self.draw_agvs(agvs)
        self.draw_uavs(uavs)
        self.setup_plot(title)

        if save_path:
            self.save(save_path)
        else:
            self.show()


def plot_metrics_over_time(metrics_history: List[Dict], save_path: str = None):
    """绘制指标随时间的变化"""
    if not metrics_history:
        return

    # 设置中文字体
    import matplotlib.font_manager as fm
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False

    # 尝试强制设置中文字体
    try:
        font_path = fm.findfont(fm.FontProperties(family=['SimHei', 'Microsoft YaHei']))
        if font_path:
            plt.rcParams['font.sans-serif'] = ['SimHei']
    except:
        pass

    times = [m['timestamp'] for m in metrics_history]
    active_agvs = [m['system_metrics']['active_agvs'] for m in metrics_history]
    active_uavs = [m['system_metrics']['active_uavs'] for m in metrics_history]
    completed_tasks = [m['system_metrics']['completed_tasks'] for m in metrics_history]

    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))

    # AGV利用率
    ax1.plot(times, active_agvs, 'b-', linewidth=2, label='活跃AGV')
    ax1.set_title('AGV利用率')
    ax1.set_xlabel('时间')
    ax1.set_ylabel('活跃AGV数量')
    ax1.grid(True, alpha=0.3)
    ax1.legend()

    # 无人机利用率
    ax2.plot(times, active_uavs, 'r-', linewidth=2, label='活跃无人机')
    ax2.set_title('无人机利用率')
    ax2.set_xlabel('时间')
    ax2.set_ylabel('活跃无人机数量')
    ax2.grid(True, alpha=0.3)
    ax2.legend()

    # 任务完成情况
    ax3.plot(times, completed_tasks, 'g-', linewidth=2, label='已完成任务')
    ax3.set_title('任务完成进度')
    ax3.set_xlabel('时间')
    ax3.set_ylabel('完成任务数量')
    ax3.grid(True, alpha=0.3)
    ax3.legend()

    # 系统整体状态
    ax4.plot(times, active_agvs, 'b-', alpha=0.7, label='活跃AGV')
    ax4.plot(times, active_uavs, 'r-', alpha=0.7, label='活跃无人机')
    ax4.plot(times, completed_tasks, 'g-', alpha=0.7, label='完成任务')
    ax4.set_title('系统整体状态')
    ax4.set_xlabel('时间')
    ax4.set_ylabel('数量')
    ax4.grid(True, alpha=0.3)
    ax4.legend()

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"指标图表已保存到 {save_path}")
    else:
        plt.show()


def extract_paths_from_results(results_file: str) -> Tuple[Dict[str, List[Tuple[int, int]]], Dict[str, List[Tuple[int, int, int]]]]:
    """从仿真结果文件中提取AGV和UAV的完整路径

    Args:
        results_file: 仿真结果文件路径

    Returns:
        (agv_paths, uav_paths): AGV和UAV的路径字典
    """
    try:
        with open(results_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"错误：找不到仿真结果文件 {results_file}")
        return {}, {}

    agv_paths = {}
    uav_paths = {}

    # 提取历史数据
    history = data.get('history', [])

    # 为每个AGV和UAV收集路径
    agv_ids = set()
    uav_ids = set()

    for step in history:
        # 处理AGV路径
        for agv_metric in step.get('agv_metrics', []):
            agv_id = agv_metric['id']
            position = tuple(agv_metric['position'])

            if agv_id not in agv_paths:
                agv_paths[agv_id] = []
            agv_paths[agv_id].append(position)
            agv_ids.add(agv_id)

        # 处理UAV路径
        for uav_metric in step.get('uav_metrics', []):
            uav_id = uav_metric['id']
            position = tuple(uav_metric['position'])

            if uav_id not in uav_paths:
                uav_paths[uav_id] = []
            uav_paths[uav_id].append(position)
            uav_ids.add(uav_id)

    # 去重路径点（只保留位置变化的点）
    for agv_id in agv_ids:
        if agv_id in agv_paths:
            unique_positions = []
            for pos in agv_paths[agv_id]:
                if not unique_positions or pos != unique_positions[-1]:
                    unique_positions.append(pos)
            agv_paths[agv_id] = unique_positions

    for uav_id in uav_ids:
        if uav_id in uav_paths:
            unique_positions = []
            for pos in uav_paths[uav_id]:
                if not unique_positions or pos != unique_positions[-1]:
                    unique_positions.append(pos)
            uav_paths[uav_id] = unique_positions

    print(f"提取到 {len(agv_paths)} 个AGV路径，{len(uav_paths)} 个UAV路径")
    for agv_id, path in agv_paths.items():
        print(f"AGV {agv_id}: {len(path)} 个路径点")
    for uav_id, path in uav_paths.items():
        print(f"UAV {uav_id}: {len(path)} 个路径点")

    return agv_paths, uav_paths


def export_paths_to_json(results_file: str, output_file: str = "simulation_paths.json"):
    """将路径数据导出为JSON格式

    Args:
        results_file: 仿真结果文件路径
        output_file: 输出文件路径
    """
    agv_paths, uav_paths = extract_paths_from_results(results_file)

    if not agv_paths and not uav_paths:
        print("没有找到路径数据")
        return

    # 转换为可序列化的格式
    export_data = {
        "agv_paths": {},
        "uav_paths": {},
        "summary": {
            "total_agvs": len(agv_paths),
            "total_uavs": len(uav_paths),
            "total_agv_points": sum(len(path) for path in agv_paths.values()),
            "total_uav_points": sum(len(path) for path in uav_paths.values())
        }
    }

    # 导出AGV路径
    for agv_id, path in agv_paths.items():
        export_data["agv_paths"][agv_id] = {
            "path_points": len(path),
            "start_position": list(path[0]) if path else None,
            "end_position": list(path[-1]) if path else None,
            "coordinates": [list(point) for point in path]
        }

    # 导出UAV路径
    for uav_id, path in uav_paths.items():
        export_data["uav_paths"][uav_id] = {
            "path_points": len(path),
            "start_position": list(path[0]) if path else None,
            "end_position": list(path[-1]) if path else None,
            "coordinates": [list(point) for point in path]
        }

    # 保存到文件
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        print(f"路径数据已导出到 {output_file}")
        print(f"包含 {len(agv_paths)} 个AGV路径和 {len(uav_paths)} 个UAV路径")
    except Exception as e:
        print(f"导出路径数据失败: {e}")


def create_path_visualization(results_file: str, save_path: str = None):
    """创建包含完整路径的仿真可视化

    Args:
        results_file: 仿真结果文件路径
        save_path: 保存路径，如果为None则显示图像
    """
    # 提取路径数据
    agv_paths, uav_paths = extract_paths_from_results(results_file)

    if not agv_paths and not uav_paths:
        print("没有找到路径数据")
        return

    # 尝试从结果文件中读取仓库尺寸
    warehouse_width = 50
    warehouse_height = 50
    try:
        with open(results_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # 尝试从metadata或配置中获取仓库尺寸
            if 'warehouse_dimensions' in data:
                warehouse_width = data['warehouse_dimensions'].get('width', 50)
                warehouse_height = data['warehouse_dimensions'].get('height', 50)
            # 或者从路径数据中推断
            elif agv_paths or uav_paths:
                all_x = []
                all_y = []
                for path in list(agv_paths.values()) + list(uav_paths.values()):
                    for point in path:
                        all_x.append(point[0])
                        all_y.append(point[1])
                if all_x:
                    warehouse_width = max(all_x) + 5
                    warehouse_height = max(all_y) + 5
    except Exception as e:
        print(f"读取仓库尺寸失败，使用默认值50x50: {e}")

    # 创建可视化
    visualizer = SimulationVisualizer(None)  # 不需要warehouse参数用于路径显示

    # 设置图形
    fig, ax = plt.subplots(figsize=(15, 12))
    visualizer.ax = ax

    # 绘制仓库背景（简化版）
    if hasattr(visualizer, 'warehouse') and visualizer.warehouse:
        visualizer.draw_warehouse()
    else:
        # 绘制简单的网格背景
        ax.set_xlim(-0.5, warehouse_width - 0.5)
        ax.set_ylim(-0.5, warehouse_height - 0.5)
        ax.grid(True, alpha=0.3)
        ax.set_xticks(range(0, warehouse_width + 1, 5))
        ax.set_yticks(range(0, warehouse_height + 1, 5))

    # 绘制路径
    visualizer.draw_agv_paths(agv_paths)
    visualizer.draw_uav_paths(uav_paths)

    # 设置标题和标签（与create_snapshot保持一致）
    ax.set_title('AGV-UAV 完整路径可视化', fontsize=16, fontweight='bold')
    ax.set_xlabel('X 坐标')
    ax.set_ylabel('Y 坐标')
    ax.invert_yaxis()  # 使原点在左上角，与create_snapshot保持一致
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"路径可视化已保存到 {save_path}")
    else:
        plt.show()
