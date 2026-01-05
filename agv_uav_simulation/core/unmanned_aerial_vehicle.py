"""
无人机类定义
"""

from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .mission_item import MissionItem
    from .task import Task
    from .warehouse_grid import WarehouseGrid


class UnmannedAerialVehicle:
    """无人机"""

    def __init__(self, uav_id: str, max_payload: float = 5.0):
        self.uav_id: str = uav_id                   # 无人机唯一标识
        self.current_grid: Tuple[int, int, int] = (0, 0, 0)  # 当前三维位置（x, y, 高度）
        self.carrier_agv_id: str = ""             # 所属AGV ID
        self.battery_level: float = 100.0         # 当前电量
        self.max_payload: float = max_payload      # 最大载重量
        self.current_payload: float = 0.0         # 当前载重

        # 任务相关
        self.mission_items: List['MissionItem'] = []  # 任务项列表（货物收集点）
        self.collected_items: Dict[int, int] = {}  # 已收集的货物（货物ID:数量）
        self.flight_path: List[Tuple[int, int, int]] = []  # 飞行路径
        self.path_index: int = 0                  # 当前路径点索引
        self.task_items: Dict[int, int] = {}     # 任务需要的货物（货物ID:数量）

        # 性能参数
        self.flight_speed: float = 8.0            # 飞行速度（比AGV快3-5倍）
        self.hover_power: float = 2.0            # 悬停功耗
        self.flight_power: float = 5.0           # 飞行功耗

        # 状态
        self.status: str = 'landed'               # 'flying', 'hovering', 'landed', 'returning', 'returned'
        self._flight_timer: float = 0.0          # 飞行计时器

    def takeoff_from_agv(self, agv_position: Tuple[int, int]) -> bool:
        """从AGV起飞"""
        if self.status != 'landed':
            return False

        self.current_grid = (agv_position[0], agv_position[1], 0)
        self.status = 'flying'
        print(f"UAV {self.uav_id}: 从AGV起飞")
        return True

    def land_to_agv(self, agv_position: Tuple[int, int]) -> bool:
        """降落到AGV"""
        if self.status not in ['flying', 'returning']:
            return False

        self.current_grid = (agv_position[0], agv_position[1], 0)
        self.status = 'landed'
        print(f"UAV {self.uav_id}: 降落到AGV")
        return True

    def fly_to_next_point(self) -> bool:
        """飞向下一个路径点"""
        if not self.flight_path or self.path_index >= len(self.flight_path):
            if self.status == 'returning':
                self.status = 'landed'
                print(f"UAV {self.uav_id}: 已返回并着陆")
            return True

        next_point = self.flight_path[self.path_index]
        print(f"UAV {self.uav_id}: 飞向路径点 {self.path_index + 1}/{len(self.flight_path)}: {next_point}")
        self.current_grid = next_point
        self.path_index += 1

        # 如果到达货架位置，模拟收集货物
        # 检查是否是货架位置（高度为2的点，且不在起点和终点）
        if (next_point[2] == 2 and  # 货架高度为2
            self.path_index > 0 and  # 不是起飞点
            self.path_index < len(self.flight_path) - 1):  # 不是着陆点

            # 找到对应的货物ID
            shelf_positions = {
                1: (15, 15, 2),
                2: (25, 15, 2),
                3: (35, 15, 2),
            }
            for item_id, shelf_pos in shelf_positions.items():
                if (next_point[0], next_point[1], next_point[2]) == shelf_pos:
                    # 根据任务需求收集货物数量
                    required_quantity = self.task_items.get(item_id, 0)
                    if required_quantity > 0:
                        # 收集所需数量的货物
                        if item_id not in self.collected_items:
                            self.collected_items[item_id] = 0
                        # 收集所需的数量（一次性收集完）
                        self.collected_items[item_id] = required_quantity
                        print(f"UAV {self.uav_id}: 在货架 {item_id} 收集到 {required_quantity} 件货物，当前收集: {self.collected_items}")
                    break

        # 检查是否到达终点
        if self.path_index >= len(self.flight_path):
            self.status = 'returned'
            print(f"UAV {self.uav_id}: 任务完成，共收集 {sum(self.collected_items.values())} 件货物，返回AGV")
            return True

        return False

    def execute_mission_plan(self, mission_plan):
        """执行任务规划"""
        # 这里简化处理，实际应该解析mission_plan
        if hasattr(mission_plan, 'uav_missions') and mission_plan.uav_missions:
            uav_mission = mission_plan.uav_missions[0]  # 简化：只执行第一个任务
            self.flight_path = uav_mission.collection_points  # 假设collection_points是路径点
            self.path_index = 0
            self.status = 'flying'
            print(f"UAV {self.uav_id}: 开始执行任务")

    def execute_mission(self, task_items: Dict[int, int], agv_position: Tuple[int, int]):
        """执行货物收集任务"""
        print(f"UAV {self.uav_id}: execute_mission被调用")
        print(f"UAV {self.uav_id}: 收到任务 {task_items}，AGV位置 {agv_position}")

        # 保存任务需求
        self.task_items = {int(k): int(v) for k, v in task_items.items()}
        self.collected_items = {}  # 重置收集的货物

        # 简化：创建一条简单的飞行路径（实际应该基于仓库布局和货物位置）
        # 假设货物在固定的货架位置
        shelf_positions = {
            1: (15, 15, 2),  # 货架1位置
            2: (25, 15, 2),  # 货架2位置
            3: (35, 15, 2),  # 货架3位置
        }

        # 创建飞行路径：从当前位置起飞到巡航高度 -> 访问货架 -> 返回
        self.flight_path = []

        # 从当前位置起飞到巡航高度（3米）
        cruise_altitude = (self.current_grid[0], self.current_grid[1], 3)
        self.flight_path.append(cruise_altitude)

        # 访问需要货物的货架（每个货架访问一次，收集时根据需求数量收集）
        visited_shelves = []
        for item_id_str, quantity in task_items.items():
            item_id = int(item_id_str)  # 转换为整数
            print(f"UAV {self.uav_id}: 检查货物 {item_id} (类型: {type(item_id)})，需要数量: {quantity}")
            if item_id in shelf_positions:
                shelf_pos = shelf_positions[item_id]
                # 飞到货架上方
                self.flight_path.append(shelf_pos)
                visited_shelves.append(item_id)
                print(f"UAV {self.uav_id}: 将访问货架 {item_id} 位置 {shelf_pos}")
            else:
                print(f"UAV {self.uav_id}: 找不到货架 {item_id} 的位置")

        # 返回AGV并着陆
        return_pos = (agv_position[0], agv_position[1], 0)
        self.flight_path.append(return_pos)

        # 开始飞行
        self.path_index = 0
        self.status = 'flying'
        print(f"UAV {self.uav_id}: 飞行路径规划完成，共 {len(self.flight_path)} 个路径点")

    def pick_item_from_shelf(self, shelf_id: int, item_id: int, quantity: int,
                           warehouse: 'WarehouseGrid') -> bool:
        """从货架提取货物"""
        if shelf_id not in warehouse.shelf_locations:
            return False

        shelf = warehouse.shelf_locations[shelf_id]
        item_weight = 1.0  # 假设每件货物重1kg，实际应该从配置中获取

        # 检查载重
        if self.current_payload + item_weight * quantity > self.max_payload:
            print(f"UAV {self.uav_id}: 载重不足，无法提取货物")
            return False

        # 从货架提取
        if shelf.pick_item(item_id, quantity):
            # 添加到无人机载重
            if item_id not in self.collected_items:
                self.collected_items[item_id] = 0
            self.collected_items[item_id] += quantity
            self.current_payload += item_weight * quantity

            print(f"UAV {self.uav_id}: 从货架{shelf_id}提取货物{item_id}x{quantity}")
            return True

        return False

    def calculate_payload_remaining(self) -> float:
        """计算剩余载重能力"""
        return self.max_payload - self.current_payload

    def emergency_return(self):
        """紧急返航"""
        self.status = 'returning'
        # 简化：直接返回AGV位置（需要知道AGV位置）
        print(f"UAV {self.uav_id}: 紧急返航")

    def update(self, delta_time: float = 1.0):
        """更新无人机状态"""
        if self.status == 'flying':
            # 简化：UAV立即移动到下一个路径点
            self.fly_to_next_point()

            # 消耗电量
            self.battery_level -= self.flight_power * delta_time

        elif self.status == 'hovering':
            # 悬停消耗电量
            self.battery_level -= self.hover_power * delta_time

        # 检查电量
        if self.battery_level <= 10.0 and self.status != 'returning':
            print(f"UAV {self.uav_id}: 电量低，准备返航")
            self.emergency_return()

    def get_position_2d(self) -> Tuple[int, int]:
        """获取二维位置"""
        return (self.current_grid[0], self.current_grid[1])

    def __repr__(self) -> str:
        return f"UAV(id={self.uav_id}, pos={self.current_grid}, status={self.status}, payload={self.current_payload:.1f}/{self.max_payload:.1f}kg)"
