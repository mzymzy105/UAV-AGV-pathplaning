"""
任务规划类定义
"""

from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from .uav_mission import UAVMission


class MissionPlan:
    """任务执行规划"""

    def __init__(self, task_id: str):
        self.task_id: str = task_id                 # 对应的任务ID
        self.agv_path: List[tuple] = []            # AGV移动路径
        self.uav_missions: List['UAVMission'] = [] # 无人机任务序列

        # 优化目标
        self.total_distance: float = 0.0          # 总路径长度
        self.estimated_time: float = 0.0          # 预计完成时间
        self.energy_cost: float = 0.0            # 预计能耗

    def add_uav_mission(self, mission: 'UAVMission'):
        """添加无人机任务"""
        self.uav_missions.append(mission)
        self._update_metrics()

    def set_agv_path(self, path: List[tuple]):
        """设置AGV路径"""
        self.agv_path = path.copy()
        self._update_metrics()

    def _update_metrics(self):
        """更新评估指标"""
        # 计算总距离
        self.total_distance = len(self.agv_path) if self.agv_path else 0

        # 计算预计时间
        agv_time = self.total_distance * 0.5  # AGV速度假设0.5秒/栅格
        uav_time = sum(mission.get_estimated_time() for mission in self.uav_missions)
        self.estimated_time = max(agv_time, uav_time)  # 取最大值，因为是并行执行

        # 计算能耗（简化）
        self.energy_cost = self.total_distance * 0.1  # AGV能耗
        self.energy_cost += sum(mission.get_total_weight() * 0.2 for mission in self.uav_missions)  # 无人机能耗

    def is_feasible(self) -> bool:
        """检查规划是否可行"""
        return all(mission.is_feasible() for mission in self.uav_missions)

    def __repr__(self) -> str:
        return f"MissionPlan(task={self.task_id}, agv_path={len(self.agv_path)}, uav_missions={len(self.uav_missions)}, time={self.estimated_time:.1f}s)"
