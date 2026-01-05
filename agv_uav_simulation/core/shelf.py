"""
货架类定义
"""

from typing import Dict, List, Tuple


class Shelf:
    """仓库中的货架"""

    def __init__(self, shelf_id: int, location: Tuple[int, int], height_levels: int = 3):
        self.shelf_id: int = shelf_id                 # 货架唯一标识
        self.location: Tuple[int, int] = location     # 货架基础位置栅格
        self.height_levels: int = height_levels       # 货架层数
        self.access_point: Tuple[int, int] = location # 最佳访问点栅格（默认为货架位置）
        self.inventory: Dict[int, int] = {}           # 货物ID到数量的映射
        self.max_capacity: int = 100                 # 最大容量

    def get_available_items(self) -> List[int]:
        """获取有库存的货物ID列表"""
        return [item_id for item_id, quantity in self.inventory.items() if quantity > 0]

    def pick_item(self, item_id: int, quantity: int) -> bool:
        """从货架提取货物"""
        if item_id in self.inventory and self.inventory[item_id] >= quantity:
            self.inventory[item_id] -= quantity
            if self.inventory[item_id] == 0:
                del self.inventory[item_id]
            return True
        return False

    def restock_item(self, item_id: int, quantity: int):
        """向货架补货"""
        if item_id not in self.inventory:
            self.inventory[item_id] = 0
        self.inventory[item_id] += quantity

    def get_uav_approach_point(self, height_level: int) -> Tuple[int, int, int]:
        """获取无人机接近该货架指定层的位置（x, y, 高度）"""
        x, y = self.location
        # 高度基于层数，假设每层间隔1米
        height = height_level
        return (x, y, height)

    def get_total_inventory(self) -> int:
        """获取货架总库存量"""
        return sum(self.inventory.values())

    def is_empty(self) -> bool:
        """检查货架是否为空"""
        return len(self.inventory) == 0

    def has_item(self, item_id: int, quantity: int = 1) -> bool:
        """检查货架是否有指定数量的货物"""
        return item_id in self.inventory and self.inventory[item_id] >= quantity

    def __repr__(self) -> str:
        return f"Shelf(id={self.shelf_id}, location={self.location}, inventory={self.inventory})"
