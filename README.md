# AGV-UAV协同路径规划仿真平台

基于栅格地图的AGV（自动导引车）-UAV（无人机）协同路径规划仿真系统。

## 功能特性

- **栅格地图建模**：支持复杂仓库环境的栅格化表示
- **多智能体协同**：AGV与无人机协同完成物流任务
- **路径规划**：集成A*算法的智能路径规划
- **实时仿真**：完整的仿真引擎，支持性能指标收集
- **任务调度**：灵活的任务分配和执行系统

## 项目结构

```
agv_uav_simulation/
├── core/                    # 核心数据结构
│   ├── __init__.py
│   ├── warehouse_grid.py    # 仓库栅格地图
│   ├── grid_cell.py         # 栅格单元
│   ├── shelf.py             # 货架
│   ├── agv.py               # AGV类
│   ├── unmanned_aerial_vehicle.py  # 无人机类
│   ├── task.py              # 任务类
│   ├── mission_plan.py      # 任务规划
│   ├── uav_mission.py       # 无人机任务
│   └── collection_point.py  # 收集点
├── planning/                # 路径规划模块
│   ├── __init__.py
│   └── path_planner.py      # 路径规划器
├── simulation/              # 仿真模块
│   ├── __init__.py
│   ├── simulation_engine.py # 仿真引擎
│   └── metrics_collector.py # 指标收集器
├── config/                  # 配置文件
│   ├── __init__.py
│   ├── warehouse_config.json    # 仓库配置
│   └── simulation_config.json   # 仿真配置
└── utils/                   # 工具函数
    └── __init__.py
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 运行仿真

### 方法1：使用运行脚本
```bash
python run_simulation.py
```

### 方法2：直接运行主程序
```bash
python main.py
```

## 配置说明

### 仓库配置 (warehouse_config.json)
- `dimensions`: 仓库尺寸和栅格大小
- `charging_stations`: 充电站位置
- `work_stations`: 工作站位置
- `no_fly_zones`: 禁飞区位置
- `shelves`: 货架配置，包括位置和库存

### 仿真配置 (simulation_config.json)
- `simulation`: 仿真参数（最大步数、时间步长等）
- `agvs`: AGV初始配置
- `uavs`: 无人机配置
- `tasks`: 任务定义

## 输出结果

仿真完成后会生成以下输出：
- 控制台输出：仿真统计信息
- `simulation_results.json`：详细的性能指标和历史数据

## 核心算法

### 路径规划
- **AGV路径规划**：A*算法，考虑障碍物和通行代价
- **无人机路径规划**：三维空间路径规划，支持高度层级
- **协同规划**：AGV-UAV协同任务分配和路径优化

### 任务调度
- **货物收集优化**：旅行商问题变种，优化收集序列
- **载重约束**：考虑无人机载重限制
- **时间协同**：AGV移动与无人机飞行的协同优化

## 扩展开发

### 添加新的路径规划算法
在 `planning/path_planner.py` 中实现新的规划方法。

### 添加新的指标
在 `simulation/metrics_collector.py` 中添加新的性能指标。

### 自定义仿真场景
修改 `config/` 目录下的配置文件。

## 性能指标

系统收集以下性能指标：
- 任务完成率和时间
- AGV和无人机利用率
- 总能耗和行驶距离
- 系统吞吐量

## 许可证

本项目仅用于学术研究和教学目的。

## 作者

毕设项目 - 基于栅格地图的AGV-无人机协同路径规划仿真平台
