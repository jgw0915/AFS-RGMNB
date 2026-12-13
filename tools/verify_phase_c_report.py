"""Read-only checks on the published or locally regenerated Phase C workbook."""
from pathlib import Path
import argparse
import csv
import hashlib
import math
from statistics import mean,pstdev
import sys
from zipfile import ZipFile
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.generate_phase_c_excel import FILE,TITLES
from scripts.phase_c_report import unpack


def verify(folder,recalculated=None):
    payload=unpack(folder/"manifest.json")
    path=folder/FILE
    book=load_workbook(path,data_only=True)
    raw=load_workbook(path)
    other=load_workbook(recalculated,data_only=True) if recalculated else None
    assert book.sheetnames==[f"{i:02d}_{s}" for i,s in enumerate(TITLES,1)] and not raw._external_links
    count=0
    def eq(x,y):
        nonlocal count
        count+=1
        if x==y:
            return
        assert isinstance(x,(int,float)) and isinstance(y,(int,float)) and math.isclose(x,y,abs_tol=1e-11),(x,y)
    def cells(i,r,col,values):
        for j,x in enumerate(values):
            eq(book.worksheets[i-1].cell(r,col+j).value,x)
    batches={}
    matched={}
    detail=[]
    for item in payload["records"]:
        if not item["record"]:
            continue
        job=item["job"]
        valid=not item["record"]["resumed"]
        group=tuple(job[k] for k in ("dataset","stage","level"))
        outcomes=item["record"]["result"]["outcomes"]
        for m,values in sorted(outcomes.items()):
            batches.setdefault(group+(m,),[]).append((values,valid))
            detail.append((job,m,values,valid))
            if m!="P05" and "P05" in outcomes:
                matched.setdefault(group+(m,),[]).append((outcomes["P05"],values,valid))
    def avg(k):
        return mean(x["accuracy"] for x,_ in batches[k])
    def timing(k):
        return [x["build_s"] for x,ok in batches[k] if ok]
    def name(k):
        return "20News" if k[0]=="20news" else "LSU"
    def stat(x):
        return [mean(x),pstdev(x)] if x else [None,None]
    for i,letter in ((4,"B"),(5,"P")):
        for r,k in enumerate(sorted(k for k in batches if k[-1][0]==letter),6):
            x=batches[k]
            time=timing(k)
            cells(i,r,2,[name(k),k[1],k[2]])
            cells(i,r,6,[len(x),avg(k),100*pstdev(v["accuracy"] for v,_ in x),len(time),*stat(time)])
    for r,k in enumerate(sorted(matched),6):
        deltas=[100*(x["accuracy"]-y["accuracy"]) for x,y,_ in matched[k]]
        times=[x["build_s"]-y["build_s"] for x,y,ok in matched[k] if ok]
        cells(6,r,6,[len(deltas),*stat(deltas),sum(d>0 for d in deltas),deltas.count(0),
                     sum(d<0 for d in deltas),len(times),*stat(times)])
    for r,(j,m,values,ok) in enumerate(detail,6):
        cells(9,r,5,[j["unit"],j["seed"],m,values["width"],values["G"]])
        cells(9,r,14,[values["search"],values["accuracy"],values["evaluations"]])
        cells(9,r,24,[values["build_s"],values["predict_s"],"納入" if ok else "排除",j["id"],j["env"]["commit"]])
    panel=sorted(k[:3] for k in batches if k[-1]=="P05")
    for r,group in enumerate(panel,8):
        a,b,x=[avg(group+(m,)) for m in ("B01","B02","P05")]
        cells(1,r,4,[a,b,x,100*(x-a),100*(x-b)])
        cells(1,r,9,["是" if x>y else "平手" if x==y else "否" for y in (a,b)])
    assert len(raw.worksheets[0]._charts)==(2 if panel else 0)
    formulas=0
    for i,s in enumerate(raw):
        assert s.print_area and s.freeze_panes
        if i in range(1,9) and s.max_row>6 and i!=2:
            assert s.auto_filter.ref
        for row in s:
            for c in row:
                assert c.data_type!="e"
                if c.data_type=="f":
                    formulas+=1
                    assert "#REF!" not in c.value
                    if other:
                        eq(book.worksheets[i][c.coordinate].value,other.worksheets[i][c.coordinate].value)
        for chart in s._charts:
            for series in chart.series:
                for ref in (series.cat.strRef or series.cat.numRef,series.val.numRef):
                    tab,addr=ref.f.split("!")
                    assert tab.strip("'")==s.title
                    a,b,c,d=range_boundaries(addr)
                    assert a==c and b==8 and d==7+min(6,len(panel))
                    for r in range(b,d+1):
                        assert book.worksheets[i].cell(r,a).value is not None
    assert formulas==2*len(panel)
    if detail:
        with (folder/"results.csv").open(encoding="utf8") as f:
            rows=list(csv.DictReader(f))
        assert len(rows)==len(detail)
        for x,(job,arm,v,ok) in zip(rows,detail,strict=True):
            assert (x["id"],x["method"])==(job["id"],arm)
            for field in ("accuracy","search","build_s","predict_s"):
                eq(float(x[field]),v[field])
    with ZipFile(path) as z:
        assert z.testzip() is None
        for f in z.namelist():
            assert not any(x in z.read(f).lower() for x in (b"file://",b":\\users",b'targetmode="external"',b"#ref!"))
    print(path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),len(detail),"rows",
          count,"comparisons",formulas,"formulas")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path)
    p.add_argument("--recalculated",type=Path)
    a=p.parse_args()
    verify(a.folder,a.recalculated)
