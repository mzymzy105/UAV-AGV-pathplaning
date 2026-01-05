"""
路径规划器类定义
"""

import heapq
from typing import Dict, List, Optional, Set, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.warehouse_grid import WarehouseGrid
    from ..core.agv import AGV
    from ..core.task import Task
    from ..core.collection_point import CollectionPoint
    from ..core.uav_mission import UAVMission
    from ..core.mission_plan import MissionPlan


class PathPlanner:
    """路径规划器"""

    def plan_agv_path(self, start: Tuple[int, int], end: Tuple[int, int],
                     warehouse: 'WarehouseGrid') -> List[Tuple[int, int]]:
        """规划AGV路径（A*算法）"""
        return self._a_star_search(start, end, warehouse, 'agv')

    def plan_uav_path_3d(self, start: Tuple[int, int, int],
                        points: List[Tuple[int, int, int]],
                        warehouse: 'WarehouseGrid') -> List[Tuple[int, int, int]]:
        """规划无人机三维路径"""
        # 简化：直接连接所有点
        path = [start]
        path.extend(points)
        return path

    def plan_cooperative_mission(self, task: 'Task', agv: Optional['AGV'],
                               warehouse: 'WarehouseGrid') -> 'MissionPlan':
        """规划协同任务（AGV路径 + 无人机货物收集序列）"""
        from ..core.mission_plan import MissionPlan
        from ..core.uav_mission import UAVMission
        from ..core.collection_point import CollectionPoint

        plan = MissionPlan(task.task_id)

        # 1. 确定AGV路径：取货站 -> 送货站
        agv_start = task.pickup_station
        if agv:
            agv_start = agv.current_grid

        agv_path = self.plan_agv_path(agv_start, task.delivery_station, warehouse)
        plan.set_agv_path(agv_path)

        # 2. 规划无人机收集序列
        collection_points = self.optimize_collection_sequence(
            task.order_items, task.pickup_station, warehouse)

        if collection_points:
            # 创建无人机任务
            uav_mission = UAVMission(
                mission_id=f"{task.task_id}_uav_1",
                takeoff_point=task.pickup_station,
                landing_point=task.delivery_station,
                collection_points=collection_points
            )
            plan.add_uav_mission(uav_mission)

        return plan

    def optimize_collection_sequence(self, items: Dict[int, int],
                                   start_point: Tuple[int, int],
                                   warehouse: 'WarehouseGrid') -> List['CollectionPoint']:
        """优化货物收集序列（旅行商问题变种）"""
        from ..core.collection_point import CollectionPoint

        collection_points = []

        # 为每个货物找到合适的货架
        for item_id, quantity in items.items():
            shelves = warehouse.get_all_shelves_with_item(item_id)
            if not shelves:
                print(f"警告：货物 {item_id} 没有库存")
                continue

            # 简化：选择最近的货架
            nearest_shelf = min(shelves,
                              key=lambda s: self._manhattan_distance(start_point, s.location))

            # 创建收集点
            approach_point = nearest_shelf.get_uav_approach_point(1)  # 默认第1层
            point = CollectionPoint(
                shelf_id=nearest_shelf.shelf_id,
                item_id=item_id,
                quantity=quantity,
                approach_point=approach_point
            )
            collection_points.append(point)

        # 简化：不进行TSP优化，直接返回
        return collection_points

    def _a_star_search(self, start: Tuple[int, int], goal: Tuple[int, int],
                      warehouse: 'WarehouseGrid', vehicle_type: str) -> List[Tuple[int, int]]:
        """A*搜索算法"""
        frontier = []
        heapq.heappush(frontier, (0, start))
        came_from: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
        cost_so_far: Dict[Tuple[int, int], float] = {start: 0}

        while frontier:
            current_cost, current = heapq.heappop(frontier)

            if current == goal:
                break

            for neighbor in warehouse.get_neighbor_grids(current[0], current[1]):
                # 检查可通行性
                traversable = (warehouse.is_traversable_agv(neighbor[0], neighbor[1])
                             if vehicle_type == 'agv' else
                             warehouse.is_traversable_uav(neighbor[0], neighbor[1], 1))

                if not traversable:
                    continue

                new_cost = cost_so_far[current] + warehouse.get_grid_cost(neighbor[0], neighbor[1], vehicle_type)

                if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                    cost_so_far[neighbor] = new_cost
                    priority = new_cost + self._heuristic(neighbor, goal)
                    heapq.heappush(frontier, (priority, neighbor))
                    came_from[neighbor] = current

        # 重建路径
        if goal not in came_from:
            return []  # 无路径

        path = []
        current = goal
        while current is not None:
            path.append(current)
            current = came_from[current]
        path.reverse()

        return path

    def _heuristic(self, a: Tuple[int, int], b: Tuple[int, int]) -> float:
        """启发式函数：曼哈顿距离"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _manhattan_distance(self, a: Tuple[int, int], b: Tuple[int, int]) -> float:
        """计算曼哈顿距离"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def find_optimal_rendezvous_point(self, agv_path: List[Tuple[int, int]],
                                    collection_points: List['CollectionPoint'],
                                    warehouse: 'WarehouseGrid') -> Tuple[int, int]:
        """寻找最优的无人机起降点"""
        # 简化：返回AGV路径上的第一个点
        return agv_path[0] if agv_path else (0, 0)
