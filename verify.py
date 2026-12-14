"""Offline replay of saved decisions and temporal summaries."""
import csv, hashlib, itertools, json, math
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
e=base/"evidence"
def rows(p):
    with p.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
def j(name):return json.loads((e/name).read_text(encoding="utf-8"))
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
manifest=rows(base/"provenance.csv")
assert {r["file"] for r in manifest}|{"provenance.csv"}=={p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()}
for r in manifest:assert sha(base/r["file"])==r["export_sha256"],r["file"]
reg=j("analysis-registration.json")
c=reg["clients"]; families=reg["families"]; metrics=reg["metrics"]
g=rows(e/"per-group-effects.csv");time=rows(e/"session-timeline.csv")
assert len(g)==len({r["pair_id"] for r in g})==1000
assert len(time)==len({r["run_id"] for r in time})==10000
last=-1
for i,r in enumerate(time):
    a,b=int(r["start_offset_ns"]),int(r["stop_offset_ns"])
    assert a>last and b>a and int(r["attempt_order"])==i
    last=b
for i,r in enumerate(g):
    chunk=time[i*10:i*10+10]
    assert {x["pair_id"] for x in chunk}=={r["pair_id"]}
    assert {(x["client"],x["condition"]) for x in chunk}==set(itertools.product(c,["normal","allocation-high"]))
ix=[int(r["pair_id"].rsplit("-g",1)[1])-1 for r in g]
assert sorted(ix)==list(range(1000))
b={(x["family"],x["target"],x["seed"]):x for x in j("model-bindings.json")["models"]}
assert len(b)==300
p=np.load(e/"test-scores.npz",allow_pickle=False)["probabilities"]
assert p.shape==(2,5,30,1000,5,2)
assert np.load(e/"calibration-scores.npz",allow_pickle=False)["probabilities"].shape==(2,5,30,1000)
rates={(x["family"],x["target"],x["client"],x["metric"]):float(x["mean"]) for x in rows(e/"per-client-rates.csv")}
d=np.empty((1000,30,2,5,2))
for fi,f in enumerate(families):
    for ti,t in enumerate(c):
        th=[]
        for s in range(2026112300,2026112330):
            entry=b[f,t,s]; v=entry["source_threshold"]
            assert v.hex()==entry["threshold_hex"]
            assert hashlib.sha256(json.dumps(v.hex()).encode()).hexdigest()==entry["threshold_sha256"]
            th.append(v)
        a=(p[fi,ti]>np.array(th)[:,None,None,None]).astype(float)
        for ci,k in enumerate(c):
            for mi,m in enumerate(metrics):
                assert abs(a[:,:,ci,mi].mean()-rates[f,t,k,m])<1e-12
        d[:,:,fi,ti,:]=(a[:,:,ti,:]-np.delete(a,ti,axis=2).mean(axis=2))[:,ix,:].transpose(1,0,2)
        for mi,m in enumerate(metrics):
            np.testing.assert_allclose(d[:,:,fi,ti,mi].mean(axis=1),[float(r[f"{f}/{t}/{m}"]) for r in g],atol=1e-12,rtol=0)
tests=rows(e/"confirmatory-tests.csv"); spec=j("protocol.json")["primary"]
assert [r["endpoint"] for r in tests]==spec["endpoints"]
pv=[]
for r in tests:
    f,t,_=r["endpoint"].split("/")
    x=d[:,:,families.index(f),c.index(t),0].mean(axis=1)
    logs=[np.log1p(sign*gamma*x).sum() for sign in (-1,1) for gamma in spec["gammas"]]
    pv.append(math.exp(-max(0,np.logaddexp.reduce(logs)-math.log(len(logs)))))
    assert math.isclose(pv[-1],float(r["p_value"]),rel_tol=1e-10)
order=np.argsort(pv);q=np.empty(8)
q[order]=np.minimum(1,np.maximum.accumulate(np.asarray(pv)[order]*np.arange(8,0,-1)))
np.testing.assert_allclose(q,[float(r["holm_p"]) for r in tests],rtol=1e-10,atol=0)
intervals=rows(e/"temporal-block-sensitivity.csv")
assert len(intervals)==len({(r["family"],r["target"],r["metric"],r["block_length"]) for r in intervals})==80
directions={r["endpoint"]:int(r["expected_direction"]) for r in tests}
count=0
for r in intervals:
    f,t,m,l=(r[k] for k in ("family","target","metric","block_length"))
    assert int(r["blocks"])==1000//int(l)
    assert abs(float(r["mean"])-d[:,:,families.index(f),c.index(t),metrics.index(m)].mean())<1e-12
    endpoint=f"{f}/{t}/{m}"
    for lo,hi in [("ci95_low","ci95_high"),("crossed95_low","crossed95_high")]:
        assert -1<=float(r[lo])<=float(r[hi])<=1
        if endpoint in directions:
            assert min(float(r[k])*directions[endpoint] for k in (lo,hi))>0
            count+=1
assert count==64
print(json.dumps(dict(status="PASS",files=len(manifest),groups=len(g),sessions=len(time),predictions=p.size,holm_tests=len(tests),temporal_rows=len(intervals),pointwise_direction_checks=count,bootstrap_regenerated=False)))
