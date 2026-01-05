"""
栅格单元类定义
"""

from typing import Optional


class GridCell:
    """栅格地图中的单个单元格"""

    def __init__(self, x: int, y: int):
        self.x: int = x                        # 栅格x坐标
        self.y: int = y                        # 栅格y坐标
        self.is_traversable_agv: bool = True   # AGV是否可通行
        self.is_traversable_uav_low: bool = True   # 无人机低空是否可通行
        self.is_traversable_uav_high: bool = True  # 无人机高空是否可通行
        self.height: float = 0.0               # 地面高度
        self.cost_weight: float = 1.0          # 通行代价权重（1.0为正常，>1.0为困难地形）
        self.region_type: str = 'normal'       # 区域类型：'normal', 'charging', 'workstation', 'shelf', 'no_fly'
        self.occupied_by: Optional[str] = None # 当前占用者ID（None表示空闲）
        self.shelf_id: Optional[int] = None    # 如果是货架栅格，对应的货架ID

    def set_occupied(self, occupier_id: str) -> bool:
        """设置栅格被占用"""
        if self.occupied_by is None:
            self.occupied_by = occupier_id
            return True
        return False

    def set_free(self) -> bool:
        """释放栅格占用"""
        if self.occupied_by is not None:
            self.occupied_by = None
            return True
        return False

    def is_free(self) -> bool:
        """检查栅格是否空闲"""
        return self.occupied_by is None

    def can_traverse_agv(self) -> bool:
        """检查AGV是否可以通行"""
        return self.is_traversable_agv and self.is_free()

    def can_traverse_uav(self, height: int) -> bool:
        """检查无人机在指定高度是否可以通行"""
        if height <= 1:  # 低空
            return self.is_traversable_uav_low
        else:  # 高空
            return self.is_traversable_uav_high

    def get_cost(self, vehicle_type: str) -> float:
        """获取通行代价"""
        base_cost = 1.0
        if vehicle_type == 'agv':
            if not self.is_traversable_agv:
                return float('inf')
        elif vehicle_type == 'uav':
            # 无人机代价基于高度，但这里简化处理
            pass
        return base_cost * self.cost_weight

    def __repr__(self) -> str:
        return f"GridCell({self.x}, {self.y}, type={self.region_type}, occupied={self.occupied_by})"
