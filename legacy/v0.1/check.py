from lab import *
def test():
    a=init()
    assert len(a['pessoas'])==30 and len(a['caixa'])==5
    for p in a['pessoas'].values():
        assert p['alvo'] in a['pessoas'] and p['drive'] in WEIGHTS
    for mode in ('lite','deep'):
        assert run(8,mode)==run(8,mode)
    for mode in ('lite','deep','lite'):
        b=json.loads(json.dumps(a))
        assert step(a,mode)==step(b,mode)
    for p in a['pessoas'].values():
        p['fé']={'Sino':'X','Maré':'Y','livre':'livre'}[p['fé']]
    assert step(a,'deep')['log']==step(b,'deep')['log']
    print('Elenco, replay, troca de modo, simetria entre credos OK')
    for label,mode,opts in [('Lite','lite',{}),('Deep','deep',{}),('Deep sem memória recente','deep',{'memory':False}),('Deep sem afinidade religiosa','deep',{'faith':False})]:
        dist=Counter()
        outcomes=Counter()
        for seed in range(50):
            s=run(seed,mode,**opts)
            assert len(s['log'])==420 and min(s['caixa'].values())>=0
            assert all(0<=p['energia']<=100 for p in s['pessoas'].values())
            assert all(s['pessoas'][n]['idade']>=18 for n in s['urna'])
            dist.update(x['ação'].split(' ·')[0] for x in s['log'])
            outcomes[s['resultado']]+=1
        print(label,dict(dist),dict(outcomes))
if __name__=='__main__': test()
