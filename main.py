from pathlib import Path
from functools import lru_cache
import pandas as pd
import numpy as np
import joblib
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
ROOT=Path(__file__).resolve().parent
@lru_cache(maxsize=1)
def load_model():
    return joblib.load(ROOT/'CarWise_price_model_v2.joblib')
A=load_model()
def inputs(rows, years=0, miles=0):
    x=rows.copy(); x['age']=A['reference_year']-x.year+years; x['odometer']=x.odometer+years*miles
    for c in A['categorical']:
        x[c]=x[c].fillna('unknown').astype(str).str.lower().str.strip()
    x['model']=x.model.str.replace(r'\s+',' ',regex=True)
    return x[A['features']]
@lru_cache(maxsize=1)
def load_cars():
    v=pd.read_csv(ROOT/'CarWise_with_EPA_MPG.csv',low_memory=False)
    for c in ['price','year','odometer','epa_combined_mpg_estimate']:
        v[c]=pd.to_numeric(v[c],errors='coerce')
    v=v.dropna(subset=['price','year','odometer','epa_combined_mpg_estimate','manufacturer','model'])
    v=v[v.price.between(4000,28000)&(v.epa_combined_mpg_estimate>0)&v.fuel.astype(str).str.lower().eq('gas')&(v.year<=A['reference_year'])&(v.odometer>=0)].copy()
    v=v.drop_duplicates(['manufacturer','model','year','odometer','price']).reset_index(drop=True)
    v['current']=A['model'].predict(inputs(v)); return v[v.current>0].copy()
@lru_cache(maxsize=8)
def costs(years,miles,gas,insurance):
    x=load_cars().copy(); future=A['model'].predict(inputs(x,years,miles))
    x['resale']=x.price*np.clip(future/x.current,0,1); x['Depreciation']=x.price-x.resale
    x['Fuel']=years*miles/x.epa_combined_mpg_estimate*gas; x['Insurance']=years*insurance; x['Registration']=years*150
    x['Maintenance & repairs']=years*np.select([(x.manufacturer=='toyota')&x.model.str.startswith('corolla'),(x.manufacturer=='honda')&x.model.str.startswith('civic')],[362,368],default=600)
    x['total']=x[PARTS].sum(axis=1); x['monthly']=x.total/(12*years)
    return x
PARTS=['Depreciation','Fuel','Insurance','Registration','Maintenance & repairs']

app=FastAPI(title="CarWise")
class Profile(BaseModel):
    budget: int=Field(15000,ge=4000,le=28000)
    monthly: int=Field(450,ge=100,le=2000)
    years: int=Field(3,ge=3,le=5)
    miles: int=Field(12000,ge=0,le=30000)
    gas: float=Field(3.5,ge=0,le=15)
    insurance: int=Field(2000,ge=0,le=15000)
    body: str="Any"
    priority: str="cost"
@app.post('/api/matches')
def matches(p:Profile):
    x=costs(p.years,p.miles,p.gas,p.insurance)
    g=x[x.price<=p.budget].copy()
    if p.body!='Any': g=g[g.type.str.lower()==p.body.lower()]
    g['fits']=g.monthly<=p.monthly
    sort={'cost':'monthly','fuel':'epa_combined_mpg_estimate','mileage':'odometer','price':'price'}.get(p.priority,'monthly')
    g=g.sort_values(['fits',sort,'monthly'],ascending=[False,sort!='epa_combined_mpg_estimate',True])
    count=int(g.fits.sum()); n=len(g)
    g=g.drop_duplicates(['manufacturer','model','year']).head(18)
    records=[]
    for i,r in g.iterrows():
        records.append(dict(id=int(i),name=f'{int(r.year)} {r.manufacturer.title()} {r.model.title()}',year=int(r.year),price=float(r.price),mileage=int(r.odometer),mpg=float(r.epa_combined_mpg_estimate),monthly=float(r.monthly),total=float(r.total),resale=float(r.resale),predicted=float(r.current),fits=bool(r.fits),parts={k:float(r[k]) for k in PARTS},body=str(r.type)))
    return dict(count=count,eligible=n,cars=records)
class Estimate(BaseModel):
    id:int
    year:int=Field(ge=1980,le=2026)
    mileage:int=Field(ge=0,le=500000)
@app.post('/api/estimate')
def estimate(p:Estimate):
    x=load_cars()
    if p.id not in x.index: raise HTTPException(404,'Vehicle not found')
    row=x.loc[[p.id]].copy(); row['year']=p.year; row['odometer']=p.mileage
    return {'price':float(A['model'].predict(inputs(row))[0])}
app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='site')
