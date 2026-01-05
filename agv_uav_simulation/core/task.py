"""
任务类定义
"""

import time
from typing import Dict, Optional, Tuple, TYPE_CHECKING, List

if TYPE_CHECKING:
    from .warehouse_grid import WarehouseGrid
    from .mission_plan import MissionPlan


class Task:
    """任务类"""

    def __init__(self, task_id: str, order_items: Dict[int, int],
                 pickup_station: Tuple[int, int], delivery_station: Tuple[int, int]):
        self.task_id: str = task_id                 # 任务唯一标识
        self.order_items: Dict[int, int] = order_items.copy()  # 订单内容{货物ID: 数量}
        self.pickup_station: Tuple[int, int] = pickup_station  # 取货工作站位置
        self.delivery_station: Tuple[int, int] = delivery_station # 送货工作站位置

        # 状态跟踪
        self.status: str = 'pending'               # 'pending', 'assigned', 'in_progress', 'completed'
        self.assigned_agv: Optional[str] = None    # 分配的AGV ID
        self.progress: float = 0.0                # 完成进度（0-1）

        # 时间约束
        self.creation_time: float = time.time()   # 任务创建时间
        self.deadline: Optional[float] = None     # 最晚完成时间
        self.priority: int = 1                    # 优先级（1-10）

        # 内部跟踪
        self._collected_items: Dict[int, int] = {} # 已收集的货物

    def generate_mission_plan(self, warehouse: 'WarehouseGrid') -> 'MissionPlan':
        """生成任务执行计划（哪些货架取哪些货物）"""
        from ..planning.path_planner import PathPlanner
        from .mission_plan import MissionPlan

        planner = PathPlanner()
        return planner.plan_cooperative_mission(self, None, warehouse)  # AGV暂时传None

    def update_progress(self, collected_items: Dict[int, int]):
        """更新任务进度"""
        # 确保键类型一致（转换为整数）
        self._collected_items = {int(k): int(v) for k, v in collected_items.items()}

        # 计算进度
        total_required = sum(self.order_items.values())
        total_collected = 0

        for item_id, quantity in self._collected_items.items():
            if item_id in self.order_items:
                total_collected += min(quantity, self.order_items[item_id])

        self.progress = min(1.0, total_collected / total_required) if total_required > 0 else 1.0

        if self.progress >= 1.0:
            self.status = 'completed'

    def is_completed(self) -> bool:
        """检查任务是否完成"""
        return self.status == 'completed'

    def get_remaining_items(self) -> Dict[int, int]:
        """获取剩余需要收集的货物"""
        remaining = self.order_items.copy()
        for item_id, collected in self._collected_items.items():
            if item_id in remaining:
                remaining[item_id] = max(0, remaining[item_id] - collected)
                if remaining[item_id] == 0:
                    del remaining[item_id]
        return remaining

    def get_total_item_count(self) -> int:
        """获取任务总货物数量"""
        return sum(self.order_items.values())

    def get_collected_count(self) -> int:
        """获取已收集的货物数量"""
        return sum(self._collected_items.values())

    def set_deadline(self, hours: float):
        """设置截止时间（小时）"""
        self.deadline = self.creation_time + hours * 3600

    def is_overdue(self) -> bool:
        """检查是否超时"""
        if self.deadline is None:
            return False
        return time.time() > self.deadline

    def get_time_remaining(self) -> Optional[float]:
        """获取剩余时间（秒）"""
        if self.deadline is None:
            return None
        return max(0, self.deadline - time.time())

    def __repr__(self) -> str:
        return f"Task(id={self.task_id}, items={self.order_items}, progress={self.progress:.2f}, status={self.status})"
