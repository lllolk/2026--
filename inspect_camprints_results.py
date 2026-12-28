from pathlib import Path
import sys, json, pickle
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
sys.stdout.reconfigure(encoding='utf-8')
for d in sorted(Path('Evaluation_Results').iterdir()):
    a = {p.stem: np.asarray(pickle.load(p.open('rb'))) for p in d.glob('*.pkl')}
    print(d.name, 'n=',len(a['y_true']), 'counts=', np.unique(a['y_true'],return_counts=True), 'AUC=',roc_auc_score(a['y_true'],a['y_pred']), 'baseline=',roc_auc_score(a['baseline_y_true'],a['baseline_y_pred']), 'reverse=',np.array_equal(1-a['y_true'],a['baseline_y_true']), 'sample=',a['y_true'][:5],a['y_pred'][:5], 'range=',[a['y_pred'].min(),a['y_pred'].max()])
df=pd.read_csv('Evaluation/overall.csv',sep='	')
print('CSV',df.shape,'labels',df.is_same_device.value_counts().to_dict(),'references',df.ref_img_paths.str.split(',').str.len().value_counts().to_dict(),'devices',df.ref_device_id.nunique(),df.test_device_id.nunique(),'overlap',pd.crosstab(df.is_same_device,df.is_query_in_reference).to_dict())
print('DATASET_FILES',len(list(Path('Dataset').glob('*'))))
nb=json.loads(Path('Plot_Results.ipynb').read_text(encoding='utf-8'))
for c in nb['cells']:
    if c['cell_type']=='code': print(''.join(c['source']))
