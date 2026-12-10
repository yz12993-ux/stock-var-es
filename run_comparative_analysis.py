"""Part 5: comparative analysis, using existing Parts 1–4 inputs.
Run from repository root: python run_comparative_analysis.py
No network, no changes to the existing models or backtest outputs.
"""
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter, PercentFormatter
from var_es.models import HistoricalSimulation, ParametricNormal, MonteCarloSimulation
from var_es.backtest import kupiec_test

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results/part5'
FIG = ROOT / 'figures'
VALUE = 100_000
TICKERS = ['JPM', 'AAPL', 'KO', 'UNH']
W = np.full(4, .25)
LEVELS = np.array([.90, .95, .96, .97, .975, .98, .99, .995])
COLORS = ['#64748b', '#2563a6', '#159587', '#c57919']
NAMES = ['Historical', 'Parametric Normal', 'MC Normal', 'MC Student-t']
SLUGS = {'Historical':'historical', 'Parametric Normal':'parametric_normal', 'MC Student-t':'monte_carlo_t'}
ORIGINAL = dict(zip(NAMES, ['Historical','Normal','Monte Carlo (normal)','Monte Carlo (t)']))


def save(df, name):
    df.to_csv(OUT / (name + '.csv'), index=False, float_format='%.10g')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fit_models():
    prices = pd.read_csv(ROOT/'data/prices_adjusted_close.csv', index_col='date', parse_dates=True)[TICKERS]
    require(prices.index.is_monotonic_increasing and prices.index.is_unique, 'Prices must have unique sorted dates')
    require(np.isfinite(prices.to_numpy()).all() and (prices>0).all().all(), 'Invalid prices')
    r = prices.pct_change(fill_method=None).dropna()
    models = [HistoricalSimulation(), ParametricNormal(), MonteCarloSimulation(dist='normal', n_sims=100_000, seed=42), MonteCarloSimulation(dist='t', n_sims=100_000, seed=42)]
    return r, {name: model.fit(r, W) for name, model in zip(NAMES, models)}


def full_sample(r, models):
    rows = []
    for name,m in models.items():
        for a in LEVELS:
            v,e = m.var(a)*VALUE, m.es(a)*VALUE
            rows.append(dict(model=name, confidence=a, VaR_usd=v, ES_usd=e, ES_minus_VaR_usd=e-v, ES_over_VaR=e/v))
    sensitivity = pd.DataFrame(rows)
    save(sensitivity, 'confidence_sensitivity')
    official = pd.read_csv(ROOT/'results/part2/comparison_usd.csv', index_col=0)
    for row in sensitivity.itertuples():
        if row.confidence in (.95,.99):
            for k in ('VaR','ES'):
                expected = official.loc[ORIGINAL[row.model], f'{k} {row.confidence:.0%}']
                require(abs(getattr(row,k+'_usd')-expected) <= .011, f'Official estimate mismatch: {row.model} {k} {row.confidence}')
    dispersion=[]
    for a,g in sensitivity.groupby('confidence'):
        for metric in ['VaR','ES']:
            v=g[metric+'_usd']; span=v.max()-v.min()
            dispersion.append(dict(confidence=a, metric=metric, min_usd=v.min(), max_usd=v.max(), mean_usd=v.mean(), range_usd=span, relative_range=span/v.mean()))
    dispersion=pd.DataFrame(dispersion); save(dispersion,'model_dispersion')
    tail=sensitivity[sensitivity.confidence.isin([.95,.99])].copy()
    for metric in ['VaR','ES']:
        ratio=tail.pivot(index='model',columns='confidence',values=metric+'_usd')
        growth=ratio[.99]/ratio[.95]-1
        tail[metric+'_growth_95_to_99']=tail.model.map(growth)
    save(tail,'tail_severity')
    # Independent scalar analytical benchmark, conditional on the team's fitted parameters.
    normal=models['Parametric Normal']; student=models['MC Student-t']
    mu_t=float(W@student.mu); scale_t=float(np.sqrt(W@student.scale@W)); df=student.df
    analytic=[]
    for a in [.95,.99]:
        z=stats.norm.ppf(a); q=stats.t.ppf(a,df)
        pairs=[('Normal',-normal.mu_p+normal.sigma_p*z,-normal.mu_p+normal.sigma_p*stats.norm.pdf(z)/(1-a),models['MC Normal'],normal.mu_p,normal.sigma_p,np.inf),('Student-t',-mu_t+scale_t*q,-mu_t+scale_t*(df+q*q)/(df-1)*stats.t.pdf(q,df)/(1-a),student,mu_t,scale_t,df)]
        for name,v,e,m,loc,scale,nu in pairs:
            for metric,exact in [('VaR',v),('ES',e)]:
                sim=getattr(m,metric.lower())(a)*VALUE; exact*=VALUE
                analytic.append(dict(distribution=name, confidence=a, metric=metric, location=loc, scale=scale, df=nu, analytical_usd=exact, simulated_usd=sim, signed_error_usd=sim-exact, absolute_error_usd=abs(sim-exact)))
    analytic=pd.DataFrame(analytic); save(analytic,'analytical_verification')
    # Supporting tail probability and concentration diagnostics.
    hist=models['Historical']; tail_loss=pd.Series(hist.losses,index=r.index)
    h99=tail_loss[tail_loss>=hist.var(.99)]
    concentration=h99.groupby(h99.index.year).agg(['count','sum']).reset_index(names='year').rename(columns={'count':'tail_days','sum':'sum_loss_fraction'})
    concentration['share_days']=concentration.tail_days/len(h99); concentration['share_loss']=concentration.sum_loss_fraction/h99.sum()
    save(concentration,'historical_tail_concentration')
    probs=[]
    for threshold in [1000,2000,3000,4000,5000]:
        x=threshold/VALUE
        probs.append(dict(threshold_usd=threshold,historical_count=int((hist.losses>x).sum()),historical_frequency=np.mean(hist.losses>x),normal_probability=stats.norm.sf((x+normal.mu_p)/normal.sigma_p),student_t_probability=stats.t.sf((x+mu_t)/scale_t,df)))
    save(pd.DataFrame(probs),'tail_probability')
    return sensitivity,dispersion,analytic


def backtest(r):
    actual=pd.Series(-(r.to_numpy()@W),index=r.index).iloc[500:]
    frames={name:pd.read_csv(ROOT/f'results/part4/{slug}_daily.csv',parse_dates=['date']).set_index('date') for name,slug in SLUGS.items()}
    official=pd.read_csv(ROOT/'results/part4/kupiec_summary.csv')
    flags={}; rows=[]; scores=[]; years=[]
    for name,d in frames.items():
        require(d.index.equals(actual.index), f'Date mismatch: {name}')
        require(np.allclose(d.actual_loss,actual,rtol=0,atol=5.01e-9),f'Actual loss mismatch: {name}')
        require((d['VaR_99%']>=d['VaR_95%']).all(),f'Quantile crossing: {name}')
        for a in [.95,.99]:
            key=f'{a:.0%}'; q=d[f'VaR_{key}'].to_numpy(); l=actual.to_numpy(); b=d[f'breach_{key}'].to_numpy(dtype=bool)
            # Saved forecasts are rounded to 8 decimals; exclude rounding ties in flag checks.
            unambiguous=np.abs(l-q)>1.01e-8
            require(np.array_equal(b[unambiguous],(l>q)[unambiguous]),f'Flag mismatch: {name} {key}')
            flags[name,a]=b
            k=kupiec_test(b,a); ref=official[(official.method==ORIGINAL[name]) & np.isclose(official.alpha,a)].iloc[0]
            require(k['breaches']==ref.breaches and np.isclose(k['kupiec_lr'],ref.kupiec_lr,rtol=1e-8) and np.isclose(k['kupiec_p_value'],ref.kupiec_p_value,rtol=1e-8,atol=1e-20),f'Kupiec mismatch: {name} {key}')
            n00=int((~b[:-1]&~b[1:]).sum()); n01=int((~b[:-1]&b[1:]).sum()); n10=int((b[:-1]&~b[1:]).sum()); n11=int((b[:-1]&b[1:]).sum())
            rows.append(dict(model=name,confidence=a,**k,breach_ratio=k['breach_rate']/(1-a),mean_forecast_usd=q.mean()*VALUE,mean_excess_loss_usd=(l[b]-q[b]).mean()*VALUE if b.any() else np.nan,n00=n00,n01=n01,n10=n10,n11=n11,p_breach_after_no_breach=n01/(n00+n01) if n00+n01 else np.nan,p_breach_after_breach=n11/(n10+n11) if n10+n11 else np.nan))
            u=l-q; loss=np.where(u>=0,a*u,(a-1)*u)
            scores.append(dict(model=name,confidence=a,observations=len(u),mean_quantile_loss_usd=loss.mean()*VALUE))
            for year,g in pd.Series(b,index=d.index).groupby(d.index.year):
                years.append(dict(model=name,confidence=a,year=year,forecast_days=len(g),breaches=int(g.sum()),expected_breaches=len(g)*(1-a)))
    overlap=[]
    for a in [.95,.99]:
        for name1,name2 in combinations(frames,2):
            x,y=flags[name1,a],flags[name2,a]; both=int((x&y).sum()); union=int((x|y).sum())
            overlap.append(dict(confidence=a,model_a=name1,model_b=name2,breaches_a=int(x.sum()),breaches_b=int(y.sum()),shared=both,a_only=int((x&~y).sum()),b_only=int((y&~x).sum()),union=union,jaccard=both/union if union else np.nan))
    overlap=pd.DataFrame(overlap); diag=pd.DataFrame(rows)
    save(overlap,'exception_overlap');save(diag,'breach_diagnostics');save(pd.DataFrame(scores),'quantile_loss');save(pd.DataFrame(years),'annual_breaches')
    return overlap,diag


def plots(s,d,a,o,b):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','axes.facecolor':'white','axes.labelcolor':'#273548','text.color':'#182a3d','xtick.color':'#273548','ytick.color':'#273548'})
    def finish(fig,name):
        fig.savefig(FIG/f'p5_{name}.png',dpi=220,bbox_inches='tight',facecolor='white');plt.close(fig)
    for metric in ['VaR','ES']:
        fig,ax=plt.subplots(figsize=(9,5))
        for i,name in enumerate(NAMES):
            g=s[s.model==name];ax.plot(g.confidence*100,g[metric+'_usd'],label=name,color=COLORS[i],lw=2.3,ls='--' if name=='MC Normal' else '-',marker='o',ms=4)
        for c in [95,99]: ax.axvline(c,color='#b5bcc4',lw=.9,ls=':')
        ax.set(xlabel='Confidence level (%)',ylabel=f'{metric} (USD)',title=f'{metric} sensitivity to confidence level');ax.set_xticks([90,92,95,97,99]);ax.yaxis.set_major_formatter(StrMethodFormatter('${x:,.0f}'));ax.grid(axis='y',alpha=.18);ax.legend(frameon=False,loc='upper left');fig.tight_layout();finish(fig,'confidence_'+metric.lower())
    sel=d[d.confidence.isin([.95,.99])].copy(); sel['label']=sel.confidence.map(lambda x:f'{x:.0%}')+' '+sel.metric
    order=['95% VaR','99% VaR','95% ES','99% ES']; vals=sel.set_index('label').loc[order,'relative_range']
    fig,ax=plt.subplots(figsize=(8,4.5));bars=ax.bar(order,vals,color=[COLORS[0]]*3+[COLORS[3]],width=.62);ax.bar_label(bars,labels=[f'{v:.1%}' for v in vals],padding=5,fontsize=12);ax.set_ylim(0,max(vals)*1.2);ax.yaxis.set_major_formatter(PercentFormatter(1));ax.set(ylabel='Range / mean estimate',title='Model dispersion is largest for 99% ES');ax.grid(axis='y',alpha=.15);fig.tight_layout();finish(fig,'relative_dispersion')
    subset=a[(a.confidence==.99)&(a.metric=='ES')].set_index('distribution'); vals=[subset.loc['Normal','absolute_error_usd'],subset.loc['Student-t','absolute_error_usd'],abs(subset.loc['Student-t','analytical_usd']-subset.loc['Normal','analytical_usd'])]; labels=['Normal MC deviation','Student-t MC deviation','Analytical model difference'];fig,ax=plt.subplots(figsize=(9,3.8));bars=ax.barh(labels,vals,color=[COLORS[0],COLORS[0],COLORS[3]]);ax.bar_label(bars,labels=[f'${v:,.2f}' for v in vals],padding=5);ax.set_xlim(0,max(vals)*1.23);ax.invert_yaxis();ax.xaxis.set_major_formatter(StrMethodFormatter('${x:,.0f}'));ax.set(title='99% ES: numerical deviation vs. model difference',xlabel='Absolute difference (USD)');fig.tight_layout();finish(fig,'analytical_validation')
    v=o[(o.confidence==.99)&(o.model_a=='Historical')&(o.model_b=='MC Student-t')].iloc[0];fig,ax=plt.subplots(figsize=(7,3.8));from matplotlib.patches import Circle
    for x,c in [(0,COLORS[0]),(1.1,COLORS[3])]:ax.add_patch(Circle((x,0),1,facecolor=c,edgecolor=c,alpha=.22,lw=2));
    for x,num,label in [(-.45,v.a_only,'Historical only'),(.55,v.shared,'Shared'),(1.55,v.b_only,'Student-t only')]:ax.text(x,.08,f'{num:.0f}',ha='center',va='center',fontsize=24,weight='bold');ax.text(x,-.28,label,ha='center',fontsize=10)
    ax.set(xlim=(-1.25,2.35),ylim=(-1.1,1.28),aspect='equal',title='99% VaR: equal breach counts, different dates');ax.axis('off');fig.text(.5,.015,'Schematic overlap; circle areas are not proportional to counts.',ha='center',fontsize=9,color='#64748b');fig.tight_layout(rect=[0,.04,1,1]);finish(fig,'exception_overlap')
    fig,ax=plt.subplots(figsize=(8,4.3)); xx=np.arange(3);width=.32
    for i,alpha in enumerate([.95,.99]):
        vals=b[b.confidence==alpha].set_index('model').loc[list(SLUGS),'breach_ratio']; bars=ax.bar(xx+(i-.5)*width,vals,width,label=f'{alpha:.0%}',color=[COLORS[0],COLORS[3]][i]);ax.bar_label(bars,labels=[f'{x:.2f}×' for x in vals],padding=3,fontsize=10)
    ax.axhline(1,color='#182a3d',ls='--',lw=1);ax.set_xticks(xx,list(SLUGS));ax.set(ylabel='Observed / expected breaches',title='VaR coverage by model and confidence level');ax.legend(frameon=False);ax.set_ylim(0,3.2);fig.tight_layout();finish(fig,'breach_ratio')


def main():
    OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(exist_ok=True)
    r,models=fit_models();s,d,a=full_sample(r,models);o,b=backtest(r);plots(s,d,a,o,b)
    print(f'Validated 16 official full-sample estimates and six Kupiec statistics; {len(r)} returns.')
    print(d[d.confidence.isin([.95,.99])].to_string(index=False))
    print(a[(a.confidence==.99)&(a.metric=='ES')].to_string(index=False))
    print(o[o.confidence==.99].to_string(index=False))
    print('Saved Part 5 CSVs and p5_*.png figures.')

if __name__=='__main__':
    main()
