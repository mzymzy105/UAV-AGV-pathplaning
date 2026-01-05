"""
仿真引擎类定义
"""

import time
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.agv import AGV
    from ..core.unmanned_aerial_vehicle import UnmannedAerialVehicle
    from ..core.task import Task
    from ..simulation.metrics_collector import MetricsCollector


class SimulationEngine:
    """仿真引擎"""

    def __init__(self, max_steps: int = 10000, time_step: float = 1.0):
        self.max_steps: int = max_steps          # 最大仿真步数
        self.time_step: float = time_step        # 时间步长（秒）
        self.current_step: int = 0              # 当前步数
        self.current_time: float = 0.0          # 当前仿真时间
        self.is_running: bool = False           # 仿真运行状态

        # 仿真对象
        self.agvs: List['AGV'] = []
        self.uavs: List['UnmannedAerialVehicle'] = []
        self.tasks: List['Task'] = []
        self.metrics_collector: Optional['MetricsCollector'] = None

    def add_agv(self, agv: 'AGV'):
        """添加AGV到仿真"""
        self.agvs.append(agv)

    def add_uav(self, uav: 'UnmannedAerialVehicle'):
        """添加无人机到仿真"""
        self.uavs.append(uav)

    def add_task(self, task: 'Task'):
        """添加任务到仿真"""
        self.tasks.append(task)

    def set_metrics_collector(self, collector: 'MetricsCollector'):
        """设置指标收集器"""
        self.metrics_collector = collector

    def start(self):
        """开始仿真"""
        self.is_running = True
        self.current_step = 0
        self.current_time = 0.0
        print("仿真开始...")

    def stop(self):
        """停止仿真"""
        self.is_running = False
        print("仿真结束")

    def step(self) -> bool:
        """执行一步仿真"""
        if not self.is_running:
            return False

        self.current_step += 1
        self.current_time += self.time_step

        # 检查是否达到最大步数
        if self.current_step >= self.max_steps:
            self.stop()
            return False

        # 检查是否所有任务完成
        if self._all_tasks_completed():
            self.stop()
            return False

        # 收集指标
        if self.metrics_collector:
            self.metrics_collector.record_step(self.current_time, self.agvs, self.uavs, self.tasks)

        return True

    def update_all(self, warehouse):
        """更新所有仿真对象"""
        # 更新AGV
        for agv in self.agvs:
            agv.update(warehouse, self.time_step)

        # 更新无人机
        for uav in self.uavs:
            uav.update(self.time_step)

    def is_finished(self) -> bool:
        """检查仿真是否结束"""
        return not self.is_running

    def _all_tasks_completed(self) -> bool:
        """检查所有任务是否完成"""
        # 检查任务是否都完成
        tasks_completed = all(task.is_completed() for task in self.tasks)
        
        # 如果任务完成，还要检查AGV是否还有正在执行的任务（前往送货站）
        if tasks_completed:
            # 检查是否有AGV还在移动或等待（可能正在前往送货站）
            active_agvs = [agv for agv in self.agvs if agv.status in ['moving', 'waiting_uav']]
            if active_agvs:
                # 还有AGV在执行任务，继续仿真
                return False
        
        return tasks_completed

    def get_completion_rate(self) -> float:
        """获取任务完成率"""
        if not self.tasks:
            return 1.0
        completed = sum(1 for task in self.tasks if task.is_completed())
        return completed / len(self.tasks)

    def get_statistics(self) -> dict:
        """获取仿真统计信息"""
        return {
            'current_step': self.current_step,
            'current_time': self.current_time,
            'completion_rate': self.get_completion_rate(),
            'active_agvs': len([agv for agv in self.agvs if agv.status != 'idle']),
            'active_uavs': len([uav for uav in self.uavs if uav.status != 'landed']),
            'pending_tasks': len([task for task in self.tasks if task.status == 'pending'])
        }

    def run_full_simulation(self, warehouse) -> dict:
        """运行完整仿真"""
        self.start()

        while not self.is_finished():
            self.update_all(warehouse)
            if not self.step():
                break

            # 简单的进度显示
            if self.current_step % 100 == 0:
                stats = self.get_statistics()
                print(f"Step {stats['current_step']}: 完成率 {stats['completion_rate']:.2f}")

        return self.get_statistics()
