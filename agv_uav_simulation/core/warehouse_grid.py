"""
仓库栅格地图类定义
"""

import json
from typing import Dict, List, Optional, Set, Tuple
from .grid_cell import GridCell
from .shelf import Shelf


class WarehouseGrid:
    """基于栅格的仓库地图"""

    def __init__(self, width: int, height: int, grid_size: float = 0.5):
        self.width: int = width                    # 栅格地图宽度（列数）
        self.height: int = height                  # 栅格地图高度（行数）
        self.grid_size: float = grid_size          # 每个栅格的实际尺寸（米）

        # 初始化栅格地图
        self.grid_map: List[List[GridCell]] = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append(GridCell(x, y))
            self.grid_map.append(row)

        # 功能区域
        self.charging_stations: List[Tuple[int, int]] = []  # 充电站栅格坐标
        self.work_stations: List[Tuple[int, int]] = []      # 工作站栅格坐标
        self.no_fly_zones: List[Tuple[int, int]] = []       # 禁飞区栅格坐标

        # 货架系统
        self.shelf_locations: Dict[int, Shelf] = {}          # 货架ID到货架对象的映射
        self.shelf_grids: Set[Tuple[int, int]] = set()       # 所有货架占用的栅格

    def initialize_from_config(self, config_file: str):
        """从配置文件初始化仓库布局"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)

            # 设置充电站
            if 'charging_stations' in config:
                self.charging_stations = [tuple(pos) for pos in config['charging_stations']]
                for pos in self.charging_stations:
                    if self._is_valid_position(pos):
                        self.grid_map[pos[1]][pos[0]].region_type = 'charging'

            # 设置工作站
            if 'work_stations' in config:
                self.work_stations = [tuple(pos) for pos in config['work_stations']]
                for pos in self.work_stations:
                    if self._is_valid_position(pos):
                        self.grid_map[pos[1]][pos[0]].region_type = 'workstation'

            # 设置禁飞区
            if 'no_fly_zones' in config:
                self.no_fly_zones = [tuple(pos) for pos in config['no_fly_zones']]
                for pos in self.no_fly_zones:
                    if self._is_valid_position(pos):
                        self.grid_map[pos[1]][pos[0]].is_traversable_uav_low = False
                        self.grid_map[pos[1]][pos[0]].is_traversable_uav_high = False
                        self.grid_map[pos[1]][pos[0]].region_type = 'no_fly'

            # 设置货架
            if 'shelves' in config:
                for shelf_config in config['shelves']:
                    shelf_id = shelf_config['id']
                    location = tuple(shelf_config['location'])
                    height_levels = shelf_config.get('height_levels', 3)

                    shelf = Shelf(shelf_id, location, height_levels)

                    # 设置货架库存
                    if 'inventory' in shelf_config:
                        for item_id, quantity in shelf_config['inventory'].items():
                            shelf.restock_item(int(item_id), quantity)

                    self.add_shelf(shelf)

        except FileNotFoundError:
            print(f"配置文件 {config_file} 未找到，使用默认布局")
        except json.JSONDecodeError:
            print(f"配置文件 {config_file} 格式错误")

    def add_shelf(self, shelf: Shelf):
        """添加货架到地图"""
        self.shelf_locations[shelf.shelf_id] = shelf

        # 标记货架占用的栅格
        x, y = shelf.location
        self.shelf_grids.add((x, y))
        self.grid_map[y][x].region_type = 'shelf'
        self.grid_map[y][x].shelf_id = shelf.shelf_id

    def is_traversable_agv(self, x: int, y: int) -> bool:
        """检查栅格是否可供AGV通行"""
        if not self._is_valid_position((x, y)):
            return False
        cell = self.grid_map[y][x]
        return cell.can_traverse_agv()

    def is_traversable_uav(self, x: int, y: int, height: int) -> bool:
        """检查栅格在指定高度是否可供无人机通行"""
        if not self._is_valid_position((x, y)):
            return False
        cell = self.grid_map[y][x]
        return cell.can_traverse_uav(height)

    def get_neighbor_grids(self, x: int, y: int, include_diagonal: bool = False) -> List[Tuple[int, int]]:
        """获取相邻栅格坐标"""
        neighbors = []
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # 上下左右

        if include_diagonal:
            directions.extend([(-1, -1), (-1, 1), (1, -1), (1, 1)])  # 斜向

        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if self._is_valid_position((nx, ny)):
                neighbors.append((nx, ny))

        return neighbors

    def get_grid_cost(self, x: int, y: int, vehicle_type: str) -> float:
        """获取通行该栅格的代价"""
        if not self._is_valid_position((x, y)):
            return float('inf')
        return self.grid_map[y][x].get_cost(vehicle_type)

    def set_grid_occupied(self, x: int, y: int, occupier_id: str):
        """设置栅格被占用"""
        if self._is_valid_position((x, y)):
            self.grid_map[y][x].set_occupied(occupier_id)

    def set_grid_free(self, x: int, y: int):
        """释放栅格占用"""
        if self._is_valid_position((x, y)):
            self.grid_map[y][x].set_free()

    def find_pathable_position_near(self, target_x: int, target_y: int, radius: int) -> Tuple[int, int]:
        """在目标位置附近寻找可通行位置"""
        # 使用BFS寻找最近的可通行位置
        from collections import deque

        visited = set()
        queue = deque([(target_x, target_y, 0)])

        while queue:
            x, y, dist = queue.popleft()
            if (x, y) in visited:
                continue
            visited.add((x, y))

            if dist > radius:
                break

            if self.is_traversable_agv(x, y):
                return (x, y)

            # 添加邻居
            for nx, ny in self.get_neighbor_grids(x, y):
                if (nx, ny) not in visited:
                    queue.append((nx, ny, dist + 1))

        # 如果没找到，返回原位置（可能需要处理边界情况）
        return (target_x, target_y)

    def get_shelf_access_point(self, shelf_id: int) -> Tuple[int, int]:
        """获取货架的最近可访问点"""
        if shelf_id in self.shelf_locations:
            shelf = self.shelf_locations[shelf_id]
            return shelf.access_point
        return (0, 0)  # 默认位置

    def _is_valid_position(self, position: Tuple[int, int]) -> bool:
        """检查位置是否在地图范围内"""
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height

    def get_cell(self, x: int, y: int) -> Optional[GridCell]:
        """获取指定位置的栅格单元"""
        if self._is_valid_position((x, y)):
            return self.grid_map[y][x]
        return None

    def get_all_shelves_with_item(self, item_id: int) -> List[Shelf]:
        """获取所有包含指定货物的货架"""
        return [shelf for shelf in self.shelf_locations.values() if shelf.has_item(item_id)]

    def __repr__(self) -> str:
        return f"WarehouseGrid({self.width}x{self.height}, grid_size={self.grid_size}m)"
