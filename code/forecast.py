"""Rolling, out-of-time estimate of qualifying outcomes per $100."""
from collections import defaultdict
from statistics import mean, median
from math import log1p, expm1
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline


def backtest(cases):
    records = []
    for c in cases:
        for m in c["metrics"]:
            if m["qualifying_outcomes"] is None or not m["spend_usd"]:
                continue
            features = dict(campaign=c["brand"], ad=m["ad_variant_id"],
                            region=m["region"], channel=m["channel"], event=c["event"],
                            format=m["media"]["kind"])
            records.append((c["date"], features, 100*m["qualifying_outcomes"]/m["spend_usd"], m))
    errors, baseline = [], []
    for day in sorted({d for d,*_ in records}):
        train = [row for row in records if row[0]<day]
        if len(train)<50:
            continue
        history = defaultdict(list)
        for _,x,y,_ in train:
            history[x["campaign"], x["event"]].append(y)
        test = [row for row in records if row[0]==day and
                len(history[row[1]["campaign"],row[1]["event"]])>=3]
        if not test:
            continue
        model = make_pipeline(DictVectorizer(), Ridge(alpha=2,solver="lsqr"))
        model.fit([x for _,x,_,_ in train],[log1p(y) for _,_,y,_ in train])
        for (_,x,y,m), pred in zip(test,model.predict([r[1] for r in test])):
            rate = max(0,expm1(pred))
            base = median(history[x["campaign"],x["event"]])
            m.update(prediction=round(rate,3), baseline=round(base,3))
            errors.append(abs(rate-y))
            baseline.append(abs(base-y))
    return dict(n=len(errors), model=round(mean(errors),3) if errors else None,
                baseline=round(mean(baseline),3) if baseline else None)
