"""Launch from repository root: streamlit run demo/app.py"""
import sys,io,json,time,uuid,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image
from experiments.common import ROOT,read_json,write_json,digest,metrics
from experiments.scenarios import catalog,center,transform
from experiments.analyze import fusion_score

st.set_page_config(page_title='CAMPrints 来源验证',layout='wide')
STORE=ROOT/'runs/demo';STORE.mkdir(parents=True,exist_ok=True)
page=st.sidebar.radio('展示模块',['总览','相机参考图库','单图来源验证','图像编辑实验室','批量来源筛查','实验分析中心','案例与报告'])
runtext=st.sidebar.text_input('实验结果目录',str(ROOT/'runs/standard_clean_s42'))
run=Path(runtext);calibration=read_json(run/'calibration.json') if (run/'calibration.json').exists() else None
st.sidebar.caption('分数统一：越大越支持同源。距离单独显示。阈值只从独立校准文件读取。')

@st.cache_resource
def engine_resource():
    from experiments.engine import Engine
    return Engine(batch_size=2),threading.RLock()

def registry():
    path=STORE/'registry.json';return read_json(path) if path.exists() else {}

def uploaded_image(file):
    with Image.open(io.BytesIO(file.getvalue())) as im:return im.convert('RGB')

def calibrated_scores(result,nrefs):
    scores=dict(result['scores']);engine,_=engine_resource();reason=None
    if calibration is None:reason='未加载校准文件，仅展示分数'
    elif calibration['settings']['engine_signature']!=engine.signature:reason='模型、设备或多区域设置与校准文件不一致，仅展示分数'
    elif calibration['settings']['refs']!=nrefs:reason='参考图片数量与校准设置不一致，仅展示分数'
    if reason:return scores,{},reason
    scores['fusion']=float(fusion_score([{'scores':scores}],calibration['fusion'])[0])
    return scores,calibration['thresholds'],None

def infer(paths,im,operations,seed,original=None):
    engine,lock=engine_resource()
    with lock:
        result=engine.score(paths,im,details=True)
        scores,thresholds,reason=calibrated_scores(result,len(paths))
        target=STORE/'reports'/uuid.uuid4().hex;engine.artifacts(result,center(original or im),target)
    report=dict(scores=scores,thresholds=thresholds,predictions={k:bool(v>=thresholds[k]) for k,v in scores.items() if k in thresholds},distance=result['distance'],references=[str(p) for p in paths],reference_count=len(paths),operations=operations,seed=seed,timing=result['timing'],model_signature=engine.signature,created=time.strftime('%Y-%m-%dT%H:%M:%S%z'),calibration_status=reason or '使用独立校准阈值；任意上传图的分布外表现尚未验证',note='来源匹配不等于确认盗图。',artifact_path=str(target))
    write_json(target/'report.json',report)
    return report

def show_report(report):
    st.metric('CAMPrints 平方距离（越小越同源）',f"{report['distance']:.4f}")
    st.caption(report['calibration_status'])
    st.dataframe(pd.DataFrame([{'方法':k,'同源分数':v,'阈值':report['thresholds'].get(k),'判断':('来源匹配' if report['predictions'][k] else '未匹配') if k in report['predictions'] else '未校准'} for k,v in report['scores'].items()]))
    cols=st.columns(4);target=Path(report['artifact_path'])
    for col,name,label in zip(cols,['original.png','processed.png','denoised.png','residual_gain10.png'],['原始输入区域','处理后输入','去噪图','残差 ×10 增强显示']):
        col.image(str(target/name),caption=label)
    st.caption('残差图不是篡改位置热图；显示变换为 clip(0.5 + residual × 10)。')
    st.json(report['timing'])
    st.download_button('导出验证记录 JSON',json.dumps(report,ensure_ascii=False,indent=2),file_name='verification_report.json',mime='application/json')

st.title('CAMPrints · '+page)
if page=='总览':
    st.write('相机参考图库 → 编辑或上传待测图 → 噪声与特征提取 → 来源匹配 → 实验分析与案例复核')
    #st.info('已有权重可直接运行；三个微创新是待验证的消融方案。当前系统不包含互联网爬取或商业反向搜图服务。')
    cols=st.columns(3);cols[0].metric('可配置场景',len(catalog()));cols[1].metric('已注册相机',len(registry()));cols[2].metric('已有实验方法',5)
    old=ROOT/'展示分析/各场景AUC.png'
    if old.exists():st.image(str(old),caption='历史 v1 结果；与新协议分开报告')
    st.markdown('新实验输出：逐图记录、变换参数、特征、示例图、固定阈值指标、设备聚类 bootstrap 区间、失败案例。')
elif page=='相机参考图库':
    reg=registry();st.write({k:len(v['paths']) for k,v in reg.items()})
    name=st.text_input('相机别名');files=st.file_uploader('上传同一物理相机的参考照片',type=['jpg','jpeg','png'],accept_multiple_files=True)
    if files:st.image([uploaded_image(f).resize((160,160)) for f in files[:12]],caption=[f.name for f in files[:12]],width=160)
    if st.button('注册并构建参考特征',disabled=not(name.strip() and files)):
        if name in reg:st.error('别名已存在，请使用新别名。')
        else:
            target=STORE/'references'/uuid.uuid4().hex;target.mkdir(parents=True)
            paths=[];seen=set()
            for f in files:
                im=uploaded_image(f);sha=digest(im.tobytes().hex())
                if sha in seen:continue
                seen.add(sha);path=target/(str(len(paths))+'.png');im.save(path);paths.append(str(path))
            engine,lock=engine_resource()
            with st.spinner('提取参考特征…'),lock:engine.reference(paths)
            reg[name]={'paths':paths};write_json(STORE/'registry.json',reg);st.success(f'已注册 {name}，去重后 {len(paths)} 张')
    if (ROOT/'runs/protocol_v2.json').exists() and st.button('导入评估协议中的参考图库（每相机10张）'):
        proto=read_json(ROOT/'runs/protocol_v2.json')
        for dev,pool in proto['pools'].items():reg.setdefault('设备 '+dev,{'paths':[str(ROOT/'Dataset'/x) for x in pool['reference'][:10]]})
        write_json(STORE/'registry.json',reg);st.success('已导入，首次验证时建立缓存')
        
        
elif page in ['单图来源验证','图像编辑实验室']:
    reg=registry()
    if not reg:st.info('请先注册或导入相机参考图库。');st.stop()
    name=st.selectbox('参考相机',list(reg));file=st.file_uploader('待测图',type=['jpg','jpeg','png'])
    operations=[];seed=st.number_input('处理随机种子',min_value=0,value=42)
    if page=='图像编辑实验室':
        keys=st.multiselect('按选择顺序串联场景',list(catalog()),default=['crop_0.5']);operations=[o for key in keys for o in catalog()[key]]
        manual=st.checkbox('追加自定义 JPEG / 裁剪 / 旋转')
        if manual:
            q=st.slider('JPEG 质量',10,100,80);ratio=st.slider('保留边长比例',.25,1.,.75);angle=st.slider('旋转角度',-30,30,0)
            operations += [{'name':'crop','ratio':ratio},{'name':'rotate','angle':angle},{'name':'jpeg','quality':q}]
    if file:
        original=center(uploaded_image(file));processed,params=transform(original,operations,int(seed));st.image([original,processed],caption=['原始中心区域','处理后'],width=300)
        if st.button('执行真实模型验证'):
            with st.spinner('模型推理与记录导出…'):st.session_state['latest_report']=infer(reg[name]['paths'],processed,params,int(seed),original)
    if 'latest_report' in st.session_state:show_report(st.session_state['latest_report'])
    
    
elif page=='批量来源筛查':
    reg=registry()
    if not reg:st.info('请先建立参考图库');st.stop()
    names=st.multiselect('候选相机',list(reg),default=list(reg)[:3]);files=st.file_uploader('批量待测图',type=['jpg','jpeg','png'],accept_multiple_files=True)
    topk=st.number_input('显示 Top-K',min_value=1,value=3);records=[]
    st.caption('对每张图与候选相机逐一验证；这是相机来源检索。Top-K 排名本身不代表已可靠匹配。')
    if st.button('开始批量比对',disabled=not(files and names)):
        bar=st.progress(0);total=len(files)*len(names);i=0
        for f in files:
            for name in names:
                im=center(uploaded_image(f));report=infer(reg[name]['paths'],im,[],0,im);i+=1;bar.progress(i/total)
                records.append({'图片':f.name,'相机':name,'距离':report['distance'],'匹配':report['predictions'].get('camprints'),'报告':report['artifact_path'],'耗时':report['timing']['total_seconds']})
        st.session_state['batch_records']=records
    if st.session_state.get('batch_records'):
        df=pd.DataFrame(st.session_state['batch_records']).sort_values('距离');st.dataframe(df.groupby('图片',sort=False).head(int(topk)))
        st.download_button('导出全部比对 CSV',df.to_csv(index=False).encode('utf-8-sig'),file_name='batch_results.csv')
        st.dataframe(df.pivot_table(index='图片',columns='相机',values='距离',aggfunc='mean').style.background_gradient(cmap='Blues', axis=1))
        
        
elif page=='实验分析中心':
    if not (run/'metrics.json').exists():st.info('先运行 experiments.run 和 experiments.analyze；历史结果可打开 展示分析/结果展示.html');st.stop()
    import matplotlib.pyplot as plt
    from sklearn.decomposition import PCA
    ms=read_json(run/'metrics.json');df=pd.DataFrame([{k:v for k,v in r.items() if not isinstance(v,list)} for r in ms])
    st.subheader('正式实验结果')
    pooled=df[df.scene=='ALL_POOLED'].set_index('method')
    if {'camprints','fusion'}.issubset(pooled.index):
        base_auc=float(pooled.loc['camprints','auc']);fusion_auc=float(pooled.loc['fusion','auc'])
        cols=st.columns(3);cols[0].metric('CAMPrints AUC',f'{base_auc:.3f}');cols[1].metric('融合 AUC',f'{fusion_auc:.3f}',f'{fusion_auc-base_auc:+.3f}')
        cols[2].metric('测试样本数',f"{int(pooled.loc['fusion','n']):,}")
    scene_auc=df[(df.scene!='ALL_POOLED') & (df.method.isin(['camprints','quality_weighted','multiview','fusion']))].pivot(index='scene',columns='method',values='auc')
    if 'camprints' in scene_auc and 'fusion' in scene_auc:
        scene_auc['融合相对CAMPrints']=scene_auc['fusion']-scene_auc['camprints']
        st.caption('融合总体提升不代表每个场景都提升；负值表示该场景融合低于 CAMPrints。')
        st.dataframe(scene_auc.sort_values('融合相对CAMPrints'),use_container_width=True)
        st.bar_chart(scene_auc[['camprints','quality_weighted','multiview','fusion']])
    ref_dirs=[ROOT/'runs'/f'refs_{n}' for n in (1,3,5,10,15)]
    ref_rows=[]
    ref_scene_rows=[]
    for ref_dir in ref_dirs:
        metrics_path=ref_dir/'metrics.csv'
        manifest_path=ref_dir/'manifest.json'
        if not metrics_path.exists():continue
        ref_metrics=pd.read_csv(metrics_path)
        pooled_ref=ref_metrics[ref_metrics.scene=='ALL_POOLED']
        settings=read_json(manifest_path).get('settings',{}) if manifest_path.exists() else {}
        refs=settings.get('refs',ref_dir.name.replace('refs_',''))
        for _,row in ref_metrics[ref_metrics.scene!='ALL_POOLED'].iterrows():
            ref_scene_rows.append({'参考图数':int(refs),'场景':row['scene'],'方法':row['method'],'AUC':row['auc']})
        for _,row in pooled_ref.iterrows():
            ref_rows.append({'参考图数':int(refs),'方法':row['method'],'AUC':row['auc'],'TPR@FPR=1%':row.get('tpr_at_fpr_001'),'样本数':row['n']})
    st.subheader('参考图数量消融')
    if ref_rows:
        ref_df=pd.DataFrame(ref_rows)
        ref_scenes=[]
        for ref_dir in ref_dirs:
            metrics_path=ref_dir/'metrics.csv'
            if metrics_path.exists():
                ref_metrics=pd.read_csv(metrics_path)
                ref_scenes.extend(ref_metrics.loc[ref_metrics.scene!='ALL_POOLED','scene'].dropna().unique().tolist())
        st.caption('各参考数量实验覆盖：'+', '.join(sorted(set(ref_scenes)))+'。此消融仅有上述场景，不与完整标准实验的13场景总体结果混为一谈。')
        st.dataframe(ref_df.pivot(index='参考图数',columns='方法',values='AUC').round(4),use_container_width=True)
        st.line_chart(ref_df.pivot(index='参考图数',columns='方法',values='AUC'))
        st.caption('低误报工作点：测试集上的 TPR@FPR=1%；固定阈值部署表现应以独立校准阈值另行评估。')
        st.dataframe(ref_df.pivot(index='参考图数',columns='方法',values='TPR@FPR=1%').round(4),use_container_width=True)
        fusion_ref=ref_df[ref_df['方法']=='fusion'].sort_values('参考图数')
        if len(fusion_ref)>=2:
            delta=float(fusion_ref.iloc[-1]['AUC']-fusion_ref.iloc[0]['AUC'])
            st.metric(f"Fusion：{int(fusion_ref.iloc[0]['参考图数'])}张至{int(fusion_ref.iloc[-1]['参考图数'])}张 AUC变化",f"{float(fusion_ref.iloc[-1]['AUC']):.3f}",f'{delta:+.3f}')
        fusion_by_count=fusion_ref.set_index('参考图数')
        if {5,10,15}.issubset(fusion_by_count.index):
            st.caption(f"10张参考图：Fusion AUC={fusion_by_count.loc[10,'AUC']:.3f}，TPR@FPR=1%={fusion_by_count.loc[10,'TPR@FPR=1%']:.3f}；"
                       f"5→10张 AUC变化 {fusion_by_count.loc[10,'AUC']-fusion_by_count.loc[5,'AUC']:+.3f}，"
                       f"10→15张 {fusion_by_count.loc[15,'AUC']-fusion_by_count.loc[10,'AUC']:+.3f}。")
        st.caption('当前结果仅为 seed 42：总体趋势不能推及每个场景，也不能证明跨 seed 稳定性或统计显著性。')
        if ref_scene_rows:
            ref_scene_df=pd.DataFrame(ref_scene_rows)
            ref_scene=st.selectbox('参考数量消融场景',sorted(ref_scene_df['场景'].unique()))
            ref_curve=ref_scene_df[ref_scene_df['场景']==ref_scene].pivot(index='参考图数',columns='方法',values='AUC').sort_index()
            st.dataframe(ref_curve.round(4),use_container_width=True)
            st.line_chart(ref_curve)
            st.caption('裁剪与组合处理场景的 Fusion AUC 并非随参考数量单调上升；请结合逐场景曲线解读总体收益。')
    else:
        st.info('未找到 runs/refs_1、refs_3、refs_5、refs_10、refs_15 的 metrics.csv。')
    st.subheader('场景 ROC 与阈值回放')
    st.dataframe(df)
    scene=st.selectbox('场景',list(dict.fromkeys(r['scene'] for r in ms)));selected=[r for r in ms if r['scene']==scene]
    fig,ax=plt.subplots()
    for r in selected:ax.plot(r['roc_fpr'],r['roc_tpr'],label=f"{r['method']} AUC={r['auc']:.3f}" if r['auc'] is not None else r['method'])
    ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlabel='FPR',ylabel='TPR');ax.legend();st.pyplot(fig);plt.close(fig)
    rows=[r for r in read_json(run/'test_predictions.json') if scene=='ALL_POOLED' or r['scene']==scene]
    method=st.selectbox('阈值演示方法',list(rows[0]['analysis_scores']));scores=np.array([r['analysis_scores'][method] for r in rows]);y=np.array([r['same'] for r in rows])
    lo,hi=float(scores.min()),float(scores.max());default=float(np.clip(calibration['thresholds'][method],lo,hi))
    if hi>lo:
        t=st.slider('交互阈值（仅回放，不修改校准结果）',lo,hi,default);st.json({k:v for k,v in metrics(y,scores,t).items() if not k.startswith('roc_')})
    fig,ax=plt.subplots();ax.hist(scores[y==0],bins=40,alpha=.5,label='Different',density=True);ax.hist(scores[y==1],bins=40,alpha=.5,label='Same',density=True);ax.legend();st.pyplot(fig);plt.close(fig)
    st.subheader('各场景 / 参考数量 / 重复实验对比')
    graph=df[df.scene!='ALL_POOLED'].pivot(index='scene',columns='method',values='auc')
    st.bar_chart(graph)
    compare_dir=Path(st.text_input('多运行汇总目录',str(ROOT/'runs/comparison')))
    if (compare_dir/'all_runs.csv').exists():
        compared=pd.read_csv(compare_dir/'all_runs.csv');st.dataframe(compared)
        chosen=st.selectbox('对照场景',list(compared.scene.unique()))
        selected_runs=compared[compared.scene==chosen]
        st.line_chart(selected_runs.pivot_table(index='refs',columns='method',values='auc',aggfunc='mean'))
        st.caption('曲线按参考数分组；比较前确认协议、攻击设置一致。重复种子不等于独立数据集。')
    if (compare_dir/'paired_ablation.json').exists():st.dataframe(pd.DataFrame(read_json(compare_dir/'paired_ablation.json')))
    st.subheader('查询耗时分布（含多区域方法开销）');st.dataframe(pd.DataFrame([r['timing'] for r in rows]).describe())
    if st.button('绘制查询特征 PCA（最多300张不同图）'):
        unique={r['query']:r for r in rows};picked=list(unique.values())[:300];emb=[]
        for r in picked:
            with np.load(run/r['feature_path']) as z:emb.append(z['query'])
        if len(emb)>=2:
            points=PCA(2).fit_transform(emb);codes=pd.Categorical([r['query_device'] for r in picked]).codes
            fig,ax=plt.subplots();ax.scatter(points[:,0],points[:,1],c=codes,cmap='tab20',s=12);ax.set(xlabel='PC1',ylabel='PC2');st.pyplot(fig);plt.close(fig)
            st.caption('二维投影用于解释，不替代独立测试指标。相同颜色编码表示同一设备；设备多于20时颜色可能重复。')
            
            
            
elif page=='案例与报告':
    if (run/'test_predictions.json').exists():
        rows=read_json(run/'test_predictions.json');method=st.selectbox('案例方法',list(rows[0]['analysis_scores']));outcome=st.selectbox('案例类型',['TP','TN','FP','FN']);threshold=calibration['thresholds'][method]
        choices=[]
        for r in rows:
            pred=r['analysis_scores'][method]>=threshold;actual=('TP' if pred else 'FN') if r['same'] else ('FP' if pred else 'TN')
            if actual==outcome:choices.append(r)
        st.write(f'{outcome} 共 {len(choices)} 条')
        if choices:
            idx=st.selectbox('样本',range(len(choices)),format_func=lambda i:choices[i]['scene']+' '+choices[i]['query']);r=choices[idx];st.json(r)
            if r['artifact_path']:
                st.image([str(run/r['artifact_path']/n) for n in ['original.png','processed.png','denoised.png','residual_gain10.png']],width=230)
            else:st.info('这条记录未保存示例图。运行 experiments.export_cases 可自动补充错误案例。')
    reports=sorted((STORE/'reports').glob('*/report.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    if reports:
        selected=st.selectbox('交互验证报告',reports,format_func=lambda p:p.parent.name);show_report(read_json(selected))
