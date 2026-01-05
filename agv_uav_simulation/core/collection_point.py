"""
收集点类定义
"""

from typing import Tuple


class CollectionPoint:
    """无人机收集点"""

    def __init__(self, shelf_id: int, item_id: int, quantity: int,
                 approach_point: Tuple[int, int, int], estimated_time: float = 5.0):
        self.shelf_id: int = shelf_id              # 目标货架ID
        self.item_id: int = item_id              # 货物ID
        self.quantity: int = quantity             # 提取数量
        self.approach_point: Tuple[int, int, int] = approach_point  # 接近点（x, y, 高度）
        self.estimated_time: float = estimated_time     # 预计操作时间

    def get_position_2d(self) -> Tuple[int, int]:
        """获取二维位置"""
        return (self.approach_point[0], self.approach_point[1])

    def get_height(self) -> int:
        """获取高度"""
        return self.approach_point[2]

    def __repr__(self) -> str:
        return f"CollectionPoint(shelf={self.shelf_id}, item={self.item_id}x{self.quantity}, pos={self.approach_point})"
