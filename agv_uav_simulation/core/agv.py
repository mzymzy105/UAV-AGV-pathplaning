"""
AGV（自动导引车）类定义
"""

from typing import List, Optional, Tuple, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from .task import Task
    from .unmanned_aerial_vehicle import UnmannedAerialVehicle
    from .warehouse_grid import WarehouseGrid


class AGV:
    """自动导引车"""

    def __init__(self, agv_id: str, initial_position: Tuple[int, int]):
        self.agv_id: str = agv_id                   # AGV唯一标识
        self.current_grid: Tuple[int, int] = initial_position  # 当前所在栅格
        self.battery_level: float = 100.0          # 当前电量（0-100%）
        self.max_battery: float = 100.0           # 最大电量
        self.carrying_uav: bool = False           # 是否携带无人机
        self.uav: Optional['UnmannedAerialVehicle'] = None  # 携带的无人机对象

        # 任务相关
        self.current_task: Optional['Task'] = None # 当前执行的任务
        self.path: List[Tuple[int, int]] = []      # 当前路径栅格序列
        self.path_index: int = 0                  # 当前路径点索引

        # 状态标志
        self.status: str = 'idle'                  # 'idle', 'moving', 'charging', 'waiting_uav'
        self.speed: float = 2.0                    # 移动速度（栅格/秒）

        # 内部状态
        self._move_timer: float = 0.0             # 移动计时器

    def assign_task(self, task: 'Task'):
        """分配任务给AGV"""
        self.current_task = task
        self.status = 'assigned'
        task.assigned_agv = self.agv_id
        task.status = 'assigned'

    def start_moving_to_pickup(self, warehouse: 'WarehouseGrid'):
        """开始移动到取货站"""
        if not self.current_task:
            return

        print(f"AGV {self.agv_id}: 开始执行任务 {self.current_task.task_id}")

        # 计算到取货站的路径
        pickup_pos = self.current_task.pickup_station
        self.path = self.calculate_path_to(pickup_pos, warehouse)

        if not self.path:
            print(f"AGV {self.agv_id}: 无法计算到取货站的路径")
            return

        # 设置状态为移动中
        self.status = 'moving'
        self.path_index = 0
        self.current_task.status = 'in_progress'

        print(f"AGV {self.agv_id}: 路径规划完成，目标: {pickup_pos}, 路径长度: {len(self.path)}")

    def start_task_execution(self, warehouse: 'WarehouseGrid'):
        """开始执行任务"""
        if not self.current_task:
            return

        print(f"AGV {self.agv_id}: 开始执行任务 {self.current_task.task_id}")

        # 计算到取货站的路径
        pickup_pos = self.current_task.pickup_station
        self.path = self.calculate_path_to(pickup_pos, warehouse)

        if not self.path:
            print(f"AGV {self.agv_id}: 无法计算到取货站的路径")
            return

        # 设置状态为移动中
        self.status = 'moving'
        self.path_index = 0
        self.current_task.status = 'in_progress'

        print(f"AGV {self.agv_id}: 路径规划完成，目标: {pickup_pos}, 路径长度: {len(self.path)}")

    def arrive_at_station(self, warehouse: 'WarehouseGrid'):
        """到达工作站处理逻辑"""
        if not self.current_task:
            self.status = 'idle'
            return

        current_pos = self.current_grid

        if current_pos == self.current_task.pickup_station:
            # 到达取货站
            print(f"AGV {self.agv_id}: 到达取货站 {current_pos}")
            self.handle_pickup_station()
        elif current_pos == self.current_task.delivery_station:
            # 到达送货站
            print(f"AGV {self.agv_id}: 到达送货站 {current_pos}")
            self.handle_delivery_station()
        else:
            # 未知位置
            print(f"AGV {self.agv_id}: 到达未知位置 {current_pos}")
            self.status = 'idle'

    def handle_pickup_station(self):
        """处理取货站逻辑"""
        if not self.current_task:
            return

        # 部署UAV去收集货物
        remaining_items = self.current_task.get_remaining_items()
        if remaining_items:
            print(f"AGV {self.agv_id}: 部署UAV收集货物 {remaining_items}")
            self.deploy_uav(remaining_items)
        else:
            # 没有剩余货物，直接去送货站
            print(f"AGV {self.agv_id}: 所有货物已收集，准备去送货站")
            # 这里需要重新规划路径到送货站
            self.status = 'idle'  # 暂时设为idle，后续需要重新规划

    def handle_delivery_station(self):
        """处理送货站逻辑"""
        if not self.current_task:
            return

        # 确保任务进度已更新
        if self.current_task.progress < 1.0:
            print(f"AGV {self.agv_id}: 警告：任务进度为 {self.current_task.progress:.2f}，未达到100%")
            # 如果UAV已返回，再次更新进度
            if self.uav and self.uav.collected_items:
                self.current_task.update_progress(self.uav.collected_items)
                print(f"AGV {self.agv_id}: 重新更新任务进度为: {self.current_task.progress}")

        # 检查任务是否真的完成
        if self.current_task.progress >= 1.0 or self.current_task.is_completed():
            print(f"AGV {self.agv_id}: 任务完成！进度: {self.current_task.progress:.2%}")
            self.current_task.status = 'completed'
            self.status = 'idle'
            self.current_task = None
        else:
            print(f"AGV {self.agv_id}: 任务未完成，进度: {self.current_task.progress:.2%}")
            # 任务未完成，保持当前状态

    def move_to_next_grid(self, warehouse: 'WarehouseGrid') -> bool:
        """移动到下一个栅格，返回是否到达目标"""
        if not self.path or self.path_index >= len(self.path):
            self.status = 'idle'
            return True

        # 检查当前栅格是否可以释放
        warehouse.set_grid_free(self.current_grid[0], self.current_grid[1])

        # 获取下一个位置
        next_grid = self.path[self.path_index]

        # 检查目标位置是否可达
        if not warehouse.is_traversable_agv(next_grid[0], next_grid[1]):
            print(f"AGV {self.agv_id}: 路径被阻塞，无法移动到 {next_grid}")
            return False

        # 移动到新位置
        self.current_grid = next_grid
        self.path_index += 1

        # 如果携带UAV且UAV处于着陆状态，同步UAV位置
        if self.carrying_uav and self.uav and self.uav.status == 'landed':
            self.uav.current_grid = (next_grid[0], next_grid[1], 0)

        # 占用新位置
        warehouse.set_grid_occupied(self.current_grid[0], self.current_grid[1], self.agv_id)

        # 检查是否到达终点
        if self.path_index >= len(self.path):
            self.arrive_at_station(warehouse)
            return True

        return False

    def calculate_path_to(self, target_grid: Tuple[int, int], warehouse: 'WarehouseGrid') -> List[Tuple[int, int]]:
        """计算到目标栅格的路径"""
        # 简单的A*路径规划（这里先用简化版本，后续可以用PathPlanner类）
        from ..planning.path_planner import PathPlanner
        planner = PathPlanner()
        return planner.plan_agv_path(self.current_grid, target_grid, warehouse)

    def deploy_uav(self, task_items: Dict[int, int]):
        """部署无人机执行货物收集任务"""
        if not self.carrying_uav or not self.uav:
            print(f"AGV {self.agv_id}: 没有携带无人机")
            return

        print(f"AGV {self.agv_id}: 部署无人机执行任务 {task_items}")
        self.status = 'waiting_uav'

        # 先让无人机从AGV起飞
        self.uav.takeoff_from_agv(self.current_grid)

        # 然后让无人机开始执行任务
        self.uav.execute_mission(task_items, self.current_grid)

    def wait_for_uav_return(self, warehouse: 'WarehouseGrid' = None):
        """等待无人机返回"""
        if not self.uav:
            return

        print(f"AGV {self.agv_id}: 检查UAV状态: {self.uav.status}")

        # 检查无人机是否返回
        if self.uav.status == 'returned':
            self.carrying_uav = True
            self.uav.status = 'landed'  # 重置UAV状态
            self.status = 'idle'
            print(f"AGV {self.agv_id}: 无人机已返回，收集的货物: {self.uav.collected_items}")

            # 任务完成：AGV现在需要去送货站
            if self.current_task:
                print(f"AGV {self.agv_id}: 更新任务进度，收集的货物: {self.uav.collected_items}")
                print(f"AGV {self.agv_id}: 任务需求: {self.current_task.order_items}")
                self.current_task.update_progress(self.uav.collected_items)
                print(f"AGV {self.agv_id}: 任务进度更新为: {self.current_task.progress:.2%}")
                print(f"AGV {self.agv_id}: 任务状态: {self.current_task.status}")
                if warehouse:
                    self.proceed_to_delivery_station(warehouse)
                else:
                    print(f"AGV {self.agv_id}: 警告：无法前往送货站，缺少warehouse参数")

    def proceed_to_delivery_station(self, warehouse: 'WarehouseGrid'):
        """前往送货站"""
        if not self.current_task:
            return

        print(f"AGV {self.agv_id}: 前往送货站 {self.current_task.delivery_station}")

        # 计算到送货站的路径
        delivery_pos = self.current_task.delivery_station
        start_pos = self.current_grid
        
        # 使用PathPlanner进行路径规划
        self.path = self.calculate_path_to(delivery_pos, warehouse)

        if not self.path:
            print(f"AGV {self.agv_id}: 无法计算到送货站的路径，使用简化路径")
            # 如果路径规划失败，使用简化的直线路径作为备选
            self.path = self.calculate_simple_path_to_delivery(start_pos, delivery_pos)
            if not self.path:
                print(f"AGV {self.agv_id}: 无法计算到送货站的路径")
                return

        # 设置状态为移动中
        self.status = 'moving'
        self.path_index = 0

        print(f"AGV {self.agv_id}: 送货路径规划完成，目标: {delivery_pos}, 路径长度: {len(self.path)}")

    def calculate_simple_path_to_delivery(self, start: Tuple[int, int], end: Tuple[int, int]) -> List[Tuple[int, int]]:
        """计算简单的送货路径（直线路径）"""
        path = [start]

        # 计算方向
        dx = end[0] - start[0]
        dy = end[1] - start[1]

        # 简单的直线移动
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            return [start, end]

        for i in range(1, steps + 1):
            x = start[0] + int(dx * i / steps)
            y = start[1] + int(dy * i / steps)
            path.append((x, y))

        return path

    def carry_uav(self, uav: 'UnmannedAerialVehicle'):
        """携带无人机"""
        self.uav = uav
        self.carrying_uav = True
        uav.carrier_agv_id = self.agv_id
        # 设置UAV初始位置与AGV相同
        uav.current_grid = (self.current_grid[0], self.current_grid[1], 0)

    def charge_battery(self):
        """充电行为"""
        if self.status != 'charging':
            return

        # 简单的充电逻辑
        charge_rate = 10.0  # 每秒充电10%
        self.battery_level = min(self.max_battery, self.battery_level + charge_rate)

        if self.battery_level >= self.max_battery:
            self.status = 'idle'
            print(f"AGV {self.agv_id}: 充电完成")

    def update(self, warehouse: 'WarehouseGrid', delta_time: float = 1.0):
        """更新AGV状态"""
        # print(f"AGV {self.agv_id}: update called, status={self.status}")  # 调试用

        if self.status == 'moving':
            self._move_timer += delta_time
            if self._move_timer >= 1.0 / self.speed:  # 根据速度决定是否移动
                self.move_to_next_grid(warehouse)
                self._move_timer = 0.0

        elif self.status == 'charging':
            self.charge_battery()

        elif self.status == 'waiting_uav':
            self.wait_for_uav_return(warehouse)

        # 消耗电量
        if self.status == 'moving':
            self.battery_level -= 0.1  # 移动时每秒消耗0.1%电量

    def get_distance_to(self, target: Tuple[int, int]) -> float:
        """计算到目标点的距离"""
        dx = self.current_grid[0] - target[0]
        dy = self.current_grid[1] - target[1]
        return (dx**2 + dy**2)**0.5

    def __repr__(self) -> str:
        return f"AGV(id={self.agv_id}, pos={self.current_grid}, status={self.status}, battery={self.battery_level:.1f}%)"
