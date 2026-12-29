"""VITS 0.1 | Laboratório local. Python 3.10+"""
import csv, random, json, math, statistics
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parent
with (ROOT/'elenco.csv').open(encoding='utf8') as f:
    CAST = list(csv.DictReader(f,delimiter=';'))
with (ROOT/'perfis.csv').open(encoding='utf8') as f:
    profiles={p['nome']:p for p in csv.DictReader(f,delimiter=';')}
for row in CAST:
    row.update(profiles[row['nome']])
HOUSES = ['Valença','Varela','Monteiro','Salles','Prado']
CASH = [38,420,25,90,60]
# Referências ao índice no elenco inicial
PARENTS = {1:[0],2:[0],3:[1],4:[1],5:[2],8:[6,7],9:[6,7],10:[6,7],11:[8],
           13:[12],14:[13],15:[13],16:[13],17:[12],19:[18],21:[19,20],22:[19,20],
           23:[18],25:[24],26:[24],27:[25],28:[25],29:[26]}
# Pesos de trabalho, encontro, mutirão e assembleia
WEIGHTS = dict(segurança=[4,1,1,1],prestígio=[3,3,1,2],poder=[2,1,1,4],
               tradição=[1,2,3,2],vínculo=[1,4,2,1],justiça=[1,1,3,3],autonomia=[3,1,2,1])
ACTIONS=['trabalho','encontro','mutirão','assembleia']
def init(seed=10):
    people={}
    r=random.Random(seed)
    for i,row in enumerate(CAST):
        parents=[people[CAST[k]['nome']] for k in PARENTS.get(i,[])]
        base=statistics.mean(p['sono'] for p in parents) if parents else r.betavariate(2,2)
        people[row['nome']]=dict(row,casa=HOUSES[i//6],idade=int(row['idade']),
            sono=round(min(1,max(0,base+r.gauss(0,.13))),3),energia=70,
            confiança=3,memória=0,pressão=0,limiar=r.expovariate(1),espera=0)
    return dict(version=1,seed=seed,dia=0,caixa=dict(zip(HOUSES,CASH)),pessoas=people,
                fundo=0,urna={},resultado=None,log=[])
def step(s,mode='lite',memory=True,faith=True):
    assert mode in ('lite','deep') and s['version']==1
    s['dia']+=1
    d=s['dia']
    pop=s['pessoas']
    before={k:p.copy() for k,p in pop.items()}
    for name,p in pop.items():
        q=before[p['alvo']]
        house=p['casa']
        cash=s['caixa'][house]
        r=random.Random(f"{s['seed']}/{name}/{d}")
        adult=p['idade']>=18
        same=int(faith and p['fé']==q['fé']!='livre')
        u=list(WEIGHTS[p['drive']])
        u[1]+=.18*(int(p['iniciativa'])-3)
        u[0]+=.18*(int(p['cautela'])-3)
        u[0]+=3*(cash<40)
        u[1]+=p['confiança']/4
        u[2]+=same*2
        if not adult:
            u[0]=u[3]=-100
        # Ruído noturno da estação. Relógio de desejo por contato.
        p['energia']=min(100,p['energia']+30-(15 if d%3==0 else 5)*p['sono'])
        if mode=='deep':
            t=p['espera']
            p['pressão']+=(((t+1)/4)**1.6-(t/4)**1.6)*math.exp(.12*u[1])
            p['espera']+=1
            u[1]+=3*(p['pressão']>=p['limiar'])+memory*p['memória']
            u[3]+=memory*int(q['memória']>0)
        noise=.28 if mode=='lite' else 1.15
        scores=[x+r.uniform(-noise,noise) for x in u]
        choice=max(range(4),key=scores.__getitem__)
        action=ACTIONS[choice]
        delta=0
        if p['energia']<35:
            action='descanso'
            p['energia']=min(100,p['energia']+34)
        else:
            p['energia']-=[34,22,28,26][choice]
            if choice==0:
                delta=9
            if choice==1:
                response=1 if r.random()<.42+.04*q['confiança']+.08*same else -1
                p['confiança']=max(-5,min(8,p['confiança']+response))
                p['memória']=max(-2,min(2,.7*p['memória']+response))
                p.update(pressão=0,espera=0,limiar=r.expovariate(1))
                action+=' · '+('acolhida' if response>0 else 'recusa')
            if choice==2 and adult and cash>=2:
                delta=-2
                s['fundo']+=2
            if choice==3 and d<=7:
                s['urna'][name]=int(p['drive'] in ['justiça','vínculo','tradição'] or
                    (p['confiança']>=4 and q['drive']=='justiça') or cash<20)
        s['caixa'][house]+=delta
        s['log'].append(dict(dia=d,nome=name,alvo=p['alvo'],ação=action,modo=mode,
            pontos=[round(x,2) for x in scores],saldo=delta,energia=round(p['energia']),confiança=p['confiança']))
    if d==7:
        votes=list(s['urna'].values())
        s['resultado']='cooperativa' if sum(votes)>len(votes)/2 else ('concessão' if sum(votes)<len(votes)/2 else 'adiamento')
    for h in HOUSES:
        cost=10 if s['resultado']=='cooperativa' else 12
        s['caixa'][h]=max(0,s['caixa'][h]-cost)
    return s
def run(seed,mode,days=14,**opts):
    s=init(seed)
    for _ in range(days):
        step(s,mode,**opts)
    return s
if __name__=='__main__':
    import sys
    mode=sys.argv[1] if len(sys.argv)>1 else 'deep'
    s=run(int(sys.argv[2]) if len(sys.argv)>2 else 10,mode)
    print(json.dumps(s,ensure_ascii=False,indent=2))
