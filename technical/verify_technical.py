import hashlib,json,ipaddress,re
from pathlib import Path
import numpy as np,joblib,sklearn
from scapy.all import IP,UDP,PcapReader
from features import extract_features
d=Path(__file__).resolve().parent
def j(p):return json.loads((d/p).read_text(encoding="utf-8"))
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
clients=["quiche","xquic","tquic","quic-go","ngtcp2"]
n=0
for row in j("samples/samples.json"):
    p=d/"samples"/row["file"];assert sha(p)==row["sha256"]
    with PcapReader(str(p)) as reader:
        for pkt in reader:
            assert IP in pkt and UDP in pkt
            assert ipaddress.ip_address(pkt[IP].src).is_loopback and ipaddress.ip_address(pkt[IP].dst).is_loopback
            assert row["server_port"] in (pkt[UDP].sport,pkt[UDP].dport)
            assert not re.search(rb"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----|authorization:\s*(bearer|basic)|/home/(ydx|guaguaji)/",bytes(pkt[UDP].payload))
            n+=1
    result=extract_features(p,row["server_port"])
    assert len(result)==94 and result.keys()==row["features"].keys()
    for key in result:
        val,ref=result[key],row["features"][key]
        assert np.isclose(val,ref,rtol=1e-12,atol=1e-12),(row["file"],key)
        if key.startswith("seq_size_") or key in ("stat_packets","stat_connections"):assert val==ref
print(json.dumps(dict(feature_status="PASS",sessions=10,fields=94,loopback_udp_packets=n)),flush=True)
assert (np.__version__,sklearn.__version__,joblib.__version__)==("1.26.3","1.6.1","1.4.2")
x=np.load(d/"test-features.npz",allow_pickle=False)["X"]
xc=np.load(d/"calibration-features.npz",allow_pickle=False)["X"]
y=np.load(d.parent/"evidence/test-scores.npz",allow_pickle=False)["probabilities"]
yc=np.load(d.parent/"evidence/calibration-scores.npz",allow_pickle=False)["probabilities"]
cal=np.array(j("calibration-clients.json"))
models=j("models.json")
for m in models:assert sha(d/"models"/m["file"])==m["model_sha256"]
bundle=joblib.load(d/"models/mixed.joblib")
errors={"test_decisions":0,"calibration_decisions":0,"probability_bitwise":0,"max_abs":0.}
for m in models:
    f=int(m["family"]!="mixed");t=clients.index(m["target"]);s=m["seed"]-2026112300
    model=joblib.load(d/"models"/m["file"])["model"] if f else bundle[m["bundle_key"]]
    assert model.random_state==m["seed"] and model.n_features_in_==94
    threshold=m["source_threshold"]
    assert threshold.hex()==m["threshold_hex"] and hashlib.sha256(json.dumps(threshold.hex()).encode()).hexdigest()==m["threshold_sha256"]
    for role,z,r in [("test",x,y[f,t,s].reshape(-1)),("calibration",xc[cal==m["target"]],yc[f,t,s])]:
        p=model.predict_proba(z)[:,1]
        errors[role+"_decisions"]+=int(np.count_nonzero((p>threshold)!=(r>threshold)))
        errors["probability_bitwise"]+=int(np.count_nonzero(p!=r))
        errors["max_abs"]=max(errors["max_abs"],float(np.max(abs(p-r))))
        np.testing.assert_allclose(p,r,atol=1e-12,rtol=0)
assert not errors["test_decisions"] and not errors["calibration_decisions"],errors
print(json.dumps(dict(model_status="PASS",models=len(models),test_scores=y.size,calibration_scores=yc.size,**errors)))
