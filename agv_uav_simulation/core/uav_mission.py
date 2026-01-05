"""
无人机任务类定义
"""

from typing import List, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .collection_point import CollectionPoint


class UAVMission:
    """无人机任务"""

    def __init__(self, mission_id: str, takeoff_point: Tuple[int, int],
                 landing_point: Tuple[int, int], collection_points: List['CollectionPoint']):
        self.mission_id: str = mission_id             # 任务标识
        self.takeoff_point: Tuple[int, int] = takeoff_point  # 起飞位置
        self.landing_point: Tuple[int, int] = landing_point   # 降落位置
        self.collection_points: List['CollectionPoint'] = collection_points.copy()  # 收集点序列

        # 约束条件
        self.max_payload: float = 5.0         # 最大载重约束
        self.max_flight_time: float = 300.0   # 最大飞行时间（秒）

    def get_total_weight(self) -> float:
        """计算任务总重量（简化计算）"""
        # 假设每件货物重1kg
        return sum(point.quantity for point in self.collection_points)

    def get_estimated_time(self) -> float:
        """估算任务执行时间"""
        # 简化计算：起飞+收集时间+降落
        collection_time = sum(point.estimated_time for point in self.collection_points)
        flight_time = len(self.collection_points) * 10.0  # 假设每次飞行10秒
        return collection_time + flight_time

    def is_feasible(self) -> bool:
        """检查任务是否可行"""
        total_weight = self.get_total_weight()
        estimated_time = self.get_estimated_time()

        return (total_weight <= self.max_payload and
                estimated_time <= self.max_flight_time)

    def __repr__(self) -> str:
        return f"UAVMission(id={self.mission_id}, points={len(self.collection_points)}, weight={self.get_total_weight():.1f}kg)"
