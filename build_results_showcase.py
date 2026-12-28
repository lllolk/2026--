# -*- coding: utf-8 -*-
"""Build a local, offline report from trusted evaluation pickle files; no inference."""
from pathlib import Path
import json, pickle, csv
import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '展示分析'
OUT.mkdir(exist_ok=True)
NAMES = ['原始图像','颜色效果','桶形畸变','高斯加噪','裁剪并缩放','旋转＋裁剪缩放','透视＋裁剪缩放','iPhone 风格滤镜','高斯模糊','中值滤波','JPEG 压缩 Q=80']
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei','SimHei','DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
rows, data = [], []
for d in sorted((ROOT/'Evaluation_Results').iterdir(), key=lambda p: tuple(map(int,p.name.split('_adv_')[1].split('_')))):
    def read(name):
        with (d/(name+'.pkl')).open('rb') as f: return np.asarray(pickle.load(f))
    y, s, by, bs = [read(n) for n in ['y_true','y_pred','baseline_y_true','baseline_y_pred']]
    assert len(y)==len(s)==len(by)==len(bs) and np.isfinite(s).all() and np.isfinite(bs).all()
    assert set(np.unique(y))=={0,1} and np.array_equal(1-y,by)
    key=d.name.split('_adv_')[1]
    name=' → '.join(NAMES[int(i)] for i in key.split('_'))
    same=1-y
    fpr,tpr,_=roc_curve(same,-s)
    bf,bt,_=roc_curve(by,bs)
    auc=roc_auc_score(same,-s); bauc=roc_auc_score(by,bs)
    rows.append(dict(scene=key,name=name,n=len(y),same=int(sum(same)),different=int(sum(y)),camprints_auc=auc,mwdcnn_auc=bauc,auc_difference=auc-bauc,tpr_at_fpr_le_001=float(max(tpr[fpr<=.01])),tpr_at_fpr_le_005=float(max(tpr[fpr<=.05]))))
    data.append(dict(key=key,name=name,y=same.astype(int).tolist(),s=s.astype(float).tolist(),b=bs.astype(float).tolist(),roc=list(map(list,zip(fpr.tolist(),tpr.tolist()))),broc=list(map(list,zip(bf.tolist(),bt.tolist())))))
with (OUT/'场景指标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (OUT/'逐条分数.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['scenario','saved_order_index_not_image_id','same_camera_1','camprints_squared_distance_lower_is_same','mwdcnn_pce_div5_higher_is_same'])
    for d in data:
        w.writerows((d['key'],i,y,s,b) for i,(y,s,b) in enumerate(zip(d['y'],d['s'],d['b'])))
(OUT/'指标数据.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
fig,ax=plt.subplots(figsize=(12,6))
x=np.arange(len(rows));ax.bar(x-.2,[r['camprints_auc'] for r in rows],.4,label='CAMPrints',color='#176bcd');ax.bar(x+.2,[r['mwdcnn_auc'] for r in rows],.4,label='MWDCNN',color='#e89943')
ax.set_xticks(x,[r['scene'] for r in rows]);ax.set_ylim(0,1.06);ax.set_ylabel('ROC AUC');ax.set_xlabel('操作编号（组合按从左到右执行）');ax.set_title('本地复现：12 个场景的相机同源区分能力');ax.axhline(.5,color='gray',linestyle='--');ax.legend();fig.tight_layout();fig.savefig(OUT/'各场景AUC.png',dpi=180);plt.close(fig)
fig,axes=plt.subplots(3,4,figsize=(15,10))
for ax,d,r in zip(axes.flat,data,rows):
    ax.plot(*np.array(d['roc']).T,label=f"CAMPrints {r['camprints_auc']:.3f}");ax.plot(*np.array(d['broc']).T,label=f"MWDCNN {r['mwdcnn_auc']:.3f}");ax.plot([0,1],[0,1],'--',color='gray');ax.set_title(d['key']+' '+(d['name'] if len(d['name'])<20 else '四操作组合'));ax.set_xlabel('误报率 FPR');ax.set_ylabel('同源检出率 TPR');ax.legend(fontsize=8)
fig.tight_layout();fig.savefig(OUT/'各场景ROC.png',dpi=160);plt.close(fig)
fig,axes=plt.subplots(3,4,figsize=(15,10))
for ax,d in zip(axes.flat,data):
    y=np.array(d['y']);s=np.array(d['s']);bins=np.linspace(s.min(),s.max(),36)
    ax.hist(s[y==1],bins=bins,alpha=.6,density=True,label='同源');ax.hist(s[y==0],bins=bins,alpha=.5,density=True,label='异源');ax.set_title(d['key']);ax.set_xlabel('CAMPrints 距离（小 → 同源）');ax.legend(fontsize=8)
fig.tight_layout();fig.savefig(OUT/'同源异源分数分布.png',dpi=160);plt.close(fig)
html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CAMPrints 复现结果展示</title><style>
body{margin:0;background:#f1f5fa;color:#18314f;font-family:Microsoft YaHei,system-ui;line-height:1.7}main{max-width:1200px;margin:auto;padding:32px}h1{margin-bottom:8px}section,.card{background:white;border-radius:14px;padding:22px;margin:20px 0;box-shadow:0 4px 20px #17334f08}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.stats div{background:#eaf3ff;padding:16px;border-radius:10px}.stats b{font-size:25px;display:block}select,input{font:inherit;max-width:100%}input[type=range]{width:70%}table{width:100%;border-collapse:collapse}th,td{padding:10px;border-bottom:1px solid #dce4ed;text-align:left}svg,img{width:100%;height:auto}.note{background:#fff3d9;padding:16px;border-radius:8px}small{color:#61748a}.scroll{overflow:auto}@media(max-width:800px){.grid,.stats{grid-template-columns:1fr}main{padding:15px}}
</style><main><h1>CAMPrints · 相机指纹验证</h1><p>本地复现结果可视化｜读取 Evaluation_Results｜离线统计回放，无需重新运行模型</p>
<div class="stats"><div><b>12</b>评估场景</div><div><b>3,360</b>每场景比对任务</div><div><b>36</b>CSV 涉及设备</div><div><b>10</b>每次参考图片数</div></div>
<p class="note">输出回答的是“是否来自同一相机”。单独的同源结果不能确认照片被盗用。以下正类统一为“同源”；CAMPrints 距离越小越同源，MWDCNN 分数越大越同源。</p>
<section><h2>1. 处理流程与结果文件</h2><p>10 张参考图 → 中心裁剪 512×512 → 去噪并相减得到噪声残差 → 1024 维特征 → 特征均值<br>待测图 → 中心裁剪及指定处理 → 噪声残差 → 1024 维特征 → 与参考特征计算平方距离</p><table><tr><th>文件</th><th>含义</th></tr><tr><td>y_true.pkl</td><td>0 同源，1 异源</td></tr><tr><td>y_pred.pkl</td><td>CAMPrints 平方欧氏距离，非概率</td></tr><tr><td>baseline_y_true.pkl</td><td>1 同源，0 异源</td></tr><tr><td>baseline_y_pred.pkl</td><td>MWDCNN 残差经后处理后的 PCE/5，非概率</td></tr></table></section>
<section><h2>2. 场景对比</h2><img src="各场景AUC.png" alt="各场景AUC柱状图"><p>AUC 是排序区分能力，不是准确率；原始图、颜色、加噪、iPhone 风格滤镜、JPEG 场景中，本次 MWDCNN 更高。</p><div class="scroll"><table id="metrics"></table></div></section>
<section><h2>3. 场景与阈值交互</h2><label>场景 <select id="scene"></select></label><div class="grid"><div><h3>ROC 曲线</h3><div id="roc"></div><small>蓝色 CAMPrints，橙色 MWDCNN；横轴误报率，纵轴同源检出率。</small></div><div><h3>CAMPrints 阈值模拟</h3><p>距离 ≤ 阈值时判断同源。</p><input id="threshold" type="range" min="0" max="600" step="0.1"><output id="thresholdValue"></output><div id="confusion"></div><p class="note">当前阈值仅供本评估集回放演示。部署阈值应在独立验证集上确定，不能将这里的最优表现作为独立测试结果。</p></div></div><h3>原始分数举例</h3><p>序号只是保存顺序，不能当成图片 ID，也不能跨场景关联同一张照片。</p><table id="examples"></table></section>
<section><h2>4. 分数分布与误差分析</h2><img src="同源异源分数分布.png" alt="同源异源距离直方图"><p>两类分布分离越明显越好；重叠区显示阈值无法同时消除误报与漏报。</p><p>每场景 1,017 次同源、2,343 次异源。只判断异源就有 69.73% 准确率，因此不能只报告 Accuracy。</p></section>
<section><h2>5. 数据边界与后续演示</h2><p>现有保存文件不含图片路径、设备 ID、随机变换参数或 1024 维特征。图片案例、相机检索、噪声图、特征散点和推理耗时需要补充推理并保存对应数据。</p><p>当前加载器只对同源待测图施加编辑；参考 CSV 中有 360 次待测图也位于参考集合内。分析泛化性能时应单独报告参考集内/外结果。本结果没有足够元数据来事后恢复该分组。</p><p>Plot_Results.ipynb 默认读取 Expected_Results；本页全部统计读取你提供的 Evaluation_Results。12 场景共 40,320 条比对记录，并非 40,320 张独立图片。</p><p>建议扩展展示：相机注册 → 图像编辑实验台 → 单图同源验证 → 批量筛选 → 指纹与特征可视化 → 指标与失败案例 → 验证报告。</p></section></main><script>
const DATA=__DATA__, ROWS=__ROWS__;
const scene=document.getElementById('scene'),slider=document.getElementById('threshold');
scene.innerHTML=DATA.map((d,i)=>'<option value="'+i+'">'+d.key+' · '+d.name+'</option>').join('');
document.getElementById('metrics').innerHTML='<tr><th>操作</th><th>CAMPrints AUC</th><th>MWDCNN AUC</th><th>差值</th><th>同源检出率@误报≤1%</th></tr>'+ROWS.map(r=>'<tr><td>'+r.scene+' '+r.name+'</td><td>'+r.camprints_auc.toFixed(4)+'</td><td>'+r.mwdcnn_auc.toFixed(4)+'</td><td>'+r.auc_difference.toFixed(4)+'</td><td>'+(100*r.tpr_at_fpr_le_001).toFixed(1)+'%</td></tr>').join('');
function draw(){const d=DATA[+scene.value];const path=a=>a.map((p,i)=>(i?'L':'M')+(40+p[0]*400).toFixed(2)+','+(270-p[1]*240).toFixed(2)).join(' ');document.getElementById('roc').innerHTML='<svg viewBox="0 0 480 310" role="img" aria-label="ROC 曲线"><path d="M40,30 V270 H440 M40,270 L440,30" fill="none" stroke="#aaa"/><text x="20" y="286">0</text><text x="438" y="286">1</text><text x="18" y="35">1</text><text x="200" y="305">误报率 FPR</text><path d="'+path(d.roc)+'" fill="none" stroke="#176bcd" stroke-width="2.5"/><path d="'+path(d.broc)+'" fill="none" stroke="#e89943" stroke-width="2.5"/></svg>';slider.min=Math.floor(Math.min(...d.s));slider.max=Math.ceil(Math.max(...d.s));const sorted=[...d.s].sort((a,b)=>a-b);slider.value=sorted[Math.floor(sorted.length*.3)];document.getElementById('examples').innerHTML='<tr><th>保存序号</th><th>真实关系</th><th>CAMPrints 距离</th><th>MWDCNN 分数</th></tr>'+d.s.slice(0,8).map((s,i)=>'<tr><td>'+i+'</td><td>'+(d.y[i]?'同源':'异源')+'</td><td>'+s.toFixed(4)+'</td><td>'+d.b[i].toFixed(4)+'</td></tr>').join('');update();}
function update(){const d=DATA[+scene.value],t=+slider.value;let tp=0,fp=0,tn=0,fn=0;d.s.forEach((s,i)=>{if(s<=t){if(d.y[i])tp++;else fp++;}else{if(d.y[i])fn++;else tn++;}});const pct=(a,b)=>b?(100*a/b).toFixed(2)+'%':'无预测正例';document.getElementById('thresholdValue').textContent=t.toFixed(1);document.getElementById('confusion').innerHTML='<table><tr><th></th><th>预测同源</th><th>预测异源</th></tr><tr><td>实际同源</td><td>TP '+tp+'</td><td>FN '+fn+'</td></tr><tr><td>实际异源</td><td>FP '+fp+'</td><td>TN '+tn+'</td></tr></table><p>同源检出率 '+pct(tp,tp+fn)+' ｜ 误报率 '+pct(fp,fp+tn)+'<br>准确率 '+pct(tp+tn,d.y.length)+' ｜ 精确率 '+pct(tp,tp+fp)+'</p>';}
scene.onchange=draw;slider.oninput=update;draw();
</script></html>'''
html=html.replace('__DATA__',json.dumps(data,ensure_ascii=False)).replace('__ROWS__',json.dumps(rows,ensure_ascii=False))
(OUT/'结果展示.html').write_text(html,encoding='utf-8')
print(json.dumps({'scenes':len(rows),'records':sum(r['n'] for r in rows),'macro_auc':float(np.mean([r['camprints_auc'] for r in rows])),'baseline_macro_auc':float(np.mean([r['mwdcnn_auc'] for r in rows])),'output':str(OUT)},ensure_ascii=False))
