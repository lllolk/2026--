import json
from pathlib import Path
p=Path('README.md');s=p.read_text(encoding='utf-8');s+='\n\n## v2 experiments and interactive demonstration (2026-11-17)\n\nSee [experiments/README.md](experiments/README.md) for tracked evaluation, independent calibration, three ablation candidates, server commands and seven-page demo. Original results remain unchanged. Version snapshots are in change_history/2026-11-17_v2.\n';p.write_text(s,encoding='utf-8')
p=Path('展示分析/结果解读与展示方案.md');s=p.read_text(encoding='utf-8');s+='\n\n## 2026-11-17 v2 状态更新\n\n以上“需要开发”的七页展示和追踪推理入口现已加入代码，但新协议实验数据仍需服务器运行。请优先按 experiments/README.md 操作；旧说明保留作为历史设计记录。原12场景pkl不可恢复样本映射，新版需重新推理。三微创新是待验证候选。修改前文件在 change_history/2026-11-17_v2/before。\n';p.write_text(s,encoding='utf-8')
p=Path('Plot_Results.ipynb');nb=json.loads(p.read_text(encoding='utf-8'))
for c in nb['cells']:
    if c['cell_type']!='code':continue
    src=''.join(c['source'])
    if 'def save_fig' in src:
        start=src.index('def save_fig')
        src=src[:start]+'def save_fig(fig, file_name, fmt=None, dpi=300, tight=True):\n    fig.savefig(file_name, format=fmt, dpi=dpi, bbox_inches="tight" if tight else None)\n'
    if 'def load_data' in src:
        src='''def load_data(method, mode='all'):
    from pathlib import Path
    if method not in ['CAMPrints', 'MWDCNN']:
        raise ValueError('This notebook shows local Evaluation_Results only')
    root = Path('./Evaluation_Results')
    groups = {'value':['1','3','7','8','9','10'], 'location':['2','4','5','6'], 'both':['1_2_3_4','7_6_8_5']}
    allowed = set(groups[mode]) if mode != 'all' else None
    folders = [d for d in root.glob('overall_adv_*') if allowed is None or d.name.split('_adv_')[1] in allowed]
    folders = sorted(folders, key=lambda d: (len(d.name.split('_adv_')[1].split('_')), d.name))
    if not folders: raise ValueError('No matching local result folders')
    y_preds, y_trues = [], []
    for folder in folders:
        prefix = '' if method == 'CAMPrints' else 'baseline_'
        with (folder/(prefix+'y_pred.pkl')).open('rb') as f: scores = np.asarray(pickle.load(f))
        with (folder/(prefix+'y_true.pkl')).open('rb') as f: labels = np.asarray(pickle.load(f))
        if method == 'CAMPrints': labels, scores = 1-labels, -scores
        y_preds.extend(scores.tolist()); y_trues.extend(labels.tolist())
    print(method, 'local scenes:', [d.name for d in folders], 'positive=same camera')
    return y_preds, y_trues
'''
    src=src.replace('for method in ["CAMPrints", "DRUNET", "Wiener", "MWDCNN"]:', 'for method in ["CAMPrints", "MWDCNN"]:')
    src=src.replace('./overall_roc.pdf','./local_overall_roc_v2.pdf')
    c['source']=src.splitlines(keepends=True);c['outputs']=[];c['execution_count']=None
nb['cells'].insert(0,{'cell_type':'markdown','metadata':{},'source':['v2: 本 Notebook 只读取本地 Evaluation_Results，统一正类为同源，并自动选择实际存在的场景（含原始图）。输出 local_overall_roc_v2.pdf；历史 overall_roc.pdf 保留。新协议使用 experiments.analyze。']})
p.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf-8')
