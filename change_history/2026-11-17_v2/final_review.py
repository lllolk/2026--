from pathlib import Path
p=Path('demo/app.py');s=p.read_text(encoding='utf-8')
anchor="    st.subheader('查询耗时分布（含多区域方法开销）')"
insert="""    st.subheader('各场景 / 参考数量 / 重复实验对比')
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
"""
assert anchor in s;s=s.replace(anchor,insert+anchor);p.write_text(s,encoding='utf-8')
