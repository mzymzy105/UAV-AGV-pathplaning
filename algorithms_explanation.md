# AGV-UAV协同路径规划算法说明

## 概述

本系统实现了基于栅格地图的AGV（自动导引车）-UAV（无人机）协同路径规划仿真平台。系统采用多智能体协同策略，实现AGV地基运输与UAV空中收集的有机结合。

## AGV路径规划算法

### A*搜索算法

AGV采用经典的A*（A-Star）搜索算法进行路径规划，这是目前最常用且有效的栅格地图路径规划算法之一。

#### 算法原理

A*算法是一种启发式搜索算法，通过结合实际代价和启发式估计来找到最优路径。

**核心公式**：
```
f(n) = g(n) + h(n)
```

其中：
- `f(n)`：节点n的综合优先级
- `g(n)`：从起点到节点n的实际代价
- `h(n)`：从节点n到目标点的启发式估计代价

#### 实现细节

```python
def _a_star_search(self, start, goal, warehouse, vehicle_type):
    # 使用优先队列管理待探索节点
    frontier = []
    heapq.heappush(frontier, (0, start))

    # came_from记录路径
    came_from = {start: None}
    cost_so_far = {start: 0}

    while frontier:
        current_cost, current = heapq.heappop(frontier)

        if current == goal:
            break

        # 探索邻居节点
        for neighbor in warehouse.get_neighbor_grids(current[0], current[1]):
            # 检查可通行性
            traversable = warehouse.is_traversable_agv(neighbor[0], neighbor[1])

            if not traversable:
                continue

            # 计算新代价
            new_cost = cost_so_far[current] + warehouse.get_grid_cost(neighbor[0], neighbor[1], 'agv')

            if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                cost_so_far[neighbor] = new_cost
                priority = new_cost + self._heuristic(neighbor, goal)
                heapq.heappush(frontier, (priority, neighbor))
                came_from[neighbor] = current
```

#### 启发式函数

采用**曼哈顿距离**作为启发式函数：

```python
def _heuristic(self, a, b):
    """启发式函数：曼哈顿距离"""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
```

曼哈顿距离适用于栅格地图，能够提供较好的启发式估计，且计算效率高。

#### 代价函数

系统考虑了不同的栅格类型代价：
- 普通区域：基础代价1.0
- 充电站/工作站：略高代价（考虑通行便利性）
- 货架区域：AGV不可通行
- 禁飞区：UAV不可通行

## UAV路径规划算法

### 简化直接路径规划

UAV采用简化的直接路径规划策略，主要考虑以下特点：

1. **三维空间飞行**：支持高度层级飞行
2. **点对点直线飞行**：直接连接关键路径点
3. **AGV协同约束**：起点和终点必须在AGV位置

#### 飞行路径生成逻辑

```python
def execute_mission(self, task_items, agv_position):
    # 创建飞行路径：从当前位置起飞到巡航高度 -> 访问货架 -> 返回
    self.flight_path = []

    # 起飞到巡航高度（3米）
    cruise_altitude = (self.current_grid[0], self.current_grid[1], 3)
    self.flight_path.append(cruise_altitude)

    # 访问需要货物的货架
    for item_id, quantity in task_items.items():
        if item_id in shelf_positions:
            shelf_pos = shelf_positions[item_id]
            self.flight_path.append(shelf_pos)

    # 返回AGV位置着陆
    return_pos = (agv_position[0], agv_position[1], 0)
    self.flight_path.append(return_pos)
```

#### 高度策略

- **起飞高度**：3米巡航高度
- **货架高度**：2米（货架操作高度）
- **着陆高度**：0米（地面高度）

### 货物收集优化

#### 旅行商问题变种

系统实现了旅行商问题（TSP）的简化版本，用于优化无人机收集货物的顺序。

```python
def optimize_collection_sequence(self, items, start_point, warehouse):
    """优化货物收集序列（旅行商问题变种）"""

    collection_points = []

    # 为每个货物找到合适的货架
    for item_id, quantity in items.items():
        shelves = warehouse.get_all_shelves_with_item(item_id)

        if not shelves:
            continue

        # 选择最近的货架（贪心策略）
        nearest_shelf = min(shelves,
                          key=lambda s: self._manhattan_distance(start_point, s.location))

        # 创建收集点
        approach_point = nearest_shelf.get_uav_approach_point(1)
        point = CollectionPoint(
            shelf_id=nearest_shelf.shelf_id,
            item_id=item_id,
            quantity=quantity,
            approach_point=approach_point
        )
        collection_points.append(point)

    return collection_points
```

## 协同任务规划算法

### AGV-UAV协同策略

系统采用以下协同策略：

1. **任务分配**：AGV负责主运输任务，UAV负责辅助收集
2. **位置同步**：UAV始终在AGV上起飞和降落
3. **等待机制**：AGV等待UAV完成收集后再继续运输

#### 任务执行流程

```
1. AGV到达取货站
2. 检查是否有UAV可收集的货物
3. 部署UAV进行收集（AGV等待）
4. UAV完成收集后返回AGV
5. AGV继续前往送货站
```

### 性能优化考虑

#### 时间协同
- UAV收集时间通常远小于AGV移动时间
- AGV等待时间相对较短

#### 载重约束
- UAV载重限制：5.0kg
- AGV负责最终运输所有货物

#### 安全约束
- UAV禁飞区限制
- 高度层级分离（AGV地面，UAV空中）

## 算法复杂度分析

### A*算法复杂度
- **时间复杂度**：O(b^d)，其中b是分支因子，d是搜索深度
- **空间复杂度**：O(V)，V是探索的节点数
- **最优性**：在可采纳的启发式函数下保证最优路径

### UAV路径规划复杂度
- **时间复杂度**：O(n)，n为货架数量
- **空间复杂度**：O(n)
- **特点**：简单高效，适合小规模问题

## 扩展性考虑

### 未来优化方向

1. **多UAV协同**：支持多个UAV同时工作
2. **动态路径重规划**：处理实时障碍物
3. **高级启发式**：使用更精确的距离估计
4. **机器学习优化**：使用强化学习优化路径选择
5. **多目标优化**：同时优化时间、能量、距离等指标

### 配置参数

系统支持通过配置文件调整关键参数：

```json
{
  "simulation": {
    "max_steps": 4000,
    "time_step": 1.0
  },
  "agvs": [...],
  "uavs": [...],
  "warehouse": {
    "config_file": "warehouse_config.json"
  }
}
```

## 总结

当前系统实现了AGV-UAV协同路径规划的核心算法：

- **AGV**：基于A*算法的二维栅格路径规划
- **UAV**：基于直接路径的三维空间飞行规划
- **协同**：基于位置同步的任务分配策略

算法设计考虑了实用性、效率性和扩展性，为后续优化奠定了基础。
