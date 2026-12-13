"""Cross-check cells against the two published case tables and optional Excel recalc."""
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import mean, pstdev
import sys
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries

root = Path(__file__).resolve().parents[1]/"reports/partial-random-mnb-velocity-study"
old = root.parent/"partial-random-mnb"
path = next(root.glob("AFS-*.xlsx"))
book = load_workbook(path, data_only=True)
raw = load_workbook(path)
other = load_workbook(sys.argv[1],data_only=True) if len(sys.argv)>1 else None
checked = 0


def check(x,y):
    global checked
    assert (x==y or isinstance(x,(float,int)) and isinstance(y,(float,int)) and
            isclose(x,y,abs_tol=1e-11,rel_tol=1e-11)),(x,y)
    checked+=1


def read(name,parent=root):
    with (parent/(name+".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def values(batch,field):
    return [float(x[field]) for x in batch]


def stats(x):
    return mean(x),pstdev(x)


def cells(index,row,col,expected):
    for offset,v in enumerate(expected):
        check(book.worksheets[index-1].cell(row,col+offset).value,v)


def wtl(x,y):
    pairs=list(zip(x,y,strict=True))
    return "/".join(map(str,[sum(a>b for a,b in pairs),sum(a==b for a,b in pairs),sum(a<b for a,b in pairs)]))


assert [x.split("_",1)[1] for x in raw.sheetnames]==[
    "研究摘要","實驗資料集","實驗參數設定","分類方法比較","速度限制實驗","PSO搜尋診斷","運算效率","完整實驗紀錄","研究結論與限制"]
assert not raw._external_links
assert [len(s._charts) for s in raw]==[3,0,0,3,4,4,3,0,0]
log=book.worksheets[7]
assert log.freeze_panes and log.tables["Measurements"].autoFilter.ref=="B6:AJ378"
formula_count=0
for i,s in enumerate(raw):
    assert s.print_area and s.freeze_panes
    for row in s:
        for c in row:
            if c.data_type=="f":
                formula_count+=1
                assert "#REF!" not in c.value
                val=book.worksheets[i][c.coordinate]
                assert val.value is not None and val.data_type!="e"
                if other:
                    check(val.value,other.worksheets[i][c.coordinate].value)
    for chart in s._charts:
        for series in chart.series:
            lens=[]
            for ref in (series.cat.strRef or series.cat.numRef,series.val.numRef):
                tab,addr=ref.f.split("!")
                assert tab.strip("'")==s.title
                a,b,c,d=range_boundaries(addr)
                assert a==c
                lens.append(d-b+1)
                for r in range(b,d+1):
                    item=book.worksheets[i].cell(r,a).value
                    assert item is not None
                    if ref is series.val.numRef:
                        assert isinstance(item,(float,int))
            assert lens[0]==lens[1]
with ZipFile(path) as f:
    assert f.testzip() is None
    for p in f.namelist():
        if p.endswith((".xml",".rels")):
            x=f.read(p).lower()
            assert not any(t in x for t in (b":\\users",b"file://",b'targetmode="external"',b"password=",b"ghp_",b"#ref!"))

cases=read("experiment_results")
times=read("runtime_memory_comparison")
diagnostics=read("velocity_diagnostics")
pairs=read("paired_comparisons")
historical=read("experiment_results",old)
oldtime=read("runtime_memory_comparison",old)
order="full fitted total_initial total_independent total_pso partial_initial partial_independent partial_pso search_fitted prior_only".split()
manifest=json.loads((root/"experiment_manifest.json").read_bytes())
assert len(set(x["id"] for x in cases))==84
assert {x["id"] for x in cases}=={x["id"] for x in read("experiment_schedule")}
assert len(cases)==252 and len(historical)==120 and len(pairs)==420
cells(3,46,2,[2,2,3,84,84,0,0])
cells(3,49,2,[manifest["elapsed_s"],1800,1,0,"已解除，無待執行案例"])
for n,dataset in enumerate(("20news","lsu")):
    h={}
    for j,method in enumerate(order):
        x=[r for r in historical if r["method"]==method and r["dataset"]==dataset]
        y=[r for r in oldtime if r["dataset"]==dataset and r["resumed"]=="False" and
            r["variant"].split("_")[0]+"_pso"==method]
        z=h[method]=values(x,"validation_accuracy")
        mu,sd=stats(z)
        cells(4,6+j,3+n*4,[mu,100*sd,*(stats(values(y,"build_s")) if y else (None,None))])
        if y:
            assert len(y)==5+n
            cells(4,40+(method=="partial_pso"),3+n,[mean(values(y,"build_s"))])
    for j,m in enumerate(("total_pso","partial_initial","partial_independent","prior_only")):
        cells(4,19+j,3+n*4,[100*(mean(h["partial_pso"])-mean(h[m])),wtl(h["partial_pso"],h[m])])
    for j in range(7):
        v=f"V0{j}"
        def group(table):
            return sorted([x for x in table if x["id"].startswith(dataset) and x["id"].endswith(v)],key=lambda x:x["id"])
        t=group(times)
        g=group(diagnostics)
        def total(field):
            return sum(values(g,field))
        def ratio(a,b):
            return total(a)/total(b) if total(b) else None
        initial,random,pso=[values([x for x in group(cases) if x["method"]==m],"accuracy")
                            for m in ("initial","random","pso")]
        assert len(pso)==len(t)==len(g)==6
        if j==0:
            assert pso==h["partial_pso"]
        mu,sd=stats(pso)
        ptime,build=[stats(values(t,k)) for k in ("pso_s","build_s")]
        cells(5,7+n*10+j,2,[v,*manifest["settings"]["bounds"][v],mean(initial),mean(random),mu,100*sd,
            *[100*(mu-mean(y)) for y in (initial,random,h["partial_pso"])],wtl(pso,random),ptime[0],build[0],6])
        cells(6,6+n*7+j,4,[*[ratio(x,"coords") for x in ("low","high","redraws")],ratio("resets","moves"),
            ratio("accepted","moves"),ratio("l2","accepted"),ratio("repair_cos_sum","repair_cos_n"),
            ratio("actual_cos_sum","actual_cos_n"),total("strict_personal"),total("initial"),total("reset"),
            total("accepted_clean")+total("accepted_redraw"),total("beats_fresh"),18,total("evaluations")])
        m=[20,169][n]
        cells(7,6+n*7+j,4,[m+256,1-(m+256)/(129*m),50,900,*[mean(values(t,f)) for f in
            ("feature_s","fixed_s","init_s")],*ptime,mean(values(t,"random_extra_s")),*build,6])
        for ref,y in (("initial",initial),("random",random),("V00",h["partial_pso"]),("prior_only",h["prior_only"])):
            for x,a,b in zip([r for r in group(pairs) if r["reference"]==ref],pso,y,strict=True):
                check(float(x["accuracy_pp"]),100*(a-b))
        if j==6:
            cells(1,24+n,5,[mu,100*(mu-mean(h["partial_pso"]))])
for i in range(7,379):
    k=log.cell(i,2).value
    assert log.cell(i,32).value=="完成"
    if k.endswith("-H"):
        m=dict(zip(["完整 MNB","子集合 MNB","完全／初始","完全／隨機","完全／PSO","部分／初始",
                    "部分／隨機","部分／PSO","候選資料擬合","僅搜尋先驗"],order))[log.cell(i,5).value]
        def matches(r):
            return "-".join(r[f] for f in ("dataset","unit","seed"))==k[:-2]
        record,=[r for r in historical if matches(r) and r["method"]==m]
        cells(8,i,17,[int(record["fitness_budget"]),float(record["search_accuracy"]),
                      float(record["validation_accuracy"])])
        clock=[x for x in oldtime if matches(x) and x["resumed"]=="False" and
               x["variant"].split("_")[0]+"_pso"==m]
        cells(8,i,25,[float(clock[0]["build_s"]) if clock else None])
        if m.endswith("pso"):
            gs=[g for g in read("pso_diagnostics",old) if matches(g) and
                g["variant"].split("_")[0]+"_pso"==m]
            cells(8,i,27,[sum(values(gs,f)) for f in ("resets","moves","redraws","coords")])
        continue
    method={"PSO":"pso","等預算隨機":"random","初始最佳":"initial"}[log.cell(i,5).value]
    x,=[x for x in cases if x["id"]==k and x["method"]==method]
    cells(8,i,17,[int(x["evaluations"]),float(x["search"]),float(x["accuracy"])])
    cells(8,i,25,[float(x["build_s"]),float(x["predict_s"])])
    g,=[x for x in diagnostics if x["id"]==k]
    cells(8,i,27,[int(g[f]) for f in ("resets","moves","redraws","coords")] if method=="pso" else [None]*4)
for pair in pairs:
    k,ref=pair["id"],pair["reference"]
    lhs,=[r for r in cases if r["id"]==k and r["method"]=="pso"]
    if ref=="prior_only":
        assert not pair["build_s"] and not pair["pso_s"]
        continue
    k2=k[:-3]+ref if ref.startswith("V") else k
    rhs,=[r for r in cases if r["id"]==k2 and r["method"]==(ref if k2==k and not ref.startswith("V") else "pso")]
    for src,dst,mult in (("accuracy","accuracy_pp",100),("search","search_pp",100),("build_s","build_s",1)):
        check(float(pair[dst]),mult*(float(lhs[src])-float(rhs[src])))
    if ref.startswith("V"):
        tm={z["id"]:float(z["pso_s"]) for z in times}
        check(float(pair["pso_s"]),tm[k]-tm[k2])
for entry in diagnostics:
    k=entry["id"]
    blocks=[x for x in read("directional_search_diagnostics") if x["id"]==k and x["block"]=="all"]
    for field in ("coords","low","high","moves","accepted","l2","actual_cos_n","repair_cos_n"):
        check(float(entry[field]),sum(values(blocks,field)))
    check(int(entry["redraws"]),int(entry["low"])+int(entry["high"]))
    check(int(entry["resets"]),int(entry["moves"])-int(entry["accepted"]))
print(sha256(path.read_bytes()).hexdigest(),path.stat().st_size,formula_count,"formulas",checked,"comparisons")
