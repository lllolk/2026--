# v2.0.0 变更记录 — 2026-11-17

## 目标
把科研分数文件升级为可追踪、可重放、可独立校准的实验数据，并补上服务器实验与系统展示代码。

## 保留
原 batch_evaluation.py、训练代码、权重、Dataset、Evaluation_Results、Expected_Results 不覆盖。旧版说明与Notebook在 before 中备份。

## 新增
- experiments/common.py：统一正类、指标、阈值、哈希、加权参考与多区域距离。
- experiments/scenarios.py：显式参数的操作强度、组合/顺序、未见处理场景。
- experiments/prepare.py：去重、参考/校准/测试隔离、可移植manifest。
- experiments/engine.py：按原 BGR 约定加载权重、共享推理、磁盘缓存、中间图和特征。
- experiments/run.py：逐样本原子记录、resume、数据/配置校验、时延与模型版本。
- experiments/analyze.py：独立校准、双分数融合、固定阈值测试、设备bootstrap。
- experiments/compare.py：多运行汇总、成对ΔAUC、重复种子均值标准差。
- experiments/export_cases.py：从真实错误记录重放，保存图片案例。
- experiments/test_core.py：变换重放、阈值、方向、权重、距离、协议隔离测试。
- demo/app.py：七个展示页面和同一推理引擎。
- demo/requirements.txt：展示依赖。
- experiments/README.md：完整服务器运行手册、研究候选、限制、后续备份规范。

## 修改
README.md 加入 v2 入口；展示分析/结果解读与展示方案.md 更新状态；Plot_Results.ipynb 指向真实本地结果、只选存在场景、统一同源正类，避免缺失场景和默认expected误导。

## 方法候选
M1 参考质量/一致性加权，M2 多区域中位最近邻匹配，M3 校准集学习双分数融合。均为无需重训主网络的候选，未宣称有效或原创。

## 运行
详见 experiments/README.md。先 prepare/dry-run，再 smoke，再 standard 和 analyze，最后扩展与展示。

## 验证记录
新增 preflight.py（只检查环境，不下载安装）、test_analysis.py、server_standard.sh。最终审查前快照在 before_final_review；最终代码文档在 after_snapshot。参考缓存改为最多8个相机组的有界缓存；分析页面新增跨场景柱图和参考数量对照曲线。
本地验证结果在 validation.md 更新，服务器正式性能由用户运行后产出；不得用合成测试结果替代实际模型评估。
