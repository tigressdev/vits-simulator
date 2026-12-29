from lab import *
data={}
for m in ['lite','deep']:
    s=init(0)
    data[m]=[]
    for i in range(14):
        step(s,m)
        data[m].append([s['caixa'].copy(),s['resultado'],s['log'][-30:],s['fundo']])
html=(ROOT/'modelo.html').read_text()
(ROOT/'ABRIR.html').write_text(html.replace('/*DADOS*/',json.dumps([init(0)['pessoas'],data],ensure_ascii=False).replace('<','\\u003c')),encoding='utf8')
