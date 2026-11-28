from pathlib import Path
import math
import streamlit as st
import pandas as pd

DOCS = Path(__file__).resolve().parents[2] / 'docs'
CATEGORIES = {'Strategy Library':'strategies','Financial Indicators':'indicators','Risk & Performance Library':'risk','Research Notes':'research','Market Data Fundamentals':'fundamentals'}

def render(category):
    st.title(category)
    files = sorted((DOCS / CATEGORIES[category]).glob('*.md'))
    if not files:
        st.info('No notes available.')
        return
    titles = {f: f.read_text(encoding='utf-8').splitlines()[0].lstrip('# ') for f in files}
    search = st.text_input('Search notes', key=f'search_{category}').lower()
    files = [f for f in files if search in f.read_text(encoding='utf-8').lower()]
    if not files:
        st.info('No matching notes.')
        return
    path = st.selectbox('Topic', files, format_func=lambda f: titles[f], key=f'topic_{category}')
    content = path.read_text(encoding='utf-8')
    st.download_button('Download notes', content, file_name=path.name, mime='text/markdown')
    st.markdown(content)

def calculators():
    st.title('Interactive Financial Calculators')
    st.caption('Educational examples, not trading recommendations. Calculations exclude costs unless specified.')
    topic = st.selectbox('Calculator', ['Returns & CAGR','Moving averages','RSI & MACD','ATR & position sizing','Sharpe & Sortino','Drawdown & Calmar','Historical VaR & CVaR','Trade analytics','Exposure'])
    if topic == 'Returns & CAGR':
        a=st.number_input('Initial equity',min_value=1.0,value=10000.0)
        b=st.number_input('Final equity',min_value=0.0,value=20000.0)
        y=st.number_input('Years',min_value=0.01,value=5.0)
        st.metric('Total return',f'{b/a-1:.2%}'); st.metric('CAGR',f'{(b/a)**(1/y)-1:.2%}')
    elif topic == 'Moving averages':
        n=st.slider('Window',2,10,3)
        price=st.number_input('Final close',min_value=1.0,value=110.0)
        s=pd.Series([100.,98.,102.,105.,103.,101.,104.,106.,108.,price])
        st.line_chart(pd.DataFrame({'Close':s,'SMA':s.rolling(n).mean(),'EMA':s.ewm(span=n,adjust=False).mean()}))
    elif topic == 'RSI & MACD':
        g=st.number_input('Smoothed gain',min_value=0.,value=2.)
        l=st.number_input('Smoothed loss magnitude',min_value=0.,value=1.)
        st.metric('RSI',f'{100*g/(g+l):.2f}' if g+l else 'Undefined')
        fast=st.number_input('Fast EMA',value=105.); slow=st.number_input('Slow EMA',value=100.); signal=st.number_input('Signal EMA',value=3.)
        st.metric('MACD',f'{fast-slow:.2f}'); st.metric('Histogram',f'{fast-slow-signal:.2f}')
    elif topic == 'ATR & position sizing':
        prev=st.number_input('Previous close',min_value=.01,value=100.)
        high=st.number_input('High',min_value=.01,value=110.)
        low=st.number_input('Low',min_value=.01,value=106.)
        old=st.number_input('Previous ATR',min_value=0.,value=4.)
        if low>high: st.error('Low must not exceed high.'); return
        tr=max(high-low,abs(high-prev),abs(low-prev)); atr=(13*old+tr)/14
        st.metric('True Range',f'{tr:.2f}'); st.metric('Updated ATR',f'{atr:.2f}')
        equity=st.number_input('Equity / available cash',min_value=1.,value=10000.)
        entry=st.number_input('Next entry price (including slippage)',min_value=.01,value=108.)
        k=st.slider('ATR multiplier',.5,5.,2.,.5); risk=st.slider('Risk budget (%)',.1,5.,1.,.1)/100
        fee=st.number_input('Fee (%)',min_value=0.,max_value=10.,value=.1)/100
        slip=st.number_input('Exit slippage (%)',min_value=0.,max_value=10.,value=.05)/100
        stop=entry-k*atr
        if not 0<stop<entry: st.warning('Invalid stop distance.'); return
        q=min(equity*risk/(entry*(1+fee)-stop*(1-slip)*(1-fee)),equity/(entry*(1+fee)))
        st.metric('Stop',f'${stop:.2f}'); st.metric('Fractional shares',f'{q:.4f}'); st.metric('Entry cost',f'${q*entry*(1+fee):,.2f}')
        st.caption('Assumes full allocation cap; gap losses may exceed planned risk.')
    elif topic in ['Sharpe & Sortino','Historical VaR & CVaR']:
        raw=st.text_input('Daily returns in %, comma separated','2,-1,2,-1,0')
        try:
            r=pd.Series([float(x)/100 for x in raw.split(',')]); assert len(r)>=2 and r.map(math.isfinite).all() and (r>=-1).all()
        except (ValueError,AssertionError): st.error('Enter at least two finite returns, each at least −100%.'); return
        if topic=='Sharpe & Sortino':
            sd=r.std(); down=(r.clip(upper=0).pow(2).mean()*252)**.5
            st.metric('Sharpe (zero risk-free rate)',f'{r.mean()*252**.5/sd:.3f}' if sd else 'Undefined')
            st.metric('Sortino',f'{r.mean()*252/down:.3f}' if down else 'Undefined')
        else:
            confidence=st.selectbox('Confidence',[.95,.99]); threshold=r.quantile(1-confidence)
            st.metric('VaR',f'{-threshold:.2%}'); st.metric('CVaR',f'{-r[r<=threshold].mean():.2%}')
        st.caption('Small samples are illustrative only.')
    elif topic=='Drawdown & Calmar':
        loss=st.slider('Drawdown magnitude (%)',0,99,25)/100
        cagr=st.number_input('CAGR (%)',value=15.)/100
        st.metric('Recovery required',f'{1/(1-loss)-1:.2%}'); st.metric('Calmar',f'{cagr/loss:.2f}' if loss else 'Undefined')
        st.line_chart(pd.Series([100,100*(1-loss),100],name='Illustrative equity'))
    elif topic=='Trade analytics':
        raw=st.text_input('Completed trade net P&L in dollars','100,50,-40,-10')
        try:
            r=pd.Series([float(x) for x in raw.split(',')]); assert r.map(math.isfinite).all()
        except (ValueError,AssertionError): st.error('Enter finite numbers.'); return
        wins=r[r>0].sum(); losses=-r[r<0].sum()
        st.metric('Win rate',f'{(r>0).mean():.2%}'); st.metric('Profit factor',f'{wins/losses:.2f}' if losses else ('Infinite' if wins else 'Undefined')); st.metric('Dollar expectancy',f'${r.mean():.2f}')
    else:
        sessions=st.slider('Sessions invested out of 100',0,100,50)
        weight=st.slider('Capital invested on active sessions (%)',0,100,20)
        st.metric('Market exposure',f'{sessions}%'); st.metric('Average capital exposure',f'{sessions*weight/100:.1f}%')
