"""Launch from repository root: streamlit run demo/app.py"""
import sys,io,json,time,uuid,threading,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image
from experiments.common import ROOT,read_json,write_json,digest,metrics,set_distance
from experiments.scenarios import catalog,center,transform
from experiments.analyze import fusion_score

st.set_page_config(page_title='CAMPrints 来源验证',layout='wide')
STORE=ROOT/'runs/demo';STORE.mkdir(parents=True,exist_ok=True)
page=st.sidebar.radio('展示模块',['总览','相机参考图库','单图来源验证','图像编辑实验室','批量来源筛查','实验分析中心','案例与报告'])
runtext=st.sidebar.text_input('实验结果目录',str(ROOT/'runs/standard_clean_s42'))
run=Path(runtext);calibration=read_json(run/'calibration.json') if (run/'calibration.json').exists() else None
st.sidebar.caption('分数统一：越大越支持同源。数据集图库用独立 FPR=1% 校准；自建图库默认用本图库自校准。')
self_cal=st.sidebar.checkbox('自建图库使用自校准阈值',value=True,help='用图库内参考图做留一互验，适合同一部手机的自建图库；数据集图库仍用独立 FPR=1% 校准。')

@st.cache_resource
def engine_resource():
    from experiments.engine import Engine
    return Engine(batch_size=2),threading.RLock()

def registry():
    path=STORE/'registry.json';return read_json(path) if path.exists() else {}

def uploaded_image(file):
    with Image.open(io.BytesIO(file.getvalue())) as im:return im.convert('RGB')

BASE_LABELS=['原图','调色（对比度 / 饱和度 ×1.5）','桶形畸变（k=-0.075）','高斯噪声（σ=0.01）','裁剪（保留 75%）','旋转 3° + 裁剪 78%','透视 0.1 + 裁剪 78%','亮度 / 对比度 / 饱和度调整','高斯模糊（半径 1）','中值滤波（5×5）','JPEG 压缩（质量 80）']
BASE_SHORT=['原图','调色','桶形','噪声','裁剪','旋转','透视','亮度','模糊','中值','JPEG']
FIXED_LABELS={'flip_horizontal':'水平翻转','grayscale':'转灰度','sharpen':'锐化（×2）','gamma_dark':'伽马变暗（γ=1.6）','gamma_light':'伽马变亮（γ=0.65）','watermark':'水印（α=0.35）','occlusion':'遮挡（20%）','double_jpeg':'双重 JPEG（80→60）','sharing_simulation':'分享模拟（缩放 0.5× + JPEG 60）','screenshot_simulation':'截图模拟（缩放往返 + JPEG 75）','ALL_POOLED':'全部场景（Pooled）'}

def _num(value):
    value=float(value)
    return str(int(value)) if value.is_integer() else str(value)

def scene_label(key):
    if key in FIXED_LABELS:return FIXED_LABELS[key]
    if key.startswith('base_'):
        try:return BASE_LABELS[int(key.split('_')[1])]
        except (ValueError,IndexError):return key
    parts=key.split('_')
    if parts[0] in ('combo','order') and len(parts)>1:
        try:ids=[int(x) for x in parts[1:]]
        except ValueError:return key
        if any(i<0 or i>=len(BASE_SHORT) for i in ids):return key
        names=[BASE_SHORT[i] for i in ids]
        if parts[0]=='order':return f"顺序 {'→'.join(map(str,ids))}：{'→'.join(names)}"
        return f"组合 {'+'.join(map(str,ids))}：{'+'.join(names)}"
    try:
        if key.startswith('jpeg_q'):return f"JPEG 质量 {parts[1][1:]}"
        if key.startswith('crop_'):return f"裁剪（保留 {_num(float(parts[1])*100)}%）"
        if key.startswith('rotate_'):return f"旋转 {parts[1]}° + 裁剪 70%"
        if key.startswith('noise_'):return f"高斯噪声（σ={parts[1]}）"
        if key.startswith('median_'):return f"中值滤波（{parts[1]}×{parts[1]}）"
        if key.startswith('blur_'):return f"高斯模糊（半径 {parts[1]}）"
        if key.startswith('resize_'):return f"缩放 {parts[1]}×"
    except (ValueError,IndexError):
        pass
    return key

METHOD_LABELS={'camprints':'CAMPrints','quality_weighted':'质量加权','mwdcnn':'PCE','multiview':'多视图','fusion':'融合'}
SCENE_NOTES={
    'base_0':'无编辑基准，可作为当前流程的上限参考',
    'base_1':'对比度和饱和度同时调整，整体色调改变',
    'base_2':'桶形畸变让像素位置整体偏移',
    'base_3':'叠加高斯噪声，直接干扰弱指纹信号',
    'base_4':'只保留 75% 画面，可用指纹面积减少',
    'base_5':'旋转 3° 后再裁剪，几何变换与内容损失叠加',
    'base_6':'透视变换后再裁剪，局部几何关系改变',
    'base_7':'亮度、对比度、饱和度同时调整',
    'base_8':'高斯模糊削弱高频纹理和噪声细节',
    'base_9':'中值滤波抑制噪声，也会抹平部分指纹',
    'base_10':'JPEG 质量 80，有损压缩会改写噪声残差',
    'combo_1_2_3_4':'调色、桶形、噪声、裁剪四种编辑串联',
    'combo_7_6_8_5':'亮度、透视、裁剪、模糊、旋转等多步编辑串联',
    'crop_0.5':'只保留 50% 画面，指纹面积损失比 75% 裁剪更大',
}

def pct(value):
    try:
        value=float(value)
        return f'{value*100:.1f}%' if np.isfinite(value) else '—'
    except (TypeError,ValueError):return '—'

def scene_analysis_text(scene,rows):
    c=rows.get('camprints');f=rows.get('fusion')
    if not c or not f:return '当前场景缺少 CAMPrints 或融合指标。'
    delta=float(f['auc'])-float(c['auc'])
    if delta>=.05:trend=f'融合明显高于 CAMPrints（{delta:+.3f}）'
    elif delta>=.01:trend=f'融合略高于 CAMPrints（{delta:+.3f}）'
    elif delta>-.01:trend=f'融合与 CAMPrints 基本持平（{delta:+.3f}）'
    else:trend=f'融合低于 CAMPrints（{delta:+.3f}），该场景没有从融合中获益'
    auc=float(f['auc'])
    level='区分度高' if auc>=.9 else '区分度较好' if auc>=.8 else '区分度中等' if auc>=.7 else '区分度偏弱'
    if scene=='ALL_POOLED':lead='全部测试场景汇总（分数拼接，不是各场景 AUC 平均）'
    else:
        lead=f'场景「{scene_label(scene)}」'
        note=SCENE_NOTES.get(scene)
        if note:lead+=f'：{note}'
    return f"{lead}。CAMPrints AUC {float(c['auc']):.3f}，融合 AUC {auc:.3f}，{trend}；按融合 AUC 看{level}。FPR=1% 工作点下融合 TPR 为 {pct(f.get('tpr_at_fpr_001'))}。"

def calibration_candidates():
    paths=[];primary=run/'calibration.json'
    if primary.exists():paths.append(primary)
    for path in sorted(run.parent.glob('refs_*/calibration.json')):
        if path not in paths:paths.append(path)
    return paths

def calibration_inventory():
    rows=[]
    for path in calibration_candidates():
        try:rows.append((path,read_json(path)))
        except Exception:continue
    return rows

def available_calibration_refs():
    refs=set()
    for _,cal in calibration_inventory():
        value=cal.get('settings',{}).get('refs')
        if isinstance(value,int):refs.add(value)
    return sorted(refs)

def find_calibration(nrefs,signature):
    for path,cal in calibration_inventory():
        settings=cal.get('settings',{})
        if settings.get('refs')==nrefs and settings.get('engine_signature')==signature:
            return cal,path
    return None,None

def calibration_reason(nrefs,signature):
    inventory=calibration_inventory()
    if not inventory:return '未找到任何 calibration.json，仅展示分数'
    matched=[(p,c) for p,c in inventory if c.get('settings',{}).get('engine_signature')==signature]
    if not matched:return '校准文件的模型/设备签名与当前引擎不一致，仅展示分数'
    refs=sorted({c.get('settings',{}).get('refs') for _,c in matched if isinstance(c.get('settings',{}).get('refs'),int)})
    return f"没有与 {nrefs} 张参考图匹配的独立校准（可用：{' / '.join(map(str,refs))} 张），仅展示分数"

SELF_CAL_MIN_REFS=3
SELF_CAL_QUANTILE=.9
_self_cal_cache={}

def is_custom_gallery(paths):
    return any('runs/demo/references' in Path(p).as_posix() for p in paths)

def self_calibration(engine,paths):
    paths=[str(p) for p in paths]
    if len(paths)<SELF_CAL_MIN_REFS:return None
    key=(engine.signature,tuple(paths))
    if key in _self_cal_cache:return _self_cal_cache[key]
    ref=engine.reference(paths);emb=np.asarray(ref['embeddings']);views=ref.get('view_embeddings')
    if len(emb)<SELF_CAL_MIN_REFS:return None
    c_scores=[];m_scores=[]
    for i in range(len(emb)):
        idx=[j for j in range(len(emb)) if j!=i]
        c_scores.append(-float(((emb[idx].mean(0)-emb[i])**2).sum()))
        if views is not None:m_scores.append(-float(set_distance(views[idx].mean(0),views[i])))
    thresholds={'camprints':float(np.quantile(c_scores,SELF_CAL_QUANTILE))}
    info={'n_refs':len(emb),'quantile':SELF_CAL_QUANTILE,'thresholds':thresholds,
          'camprints_q50':float(np.quantile(c_scores,.5)),'camprints_q90':float(np.quantile(c_scores,SELF_CAL_QUANTILE))}
    if m_scores:
        thresholds['multiview']=float(np.quantile(m_scores,SELF_CAL_QUANTILE))
        info['multiview_q50']=float(np.quantile(m_scores,.5));info['multiview_q90']=float(np.quantile(m_scores,SELF_CAL_QUANTILE))
    _self_cal_cache[key]=info
    return info

def calibrated_scores(result,nrefs,paths,use_self_cal):
    scores=dict(result['scores']);engine,_=engine_resource()
    cal,source=find_calibration(nrefs,engine.signature)
    thresholds=dict(cal['thresholds']) if cal else {}
    sources={method:'全局独立校准（FPR=1%）' for method in thresholds}
    if cal is not None:scores['fusion']=float(fusion_score([{'scores':scores}],cal['fusion'])[0])
    self_info=self_calibration(engine,paths) if (use_self_cal and is_custom_gallery(paths)) else None
    if self_info:
        for method,value in self_info['thresholds'].items():
            thresholds[method]=value;sources[method]=f"本图库自校准（留一 q{round(SELF_CAL_QUANTILE*100)}）"
    q=round(SELF_CAL_QUANTILE*100)
    if self_info and cal is not None:
        status=f"阈值：CAMPrints/多视图用本图库 {self_info['n_refs']} 张参考图自校准（留一法 q{q}）；其他方法用全局独立校准（FPR=1%，仅供参考）。自校准不是独立 FPR=1% 校准，误报率未验证。"
    elif self_info:
        status=f"阈值：本图库自校准（{self_info['n_refs']} 张参考图，留一法 q{q}）；其他方法未校准。自校准不是独立 FPR=1% 校准，误报率未验证。"
    elif cal is not None:
        scope='主实验校准' if Path(source)==run/'calibration.json' else '参考数消融校准，仅用于演示'
        status=f"校准来源：{source}（参考图 {nrefs} 张，{scope}）；上传图属分布外，阈值表现未验证"
    else:
        status=calibration_reason(nrefs,engine.signature)
        if use_self_cal and is_custom_gallery(paths) and nrefs<SELF_CAL_MIN_REFS:status+=f'；自建图库至少 {SELF_CAL_MIN_REFS} 张参考图才能自校准'
    return scores,thresholds,sources,status,source,self_info

_calrefs=available_calibration_refs()
if _calrefs:st.sidebar.caption('可用校准参考数：'+' / '.join(map(str,_calrefs))+' 张；数据集图库按数量匹配，自建图库默认自校准。')

def infer(paths,im,operations,seed,original=None,use_self_cal=True):
    engine,lock=engine_resource()
    with lock:
        result=engine.score(paths,im,details=True)
        scores,thresholds,sources,status,source,self_info=calibrated_scores(result,len(paths),paths,use_self_cal)
        target=STORE/'reports'/uuid.uuid4().hex;engine.artifacts(result,center(original or im),target)
    if self_info and source:scope='自建图库自校准；其他方法用全局校准'
    elif self_info:scope='自建图库自校准'
    elif source:scope='主实验校准' if Path(source)==run/'calibration.json' else '参考数消融校准，仅用于演示'
    else:scope=None
    report=dict(scores=scores,thresholds=thresholds,predictions={k:bool(v>=thresholds[k]) for k,v in scores.items() if k in thresholds},distance=result['distance'],references=[str(p) for p in paths],reference_count=len(paths),operations=operations,seed=seed,timing=result['timing'],model_signature=engine.signature,created=time.strftime('%Y-%m-%dT%H:%M:%S%z'),calibration_status=status,calibration_source=str(source) if source else None,calibration_scope=scope,threshold_sources=sources,self_calibration=self_info,note='来源匹配不等于确认盗图。',artifact_path=str(target))
    write_json(target/'report.json',report)
    return report

def show_report(report):
    st.metric('CAMPrints 平方距离（越小越同源）',f"{report['distance']:.4f}")
    if report.get('thresholds'):
        st.caption(report['calibration_status'])
    else:
        st.warning(report.get('calibration_status','未校准，仅展示分数'))
    rows=[]
    for name,value in report['scores'].items():
        threshold=report['thresholds'].get(name)
        rows.append({'方法':name,'同源分数':value,'阈值':threshold if threshold is not None else '—','判断':('来源匹配' if report['predictions'][name] else '未匹配') if name in report['predictions'] else '未校准','阈值来源':report.get('threshold_sources',{}).get(name,'—')})
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    if report.get('self_calibration'):
        info=report['self_calibration'];q=round(info['quantile']*100)
        st.caption(f"自校准：{info['n_refs']} 张参考图留一互验，阈值取同源分数 q{q}；约 {100-q}% 的参考图会低于该阈值。")
    cols=st.columns(4);target=Path(report['artifact_path'])
    for col,name,label in zip(cols,['original.png','processed.png','denoised.png','residual_gain10.png'],['原始输入区域','处理后输入','去噪图','残差 ×10 增强显示']):
        col.image(str(target/name),caption=label)
    st.caption('残差图不是篡改位置热图；显示变换为 clip(0.5 + residual × 10)。')
    st.json(report['timing'])
    st.download_button('导出验证记录 JSON',json.dumps(report,ensure_ascii=False,indent=2),file_name='verification_report.json',mime='application/json')

def file_bytes(path):
    try:return Path(path).read_bytes()
    except Exception:return None

def image_mime(path):
    return 'image/png' if Path(path).suffix.lower()=='.png' else 'image/jpeg'

def zip_refs(paths):
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
        for index,path in enumerate(paths):
            path=Path(path)
            if path.exists():archive.write(path,arcname=f'{index:02d}_{path.name}')
    return buffer.getvalue()

st.title('CAMPrints · '+page)
if page=='总览':
    st.write('相机参考图库 → 编辑或上传待测图 → 噪声与特征提取 → 来源匹配 → 实验分析与案例复核')
    #st.info('已有权重可直接运行；三个微创新是待验证的消融方案。当前系统不包含互联网爬取或商业反向搜图服务。')
    cols=st.columns(3);cols[0].metric('可配置场景',len(catalog()));cols[1].metric('已注册相机',len(registry()));cols[2].metric('已有实验方法',5)
    old=ROOT/'展示分析/各场景AUC.png'
    if old.exists():st.image(str(old),caption='历史 v1 结果；与新协议分开报告')
    st.markdown('新实验输出：逐图记录、变换参数、特征、示例图、固定阈值指标、设备聚类 bootstrap 区间、失败案例。')
elif page=='相机参考图库':
    reg=registry();avail=available_calibration_refs()
    if reg:
        st.dataframe(pd.DataFrame([{'相机':k,'参考图数':len(v['paths']),'验证阈值':('自校准' if is_custom_gallery(v['paths']) and len(v['paths'])>=SELF_CAL_MIN_REFS else ('可用' if len(v['paths']) in avail else '仅分数'))} for k,v in reg.items()]),hide_index=True,use_container_width=True,height=min(220,38*(len(reg)+1)))
        cam=st.selectbox('选择相机查看参考图',list(reg),format_func=lambda k:f'{k}（{len(reg[k]["paths"])} 张）')
        paths=[Path(p) for p in reg[cam]['paths']]
        st.caption('这些参考图来自同一台相机。下载任意一张，可在「单图来源验证」中作为待测图上传，演示同源判定。')
        cols=st.columns(5)
        for index,path in enumerate(paths):
            with cols[index%5]:
                data=file_bytes(path)
                if data is None:
                    st.warning(f'{path.name} 不存在')
                else:
                    st.image(data,width=120)
                    st.caption(path.name)
                    st.download_button('下载这张',data,file_name=path.name,mime=image_mime(path),key=f'download_ref_{cam}_{index}',use_container_width=True)
        existing=[p for p in paths if p.exists()]
        if existing:
            st.download_button(f'下载 {cam} 全部参考图（ZIP）',zip_refs(existing),file_name=f'{cam}_references.zip',mime='application/zip')
        if len(paths) not in avail:
            if is_custom_gallery(paths) and len(paths)>=SELF_CAL_MIN_REFS:
                st.caption(f'该相机是自建图库，将使用本图库 {len(paths)} 张参考图自校准，不依赖全局参考数校准。')
            else:
                st.warning(f'该相机有 {len(paths)} 张参考图，但当前没有 refs={len(paths)} 的独立校准；自建图库至少 {SELF_CAL_MIN_REFS} 张才能自校准，否则只显示分数。可用参考数：{" / ".join(map(str,avail))}。')
        st.divider()
    else:
        st.info('参考图库为空：可导入评估协议参考库，或在下方上传同一物理相机的照片。')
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
            if len(paths)>=SELF_CAL_MIN_REFS:
                st.info(f'已启用自建图库自校准：将用这 {len(paths)} 张参考图留一互验，不依赖全局参考数校准。')
            elif len(paths) not in avail:
                st.warning(f'注意：参考图不足 {SELF_CAL_MIN_REFS} 张，无法自校准；当前也没有 refs={len(paths)} 的独立校准，验证时只显示分数。建议参考图数量用：{" / ".join(map(str,avail))} 张。')
    if (ROOT/'runs/protocol_v2.json').exists() and st.button('导入评估协议中的参考图库（每相机10张）'):
        proto=read_json(ROOT/'runs/protocol_v2.json')
        for dev,pool in proto['pools'].items():reg.setdefault('设备 '+dev,{'paths':[str(ROOT/'Dataset'/x) for x in pool['reference'][:10]]})
        write_json(STORE/'registry.json',reg);st.success('已导入，首次验证时建立缓存')
        
        
elif page in ['单图来源验证','图像编辑实验室']:
    reg=registry()
    if not reg:st.info('请先注册或导入相机参考图库。');st.stop()
    name=st.selectbox('参考相机',list(reg));nrefs=len(reg[name]['paths']);avail=available_calibration_refs()
    custom=is_custom_gallery(reg[name]['paths'])
    if custom:
        cal_text=f'自建图库自校准（{nrefs} 张参考图）' if nrefs>=SELF_CAL_MIN_REFS else f'参考图不足 {SELF_CAL_MIN_REFS} 张，无法自校准'
    else:
        cal_text=f'将匹配 refs={nrefs} 的独立校准' if nrefs in avail else f'没有 refs={nrefs} 的校准，仅展示分数（可用：{" / ".join(map(str,avail))} 张）'
    mode_note=('；自校准已启用' if self_cal else '；自校准已关闭，当前用全局校准') if custom and nrefs>=SELF_CAL_MIN_REFS else ''
    st.caption(f'参考图 {nrefs} 张 · {cal_text}{mode_note}')
    file=st.file_uploader('待测图',type=['jpg','jpeg','png'])
    operations=[];seed=st.number_input('处理随机种子',min_value=0,value=42)
    if page=='图像编辑实验室':
        keys=st.multiselect('按列表顺序串联场景',list(catalog()),default=['crop_0.5'],format_func=scene_label);operations=[o for key in keys for o in catalog()[key]]
        st.caption('处理链：'+(' → '.join(scene_label(key) for key in keys) if keys else '未选择编辑场景'))
        manual=st.checkbox('追加自定义 JPEG / 裁剪 / 旋转')
        if manual:
            q=st.slider('JPEG 质量',10,100,80);ratio=st.slider('保留边长比例',.25,1.,.75);angle=st.slider('旋转角度',-30,30,0)
            operations += [{'name':'crop','ratio':ratio},{'name':'rotate','angle':angle},{'name':'jpeg','quality':q}]
    if file:
        original=center(uploaded_image(file));processed,params=transform(original,operations,int(seed));st.image([original,processed],caption=['原始中心区域','处理后'],width=300)
        if st.button('执行真实模型验证'):
            with st.spinner('模型推理与记录导出…'):st.session_state['latest_report']=infer(reg[name]['paths'],processed,params,int(seed),original,use_self_cal=self_cal)
    if 'latest_report' in st.session_state:show_report(st.session_state['latest_report'])
    
    
elif page=='批量来源筛查':
    reg=registry()
    if not reg:st.info('请先建立参考图库');st.stop()
    st.info('本页用 CAMPrints 主方法做相机来源检索：CAMPrints 平方距离越小，越支持同源；「CAMPrints 判定」在侧栏开启自校准时，自建图库优先用本图库自校准阈值，否则用与参考图数量匹配的独立校准阈值。融合分数不参与本页排序，可在「单图来源验证」查看。')
    names=st.multiselect('候选相机',list(reg),default=list(reg)[:3]);files=st.file_uploader('批量待测图',type=['jpg','jpeg','png'],accept_multiple_files=True)
    topk=st.number_input('显示 Top-K',min_value=1,value=3);records=[]
    st.caption('对每张图与候选相机逐一验证，并按 CAMPrints 距离从小到大取前 K 个；这是相机来源检索，Top-K 排名本身不代表已可靠匹配。')
    if st.button('开始批量比对',disabled=not(files and names)):
        bar=st.progress(0);total=len(files)*len(names);i=0
        for f in files:
            for name in names:
                im=center(uploaded_image(f));report=infer(reg[name]['paths'],im,[],0,im,use_self_cal=self_cal);i+=1;bar.progress(i/total)
                pred=report['predictions'].get('camprints')
                records.append({'图片':f.name,'相机':name,'距离':report['distance'],'判定':'未校准' if pred is None else ('来源匹配' if pred else '未匹配'),'参考图数':report['reference_count'],'阈值':report['thresholds'].get('camprints'),'阈值来源':report.get('threshold_sources',{}).get('camprints','—'),'报告':report['artifact_path'],'耗时':report['timing']['total_seconds']})
        st.session_state['batch_records']=records
    if st.session_state.get('batch_records'):
        df=pd.DataFrame(st.session_state['batch_records']).sort_values(['图片','距离'])
        top=df.groupby('图片',sort=False).head(int(topk))
        st.caption(f'Top-{int(topk)}：每张待测图只显示 CAMPrints 距离最小的候选相机。')
        st.dataframe(top[['图片','相机','距离','判定','参考图数','阈值','阈值来源','耗时']].rename(columns={'距离':'CAMPrints距离（越小越同源）','判定':'CAMPrints判定','阈值':'CAMPrints阈值'}),hide_index=True,use_container_width=True)
        st.download_button('导出全部比对 CSV',df.to_csv(index=False).encode('utf-8-sig'),file_name='batch_results.csv')
        st.caption('距离矩阵：颜色越深表示 CAMPrints 距离越小、越支持同源；每行在候选相机之间单独比较。')
        pivot=df.pivot_table(index='图片',columns='相机',values='距离',aggfunc='mean')
        st.dataframe(pivot.style.background_gradient(cmap='Blues_r',axis=1).format('{:.2f}'),use_container_width=True)
        
        
elif page=='实验分析中心':
    if not (run/'metrics.json').exists():st.info('先运行 experiments.run 和 experiments.analyze；历史结果可打开 展示分析/结果展示.html');st.stop()
    import matplotlib.pyplot as plt
    from sklearn.decomposition import PCA
    ms=read_json(run/'metrics.json');df=pd.DataFrame([{k:v for k,v in r.items() if not isinstance(v,list)} for r in ms])
    st.sidebar.markdown('### 实验分析')
    st.sidebar.caption('AUC 越高，同源与异源越容易分开；TPR@FPR=1% 是低误报工作点的检出率。页内解读会随场景和参考图数量自动更新。')
    st.subheader('实验分析说明')
    st.markdown('先看总体结果，再切换场景检查融合是否稳定，最后切换参考图数量看边际收益。**AUC 衡量排序能力，TPR@FPR=1% 衡量低误报工作点**，两者不能互相替代。')
    st.subheader('总体结果')
    pooled=df[df.scene=='ALL_POOLED'].set_index('method')
    if {'camprints','fusion'}.issubset(pooled.index):
        base_auc=float(pooled.loc['camprints','auc']);fusion_auc=float(pooled.loc['fusion','auc'])
        base_tpr=float(pooled.loc['camprints','tpr_at_fpr_001']);fusion_tpr=float(pooled.loc['fusion','tpr_at_fpr_001'])
        cols=st.columns(3);cols[0].metric('CAMPrints AUC',f'{base_auc:.3f}');cols[1].metric('融合 AUC',f'{fusion_auc:.3f}',f'{fusion_auc-base_auc:+.3f}')
        cols[2].metric('测试样本数',f"{int(pooled.loc['fusion','n']):,}")
        run_refs=calibration.get('settings',{}).get('refs') if calibration else None
        run_seed=calibration.get('settings',{}).get('seed') if calibration else None
        setting=f'参考图 {run_refs} 张' if run_refs is not None else '参考图数量未知'
        if run_seed is not None:setting+=f'，seed {run_seed}'
        st.success(f'当前运行（{setting}）：融合 AUC {fusion_auc:.3f}，较 CAMPrints {fusion_auc-base_auc:+.3f}；FPR=1% 工作点下 TPR 从 {base_tpr*100:.1f}% 变为 {fusion_tpr*100:.1f}%。总体提升不等于每个场景都提升，下面逐场景检查。')
    scene_auc=df[(df.scene!='ALL_POOLED') & (df.method.isin(['camprints','quality_weighted','multiview','fusion']))].pivot(index='scene',columns='method',values='auc')
    if 'camprints' in scene_auc and 'fusion' in scene_auc:
        scene_auc['融合相对CAMPrints']=scene_auc['fusion']-scene_auc['camprints']
        st.caption('逐场景表按「融合−CAMPrints」升序排列，负值在前；融合总体提升不代表每个场景都提升。')
        scene_disp=scene_auc.copy();scene_disp.index=[scene_label(scene) for scene in scene_disp.index]
        scene_disp=scene_disp.rename(columns=METHOD_LABELS)
        st.dataframe(scene_disp.sort_values('融合相对CAMPrints'),use_container_width=True)
        st.bar_chart(scene_disp[['CAMPrints','质量加权','多视图','融合']])
    st.subheader('逐场景解读')
    scene_options=['ALL_POOLED']+list(scene_auc.index)
    scene_index=scene_options.index('base_0') if 'base_0' in scene_options else 0
    scene=st.selectbox('选择场景查看分析',scene_options,index=scene_index,format_func=scene_label)
    scene_rows={r['method']:r for r in ms if r['scene']==scene}
    if 'camprints' in scene_rows and 'fusion' in scene_rows:
        c=scene_rows['camprints'];f=scene_rows['fusion']
        cols=st.columns(4)
        cols[0].metric('CAMPrints AUC',f"{float(c['auc']):.3f}")
        cols[1].metric('融合 AUC',f"{float(f['auc']):.3f}",f"{float(f['auc'])-float(c['auc']):+.3f}")
        cols[2].metric('融合 TPR@FPR=1%',pct(f.get('tpr_at_fpr_001')))
        cols[3].metric('测试样本数',f"{int(f['n']):,}")
        st.info(scene_analysis_text(scene,scene_rows))
    st.subheader('参考图数量消融')
    ref_dirs=[ROOT/'runs'/f'refs_{n}' for n in (1,3,5,10,15)]
    ref_rows=[];ref_scene_rows=[]
    for ref_dir in ref_dirs:
        metrics_path=ref_dir/'metrics.csv';manifest_path=ref_dir/'manifest.json'
        if not metrics_path.exists():continue
        ref_metrics=pd.read_csv(metrics_path);pooled_ref=ref_metrics[ref_metrics.scene=='ALL_POOLED']
        settings=read_json(manifest_path).get('settings',{}) if manifest_path.exists() else {}
        refs=int(settings.get('refs',ref_dir.name.replace('refs_','')))
        for _,row in ref_metrics[ref_metrics.scene!='ALL_POOLED'].iterrows():
            ref_scene_rows.append({'参考图数':refs,'场景':row['scene'],'方法':row['method'],'AUC':row['auc'],'TPR@FPR=1%':row.get('tpr_at_fpr_001'),'样本数':row['n']})
        for _,row in pooled_ref.iterrows():
            ref_rows.append({'参考图数':refs,'方法':row['method'],'AUC':row['auc'],'TPR@FPR=1%':row.get('tpr_at_fpr_001'),'样本数':row['n']})
    if ref_rows:
        ref_df=pd.DataFrame(ref_rows);ref_scene_df=pd.DataFrame(ref_scene_rows)
        ref_choices=sorted(int(x) for x in ref_df['参考图数'].unique())
        ref_default=5 if 5 in ref_choices else ref_choices[-1]
        ref_scene_options=sorted(ref_scene_df['场景'].unique())
        ref_scene_index=ref_scene_options.index('base_0') if 'base_0' in ref_scene_options else 0
        st.caption('切换参考图数量或消融场景，下面的指标和解读文字会自动更新。')
        ref_pick=st.radio('选择参考图数量',options=ref_choices,index=ref_choices.index(ref_default),horizontal=True)
        ref_scene=st.selectbox('选择消融场景',ref_scene_options,index=ref_scene_index,format_func=scene_label)
        overall=ref_df[ref_df['参考图数']==ref_pick].set_index('方法')
        previous=max([n for n in ref_choices if n<ref_pick],default=None)
        prev_overall=ref_df[ref_df['参考图数']==previous].set_index('方法') if previous is not None else None
        scene_sel=ref_scene_df[(ref_scene_df['参考图数']==ref_pick)&(ref_scene_df['场景']==ref_scene)].set_index('方法')
        if {'camprints','fusion'}.issubset(overall.index) and {'camprints','fusion'}.issubset(scene_sel.index):
            c=overall.loc['camprints'];f=overall.loc['fusion'];sc=scene_sel.loc['camprints'];sf=scene_sel.loc['fusion']
            cols=st.columns(4)
            cols[0].metric('融合 AUC（总体）',f"{float(f['AUC']):.3f}")
            tpr_delta=None
            if prev_overall is not None and 'fusion' in prev_overall.index:
                tpr_delta=(float(f['TPR@FPR=1%'])-float(prev_overall.loc['fusion','TPR@FPR=1%']))*100
            cols[1].metric('融合 TPR@FPR=1%（总体）',pct(f['TPR@FPR=1%']),f'{tpr_delta:+.1f}pp' if tpr_delta is not None else None)
            cols[2].metric(f'融合 AUC（{scene_label(ref_scene)}）',f"{float(sf['AUC']):.3f}")
            cols[3].metric('ΔAUC（融合−CAMPrints）',f"{float(sf['AUC'])-float(sc['AUC']):+.3f}")
            parts=[f"参考图 {ref_pick} 张（总体）：融合 AUC {float(f['AUC']):.3f}，TPR@FPR=1% {pct(f['TPR@FPR=1%'])}；CAMPrints AUC {float(c['AUC']):.3f}。"]
            if prev_overall is not None and 'fusion' in prev_overall.index:
                prev_f=prev_overall.loc['fusion'];d_auc=float(f['AUC'])-float(prev_f['AUC']);d_tpr=(float(f['TPR@FPR=1%'])-float(prev_f['TPR@FPR=1%']))*100
                parts.append(f"相比 {previous} 张，融合 AUC {d_auc:+.3f}，TPR {d_tpr:+.1f} 个百分点。")
                if ref_pick>=10 and abs(d_auc)<.01:parts.append('继续增加参考图的 AUC 边际收益已经很小。')
                elif d_auc>0:parts.append('增加参考图仍有正向收益，但幅度要结合置信区间解读。')
                else:parts.append('本次消融中增加参考图没有带来提升。')
            scene_delta=float(sf['AUC'])-float(sc['AUC']);overall_gap=float(sf['AUC'])-float(f['AUC'])
            parts.append(f"在「{scene_label(ref_scene)}」场景：融合 AUC {float(sf['AUC']):.3f}，CAMPrints {float(sc['AUC']):.3f}（Δ {scene_delta:+.3f}），融合 TPR@1% {pct(sf['TPR@FPR=1%'])}。")
            parts.append(f"该场景融合 AUC {'高于' if overall_gap>.005 else '低于' if overall_gap<-.005 else '接近'}总体（{overall_gap:+.3f}）。")
            st.info(''.join(parts))
        st.caption('参考数量消融只覆盖 base_0、crop_0.5、combo_1_2_3_4 三个场景；不同场景集合的 ALL_POOLED 不能与完整标准实验直接比较。')
        st.markdown('**总体消融表**')
        overall_auc=ref_df.pivot(index='参考图数',columns='方法',values='AUC').rename(columns=METHOD_LABELS).round(4)
        st.dataframe(overall_auc,use_container_width=True)
        st.line_chart(overall_auc)
        st.caption('低误报工作点：测试集上的 TPR@FPR=1%；部署判断仍应以独立校准阈值为准。')
        tpr_table=ref_df.pivot(index='参考图数',columns='方法',values='TPR@FPR=1%').rename(columns=METHOD_LABELS).round(4)
        st.dataframe(tpr_table,use_container_width=True)
        fusion_ref=ref_df[ref_df['方法']=='fusion'].sort_values('参考图数')
        if len(fusion_ref)>=2:
            st.caption(f"Fusion 总体：{int(fusion_ref.iloc[0]['参考图数'])} 张 AUC {float(fusion_ref.iloc[0]['AUC']):.3f} → {int(fusion_ref.iloc[-1]['参考图数'])} 张 {float(fusion_ref.iloc[-1]['AUC']):.3f}（{float(fusion_ref.iloc[-1]['AUC']-fusion_ref.iloc[0]['AUC']):+.3f}）。")
        st.markdown(f'**场景消融曲线：{scene_label(ref_scene)}**')
        ref_curve=ref_scene_df[ref_scene_df['场景']==ref_scene].pivot(index='参考图数',columns='方法',values='AUC').sort_index().rename(columns=METHOD_LABELS)
        st.dataframe(ref_curve.round(4),use_container_width=True)
        st.line_chart(ref_curve)
        with st.expander('查看该场景 TPR@FPR=1% 曲线'):
            ref_curve_tpr=ref_scene_df[ref_scene_df['场景']==ref_scene].pivot(index='参考图数',columns='方法',values='TPR@FPR=1%').sort_index().rename(columns=METHOD_LABELS)
            st.dataframe(ref_curve_tpr.round(4),use_container_width=True)
            st.line_chart(ref_curve_tpr)
    else:
        st.info('未找到 runs/refs_1、refs_3、refs_5、refs_10、refs_15 的 metrics.csv。')
    st.subheader('场景 ROC 与阈值回放')
    st.caption(f'当前场景：{scene_label(scene)}。ROC 使用测试集分数；阈值滑杆只用于回放，不修改校准结果。')
    df_disp=df.copy();df_disp['scene']=df_disp['scene'].map(scene_label);df_disp['method']=df_disp['method'].map(METHOD_LABELS).fillna(df_disp['method'])
    st.dataframe(df_disp)
    selected=[r for r in ms if r['scene']==scene]
    fig,ax=plt.subplots()
    for r in selected:ax.plot(r['roc_fpr'],r['roc_tpr'],label=f"{METHOD_LABELS.get(r['method'],r['method'])} AUC={r['auc']:.3f}" if r['auc'] is not None else METHOD_LABELS.get(r['method'],r['method']))
    ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlabel='FPR',ylabel='TPR');ax.legend();st.pyplot(fig);plt.close(fig)
    all_rows=read_json(run/'test_predictions.json')
    rows=[r for r in all_rows if scene=='ALL_POOLED' or r['scene']==scene]
    if rows:
        methods=list(rows[0]['analysis_scores']);method=st.selectbox('阈值演示方法',methods,format_func=lambda k:METHOD_LABELS.get(k,k))
        scores=np.array([r['analysis_scores'][method] for r in rows]);y=np.array([r['same'] for r in rows])
        lo,hi=float(scores.min()),float(scores.max());cal_threshold=calibration.get('thresholds',{}).get(method) if calibration else None
        default=float(np.clip(cal_threshold,lo,hi)) if cal_threshold is not None else float(np.median(scores))
        if hi>lo:
            t=st.slider('交互阈值（仅回放，不修改校准结果）',lo,hi,default);st.json({k:v for k,v in metrics(y,scores,t).items() if not k.startswith('roc_')})
        fig,ax=plt.subplots();ax.hist(scores[y==0],bins=40,alpha=.5,label='Different',density=True);ax.hist(scores[y==1],bins=40,alpha=.5,label='Same',density=True);ax.legend();st.pyplot(fig);plt.close(fig)
        st.caption('直方图为同源/异源分数分布；阈值来自校准文件，测试集回放不代表重新选择部署阈值。')
    st.subheader('多运行对比')
    compare_dir=Path(st.text_input('多运行汇总目录',str(ROOT/'runs/comparison')))
    if (compare_dir/'all_runs.csv').exists():
        compared=pd.read_csv(compare_dir/'all_runs.csv');st.dataframe(compared)
        chosen=st.selectbox('对照场景',list(compared.scene.unique()),format_func=scene_label)
        selected_runs=compared[compared.scene==chosen]
        st.line_chart(selected_runs.pivot_table(index='refs',columns='method',values='auc',aggfunc='mean'))
        st.caption('曲线按参考数分组；比较前确认协议、攻击设置一致。重复种子不等于独立数据集。')
    if (compare_dir/'paired_ablation.json').exists():st.dataframe(pd.DataFrame(read_json(compare_dir/'paired_ablation.json')))
    st.subheader('查询耗时与特征投影')
    st.dataframe(pd.DataFrame([r['timing'] for r in all_rows]).describe())
    st.caption('耗时包含多视图等方法开销，并受参考缓存冷热影响，不能当作 CAMPrints 单方法速度。')
    if st.button('绘制查询特征 PCA（最多300张不同图）'):
        unique={r['query']:r for r in all_rows};picked=list(unique.values())[:300];emb=[]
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
            idx=st.selectbox('样本',range(len(choices)),format_func=lambda i:scene_label(choices[i]['scene'])+' · '+choices[i]['query']);r=choices[idx];st.json(r)
            if r['artifact_path']:
                st.image([str(run/r['artifact_path']/n) for n in ['original.png','processed.png','denoised.png','residual_gain10.png']],width=230)
            else:st.info('这条记录未保存示例图。运行 experiments.export_cases 可自动补充错误案例。')
    reports=sorted((STORE/'reports').glob('*/report.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    if reports:
        selected=st.selectbox('交互验证报告',reports,format_func=lambda p:p.parent.name);show_report(read_json(selected))
