# CAMPrints v2：实验与系统展示手册

数据清理更新：服务器严格解码发现 `Eurecom_179_picFG_034.JPG` 截断，且哈希与旧协议一致。`prepare` 新增可重复的 `--exclude 文件名`，在划分前排除并将文件名、SHA256、排除原因写入新协议。使用 `--exclude Eurecom_179_picFG_034.JPG --out runs/protocol_v2_clean.json`，再以 `check_images --protocol runs/protocol_v2_clean.json` 验证。所有后续推理显式指定新协议并使用新输出目录；完整命令见根目录 `后续.txt` 开头。旧协议、旧结果和原图保留；默认的 server_standard.sh 尚指向旧协议，不用于本次清理后的实验。评分算法版本不变，协议 ID 会变化，禁止混合旧新结果。

版本：v2.0.0（2026-11-17）。新增独立实验入口，旧训练/评估代码和 Evaluation_Results 不覆盖。初版说明及 Notebook 备份在 change_history/2026-11-17_v2/before；本次变更清单见同目录 CHANGELOG.md。后续改动也应先备份被改文件，再更新本手册和变更清单。

## 1. 哪些问题需要解决

| 原问题 | 本次措施 | 边界 |
|---|---|---|
| 分数与图片无法对应 | 每条记录保存 sample_id、文件名、设备、参考组、场景、处理参数、随机种子 | 旧 pkl 无法追溯；新实验重新推理 |
| 标签/分数方向不一致 | 全部新记录 same=1；CAMPrints 取负平方距离，MWDCNN 保持 PCE/5 | 原始距离单独保存；不是概率 |
| 参考图片与查询重叠 | prepare 把每台设备分成 reference/calibration/test，文件哈希去重 | 预训练权重用过哪些图无法从现有仓库证明，不能宣传训练外测试 |
| 测试集上挑阈值 | 独立 calibration 选阈值；fusion 的拟合与阈值再分两组查询图 | 未做外部验证，不保证部署误报率恰为目标值 |
| 只有同源图被编辑 | 默认 all，两类查询均编辑；保留 same-only 对照 | 新协议与历史协议不能直接合并 |
| 随机过程不可重放 | 每场景/查询固定种子，记录实际坐标、参数、模型哈希和版本 | GPU 平台差异可能仍产生浮点误差；记录环境 |
| 不清楚图是否来自本次结果 | 新分析显式 --run；历史 Notebook 改为本地已有场景 | Expected_Results 单独保留，不混入结果 |
| 只展示成功案例 | 导出 TP/TN/FP/FN，自动补生成选中的错误案例图 | 没有某类错误时说明数量为0，不伪造 |
| Linux 路径问题 | 新协议使用数据集文件名，运行时指定 --dataset | 允许搬迁服务器；Dataset 文件名须保持 |
| 内存/中断 | 参考特征和噪声磁盘缓存；逐样本原子写入；--resume 校验设置 | 不要两个进程同时写同一 run 或 cache |

原代码 read_img 实际返回 BGR，uint2tensor3 不再除255。新模型接口保持 BGR/0–1 输入；前端 PIL 显示 RGB，残差显示再换回 RGB。新处理器采用明确参数的 PIL/OpenCV 变换，不声称与旧随机处理逐像素等价。base_0 无编辑是检查输入一致性的锚点。

## 2. 评估优先级

P0：smoke 连通检查；标准13场景（原12类别 + 7→6→8→5未见操作组合），新协议、两类都编辑。

P1：JPEG 95/80/60/40/20，裁剪边长比例 .9/.75/.5/.35，旋转 -10/-5/5/10/20°；两操作和三操作组合；1/2/3 的6种顺序。这些最能说明鲁棒性退化和几何处理优势。

P2：更强噪声、模糊、中值滤波，缩放重采样、左右翻转、灰度、锐化、gamma、水印、局部遮挡、二次 JPEG、分享/截图处理模拟。注意 simulation 只模拟处理链，不能当成 Instagram/微信/真实屏幕截图实测。

P3：参考图片数 1/3/5/10/15；随机种子 42/43/44；same-only 对照；真实平台上传下载样本和真正未见相机的数据需另外收集。输入统一512中心区域，本版本强度实验都作用于此区域，不代表任意整图/任意分辨率。

catalog() 给出全部场景；运行 python -c "from experiments.scenarios import catalog; print('\n'.join(catalog()))" 查看。建议先标准，再重点强度，最后全扩展，避免一开始耗费大量GPU时间。

## 3. 三个微创新候选（未证明有效，也不声称首次提出）

### M1 参考图质量与一致性加权

原方法对参考特征简单平均。新方法根据非饱和像素比例、纹理强度和参考特征离群程度，对参考特征加权：quality = usable/(1+10*texture)，再乘 1/(1+(distance_to_median/median_distance)^2)。这是无需重训的启发式方案，不是学得的纯 PRNU 质量估计器。完全不使用待测标签或待测特征来挑参考。

消融：camprints 对 quality_weighted。关注低质量参考图、参考数量和错误匹配。风险：纹理不一定代表坏质量，可能降性能。常数固定，任何调参必须另划验证集并记录。

### M2 多区域稳健匹配

每个中心512区域取5个384区域并缩放512，分别编码。参考按区域求平均；待测每区域找最近参考区域，最后取距离中位数。预期减轻局部损坏和裁剪影响。不是篡改定位，也不能承诺大幅几何变换不变性。

消融：camprints 对 multiview。重点比较裁剪、遮挡、水印、几何变换，报告额外推理开销。风险：min匹配可能增加异源假匹配，区域缩放可能破坏指纹。评估必须两类都处理。默认启用；--no-multiview 关闭以节省时间。

### M3 学习式双分数融合

将 CAMPrints 的负距离与 MWDCNN 的 signed_log1p(PCE/5) 输入标准化线性逻辑回归，利用两种方法在几何与非几何场景的互补性。只用校准图像中的一半拟合，另一半选融合阈值；测试集不参与。输出 decision score，不声称校准置信度。

消融：camprints、mwdcnn、fusion；关注几何场景收益是否保持、JPEG/调色劣势能否改善。无需重训大网络，但校准分布变化可能导致失效。

五个方法在同一批查询/变换上评估。compare 提供相对于 camprints 的成对设备聚类 bootstrap ΔAUC 区间。若区间跨0或低误报率检出率下降，应如实报告。这里的创新是项目改进候选；论文级新颖性仍需系统查新，本次未确认独创性。

## 4. 服务器环境

本机不再下载或安装依赖。只在实验室服务器激活已复现成功的环境后执行下面的安装命令；不要无故重装 PyTorch/CUDA。若默认镜像不可用，可将 pip 命令附加 --index-url https://pypi.org/simple。

```bash
python -m pip install pytorch-wavelets PyWavelets
python -m pip install -r demo/requirements.txt
python -m experiments.preflight --load-model
python -m unittest experiments.test_core experiments.test_analysis -v
```

预检只检查、不自动安装。先完成本节 smoke 验收，再可用 `bash experiments/server_standard.sh` 顺序运行主实验、分析和案例导出。该脚本不会下载依赖。全扩展为66场景，当前协议373,560次比对；标准13场景73,580次。真实耗时请以smoke计时估算，勿套用旧版耗时。

在项目根目录执行。优先使用你已成功复现的环境，保留原仓库指定的 PyTorch/torchvision 兼容组合。演示依赖另装：

~~~bash
pip install -r CAMPrints/requirements.txt
pip install -r demo/requirements.txt
python -m unittest experiments.test_core -v
~~~

模型文件必须存在：CAMPrints/camprints_sys/saved_models/{encoder_final.pth,denoiser_final.pth,model_sigma200.pth}。新工具自动 map_location，不要求在 camprints_sys 目录运行。batch-size 默认2，只控制图像编码微批；多区域会增加耗时。显存不足改 --batch-size 1。

### A. 生成/检查协议

~~~bash
python -m experiments.prepare --refs 15 --seed 20261117 --out runs/protocol_v2.json
python -m experiments.run --out runs/check --scenarios extended --dry-run
~~~

如果本机生成的 runs/protocol_v2.json 已随项目上传，不要重复生成同名文件，直接 dry-run。协议内容绑定图片哈希；dataset_hint 是记录，不参与路径读取。可显式 --dataset /data/Dataset。默认严格使用 Evaluation/overall.csv 中出现的设备ID；按文件名 Eurecom_<设备ID>_... 识别。

### B. 连通性检查（不是正式性能结果）

~~~bash
python -m experiments.run --out runs/smoke --scenarios smoke --limit 40 --refs 3 --save-examples 1 --batch-size 1
python -m experiments.analyze --run runs/smoke --bootstrap 20
~~~

--limit 每个 split 分别限制条数，会偏向前面的设备，仅检查流程，不用于论文结论。过小 limit 可能不足以将校准图分成融合拟合/阈值两半；增加至40或以上。

### C. 主实验

~~~bash
python -m experiments.run --out runs/standard_s42 --scenarios standard --refs 10 --seed 42 --save-examples 4
python -m experiments.analyze --run runs/standard_s42 --target-fpr 0.01 --bootstrap 200
python -m experiments.export_cases --run runs/standard_s42 --per-type 3
python -m experiments.compare --runs runs/standard_s42 --out runs/comparison --bootstrap 500
~~~

如果中断，原命令末尾加 --resume。已有结果不覆盖；设置/模型/环境签名不一致将拒绝续跑。export_cases 也要使用与评估相同的设备/环境；重放分数不一致会报错而不是静默更改旧结果。

### D. 全扩展、重复和参考数量

~~~bash
python -m experiments.run --out runs/extended_s42 --scenarios extended --refs 10 --seed 42 --save-examples 2
python -m experiments.analyze --run runs/extended_s42
# Linux bash：多种子，逐个运行，不同时争用同一GPU/cache
for seed in 43 44; do
  python -m experiments.run --out runs/standard_s$seed --scenarios standard --refs 10 --seed $seed --save-examples 2
  python -m experiments.analyze --run runs/standard_s$seed
 done
python -m experiments.compare --runs runs/standard_s42 runs/standard_s43 runs/standard_s44 --out runs/repeats
# 参考数量对照，使用相同协议、查询、编辑种子
for n in 1 3 5 15; do
  python -m experiments.run --out runs/refs_$n --scenarios base_0,crop_0.5,combo_1_2_3_4 --refs $n --seed 42 --save-examples 1
  python -m experiments.analyze --run runs/refs_$n
 done
~~~

重复种子改变随机处理参数，不改变数据划分；固定JPEG等确定性操作在重复之间没有变化，不应把重复值描述成独立数据集。prepare 的新 seed 才改变协议，必须使用不同输出文件。

### E. 历史任务列表对照

~~~bash
python -m experiments.run --source legacy --attack-policy same-only --scenarios standard --refs 10 --out runs/legacy_tracked --save-examples 3
~~~

这会使用原 CSV 并保存逐图映射，但新显式变换参数与原随机版本不同，不是逐分数复现。legacy 没有独立校准/测试，因此 analyze 会主动拒绝。历史统计继续用根目录 build_results_showcase.py，不与新协议指标混合。

### F. 启动展示

~~~bash
streamlit run demo/app.py --server.address 127.0.0.1 --server.port 8501
# 在你的个人电脑另开终端，把服务器端口转到本机
ssh -L 8501:127.0.0.1:8501 用户名@服务器地址
~~~

浏览器打开 localhost:8501。侧栏填 runs/standard_s42。先“相机参考图库”导入协议参考图，或上传同相机图片；再进入单图、编辑、批量页面。首次模型加载和建库较慢，后续缓存复用。任意上传的参考图数量或模型签名不匹配校准文件时，只显示分数，不冒用阈值。数量一致也不代表新相机/新平台已验证，页面会提醒分布外情况。

## 5. 输出文件和展示对应

- manifest.json：配置、协议、命令、权重哈希、环境、模型加载耗时。
- <scene>/records/<sample_id>.json：图片身份、参考列表、正类、实际变换、方法分数、分段耗时。
- <scene>/features/<sample_id>.npz：query、mean reference、weighted reference 的1024维特征；每样本都保存。
- <scene>/artifacts/<sample_id>/：原图区域、处理图、去噪图、残差增强图、原始残差与参考特征。默认每split/类别选 save-examples 个；完整图较占空间，谨慎 --save-all-artifacts。
- calibration.json：阈值、融合参数、运行签名。修改后必须重新记录版本。
- metrics.json/csv：固定阈值的准确率/精确率/召回/F1/误报率、AUC/AP、ROC、设备聚类置信区间。
- test_predictions.json/csv：逐图 TP/TN/FP/FN 与路径，可筛选和导出。
- compare：all_runs.csv、repeat_summary.json、paired_ablation.json。

总体 AUC 为 ALL_POOLED（拼接分数后计算）；它不同于各场景 AUC 简单平均。截图模拟和训练外设备不得冒充真实外部验证。时间是当前整个推理流程耗时，默认含多区域方法，不能直接写成原方法单独的耗时；--no-multiview 配置可以另跑效率对照。

## 6. 展示覆盖与尚需数据

已实现七个页面入口：总览、参考注册、真实单图推理、编辑与参数调整、批量相机Top-K/矩阵、ROC/分数分布/阈值/耗时/PCA、案例报告JSON/批量CSV导出。

尚需实验产生内容：新协议性能图、失败案例、三微创新收益、参考数量趋势、处理强度趋势。compare 会导出可比数据；不能预填收益。

完整互联网反向搜图、真实社交平台上传下载、手机相机采集、训练阶段消融/重训并未包含在本版本中。批量页面实现的是已上传图片在参考相机库的来源比对，不是已接入全网搜索。真实外部验证需要你提供/采集数据并建立相应标签。

## 7. 后续每次修改的留档规则

1. 新建 change_history/<日期>_<版本>/before，复制所有即将修改的代码/说明/配置。
2. 修改后更新 experiments/README.md、展示分析/结果解读与展示方案.md 的状态，并写 CHANGELOG.md，列出原因、影响、命令、验证结果。
3. 更新 common.VERSION；若影响预处理、评分或缓存键，版本必须变化，禁止旧缓存混用。
4. 新实验使用新 --out，保留 manifest 与校准文件；原始 Evaluation_Results 永久保留。
5. after_snapshot 可保存本版本代码和文档；权重/数据集不重复复制，使用 SHA256 标识。
