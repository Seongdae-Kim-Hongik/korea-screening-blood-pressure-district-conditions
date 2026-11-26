# Corrected covariate pool for HBP (no model fitting).



import pandas as pd, numpy as np, sqlite3, hashlib, os, sys
W=os.environ.get('ST_WORK', os.getcwd()); sha=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
DB=os.environ['ST_GPT_SQLITE']; h0=sha(DB)
P1=os.path.join(os.environ['ST_ROOT_ORIG'], '02_패널', 'EXT_canonical_pool_HBP_261118.csv')
X=pd.read_csv(P1,encoding='utf-8-sig',dtype={'sigungu_cd':str}); X0=X.copy()
V=pd.read_csv(f'{W}/panel_correction/src/village_facility_counts_corrected.csv',dtype={'sigungu_cd':str})
m=X.merge(V,on=['sigungu_cd','year'],how='left',validate='one_to_one'); assert len(m)==len(X)
chg=(m.vil_n_corrected.fillna(-1)!=m.vil_n_sqlite.fillna(-1)).values
X.loc[chg,'village_sport_fac_per100k']=(m.vil_n_corrected/m.population*1e5)[chg].values
X=X.sort_values(['fbd_region','year']).reset_index(drop=True)
X['village_sport_fac_per100k']=X.groupby('fbd_region')['village_sport_fac_per100k'].transform(lambda s: s.interpolate(method='linear',limit_area='inside'))
assert X.village_sport_fac_per100k.notna().all()
c=sqlite3.connect(f'file:{DB}?mode=ro',uri=True)
B=pd.read_sql("select year,sigungu_cd,basic_livelihood_rate_raw as bl from disease_panel where tag='CANM'",c); B['sigungu_cd']=B.sigungu_cd.astype(str)
X=X.merge(B,on=['year','sigungu_cd'],how='left',validate='one_to_one'); assert X.bl.notna().all()
X['basic_livelihood_rate']=X.bl; X=X.drop(columns='bl')
X=X[X0.columns].sort_values(['year','fbd_region']).reset_index(drop=True); X0s=X0.sort_values(['year','fbd_region']).reset_index(drop=True)
rows=[]
for col in ['village_sport_fac_per100k','basic_livelihood_rate']:
    d=(X[col]-X0s[col]).abs()>1e-9
    for i in np.where(d)[0]: rows.append(dict(variable=col,year=int(X.year.iat[i]),fbd_region=X.fbd_region.iat[i],v1=X0s[col].iat[i],v2=X[col].iat[i],ratio=X[col].iat[i]/X0s[col].iat[i] if X0s[col].iat[i] else np.nan))
    print(col,'changed cells',int(d.sum()),'(2019-24:',int((d&(X.year>=2019)).sum()),')')
others=[k for k in X0.columns if k not in('village_sport_fac_per100k','basic_livelihood_rate','fbd_region','sigungu_cd')]
for k in others: assert np.allclose(X[k].astype(float),X0s[k].astype(float),equal_nan=True),k
os.makedirs(f'{W}/panel_correction/out',exist_ok=True)
pd.DataFrame(rows).to_csv(f'{W}/panel_correction/out/changed_cells_HBP.csv',index=False,encoding='utf-8-sig')
out=f'{W}/sk/02_패널/EXT_canonical_pool_HBP_261118.csv'   # 같은 이름(sets json extra_columns가 이 이름을 가리킴), v2 트리에만
X.to_csv(out,index=False,encoding='utf-8-sig'); X.to_csv(f'{W}/panel_correction/out/EXT_canonical_pool_HBP_corrected.csv',index=False,encoding='utf-8-sig')
assert sha(DB)==h0; print('v1 pool',sha(P1)[:12],'v2 pool',sha(out)[:12],'sqlite',h0[:12])
