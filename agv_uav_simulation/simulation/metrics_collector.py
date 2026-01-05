"""
指标收集器类定义
"""

import json
import time
from typing import Dict, List, TYPE_CHECKING
from collections import defaultdict

if TYPE_CHECKING:
    from ..core.agv import AGV
    from ..core.unmanned_aerial_vehicle import UnmannedAerialVehicle
    from ..core.task import Task


class MetricsCollector:
    """性能指标收集器"""

    def __init__(self):
        self.metrics_history: List[Dict] = []    # 历史指标数据
        self.start_time: float = time.time()    # 开始时间

        # 累积指标
        self.total_agv_distance: float = 0.0    # AGV总行驶距离
        self.total_uav_flight_time: float = 0.0 # 无人机总飞行时间
        self.total_energy_consumed: float = 0.0 # 总能耗
        self.tasks_completed: int = 0          # 完成的任务数

    def record_step(self, current_time: float,
                   agvs: List['AGV'],
                   uavs: List['UnmannedAerialVehicle'],
                   tasks: List['Task']):
        """记录当前步的指标"""
        step_metrics = {
            'timestamp': current_time,
            'agv_metrics': [],
            'uav_metrics': [],
            'task_metrics': [],
            'system_metrics': {}
        }

        # 收集AGV指标
        for agv in agvs:
            agv_metric = {
                'id': agv.agv_id,
                'position': agv.current_grid,
                'status': agv.status,
                'battery': agv.battery_level,
                'has_uav': agv.carrying_uav
            }
            step_metrics['agv_metrics'].append(agv_metric)

        # 收集无人机指标
        for uav in uavs:
            uav_metric = {
                'id': uav.uav_id,
                'position': uav.current_grid,
                'status': uav.status,
                'battery': uav.battery_level,
                'payload': uav.current_payload,
                'collected_items': uav.collected_items.copy()
            }
            step_metrics['uav_metrics'].append(uav_metric)

        # 收集任务指标
        for task in tasks:
            task_metric = {
                'id': task.task_id,
                'status': task.status,
                'progress': task.progress,
                'priority': task.priority
            }
            step_metrics['task_metrics'].append(task_metric)

        # 收集系统级指标
        step_metrics['system_metrics'] = {
            'active_agvs': len([agv for agv in agvs if agv.status != 'idle']),
            'active_uavs': len([uav for uav in uavs if uav.status != 'landed']),
            'completed_tasks': len([task for task in tasks if task.is_completed()]),
            'pending_tasks': len([task for task in tasks if task.status == 'pending'])
        }

        self.metrics_history.append(step_metrics)

        # 更新累积指标
        self._update_cumulative_metrics(agvs, uavs, tasks)

    def _update_cumulative_metrics(self, agvs: List['AGV'],
                                 uavs: List['UnmannedAerialVehicle'],
                                 tasks: List['Task']):
        """更新累积指标"""
        # 这里简化处理，实际应该计算增量
        pass

    def generate_report(self) -> Dict:
        """生成性能报告"""
        if not self.metrics_history:
            return {}

        final_metrics = self.metrics_history[-1]
        total_time = final_metrics['timestamp']

        report = {
            'simulation_duration': total_time,
            'total_steps': len(self.metrics_history),
            'final_completion_rate': final_metrics['system_metrics']['completed_tasks'] /
                                   len(final_metrics['task_metrics']) if final_metrics['task_metrics'] else 0,

            # 效率指标
            'average_agv_utilization': self._calculate_agv_utilization(),
            'average_uav_utilization': self._calculate_uav_utilization(),
            'task_completion_time': self._calculate_average_task_time(),

            # 能耗指标
            'total_energy_consumed': self.total_energy_consumed,
            'average_energy_per_task': self.total_energy_consumed /
                                     max(1, final_metrics['system_metrics']['completed_tasks']),

            # 距离指标
            'total_agv_distance': self.total_agv_distance,
            'total_uav_flight_time': self.total_uav_flight_time
        }

        return report

    def _calculate_agv_utilization(self) -> float:
        """计算AGV平均利用率"""
        if not self.metrics_history:
            return 0.0

        total_agv_steps = 0
        active_steps = 0

        for step in self.metrics_history:
            total_agv_steps += len(step['agv_metrics'])
            active_steps += step['system_metrics']['active_agvs']

        return active_steps / max(1, total_agv_steps)

    def _calculate_uav_utilization(self) -> float:
        """计算无人机平均利用率"""
        if not self.metrics_history:
            return 0.0

        total_uav_steps = 0
        active_steps = 0

        for step in self.metrics_history:
            total_uav_steps += len(step['uav_metrics'])
            active_steps += step['system_metrics']['active_uavs']

        return active_steps / max(1, total_uav_steps)

    def _calculate_average_task_time(self) -> float:
        """计算平均任务完成时间"""
        # 简化：返回总仿真时间
        return self.metrics_history[-1]['timestamp'] if self.metrics_history else 0.0

    def save_to_file(self, filename: str):
        """保存指标数据到文件"""
        data = {
            'report': self.generate_report(),
            'history': self.metrics_history
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def get_task_completion_timeline(self) -> List[Dict]:
        """获取任务完成时间线"""
        timeline = []
        current_completed = set()

        for step in self.metrics_history:
            step_completed = set()
            for task in step['task_metrics']:
                if task['status'] == 'completed':
                    step_completed.add(task['id'])

            new_completions = step_completed - current_completed
            if new_completions:
                timeline.append({
                    'time': step['timestamp'],
                    'completed_tasks': list(new_completions)
                })
                current_completed.update(new_completions)

        return timeline
