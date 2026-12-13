"""Build the meeting workbook from published tables alone. No model imports."""
import csv
from io import BytesIO
from zipfile import ZipFile
from datetime import datetime
import json
from pathlib import Path
from statistics import mean, pstdev
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as letter

R = Path(__file__).resolve().parents[1]/"reports/partial-random-mnb-velocity-study"
OLD = R.parent/"partial-random-mnb"
FILE = R/"AFS-RGMNB_部分參數隨機生成與PSO速度限制實驗報告.xlsx"
manifest = json.loads((R/"experiment_manifest.json").read_bytes())
env = manifest["environment"]
settings = manifest["settings"]
V = settings["bounds"]
cases = {a["id"]:a for a in manifest["cases"]}
if len(cases)!=84 or any(x["status"]!="complete" for x in cases.values()):
    raise ValueError("This paired report requires the complete frozen panel")
names = {"20news":"20News","lsu":"LSU Family"}
methods = dict(full="完整 MNB",fitted="子集合 MNB",total_initial="完全／初始",total_independent="完全／隨機",
               total_pso="完全／PSO",partial_initial="部分／初始",partial_independent="部分／隨機",
               partial_pso="部分／PSO",search_fitted="候選資料擬合",prior_only="僅搜尋先驗")
notes = ["Dfit 全部特徵","Dfit 三組投票","完全隨機生成 MNB","完全隨機生成 MNB","完全隨機生成 MNB",
         "部分參數隨機生成 MNB","部分參數隨機生成 MNB","部分參數隨機生成 MNB","Dsearch 擬合三組","所有條件列由 Dsearch 估計"]


def rows(key,root=R):
    with (root/(key+".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def key(x):
    return "-".join(x[k] for k in ("dataset","unit","seed"))


diag = {x["id"]:x for x in rows("velocity_diagnostics")}
timing = {x["id"]:x for x in rows("runtime_memory_comparison")}
history = rows("pso_diagnostics",OLD)
times = {(key(x),x["variant"].split("_")[0]):x for x in rows("runtime_memory_comparison",OLD)
         if x["resumed"]=="False"}
data = {}
for x in rows("experiment_results",OLD):
    m = x["method"]
    d = x["dataset"]
    arm = m.split("_")[0]
    k = key(x)
    ps = m.endswith("pso")
    t = times.get((k,arm),{}) if ps else {}
    gs = [g for g in history if key(g)==k and g["variant"]==arm+"_random"] if ps else []
    counts = [sum(int(g[f]) for g in gs) for f in ("resets","moves","redraws","coords")] if ps else [None]*4
    info = manifest["historical"][k+"-"+("partial" if arm in ("partial","prior","search") else "total")]
    data.setdefault((d,"H",m),[]).append(dict(id=k+"-H",m=m,arm=arm,info=info,k=k,n=int(x["fitness_budget"]),
        v="H",unit=int(x["unit"]),seed=int(x["seed"]),d=d,ps=ps,acc=float(x["validation_accuracy"]),
        search=float(x["search_accuracy"]),tie=float(x["tie_rate"]),it=15 if ps else None,
        ts=[float(t[f]) if t else None for f in ("feature_s","fixed_s","initialization_s","pso_inclusive_s",
            "independent_extra_s","build_s")]+[None],counts=counts,win="、".join(g["winner"] for g in gs)))
for x in rows("experiment_results"):
    k = x["id"]
    m,d,v = x["method"],x["dataset"],x["config"]
    t,g = timing[k],diag[k]
    ps = m=="pso"
    data.setdefault((d,v,m),[]).append(dict(id=k,k=key(x),d=d,m=m,arm="partial",info=cases[k],v=v,
        n=int(x["evaluations"]),unit=int(x["unit"]),seed=int(x["seed"]),ps=ps,acc=float(x["accuracy"]),
        search=float(x["search"]),tie=int(x["ties"])/int(x["n"]),it=int(x["updates"]) if ps else None,
        ts=[float(t[f]) for f in ("feature_s","fixed_s","init_s")]+[float(t["pso_s"]) if ps else None,
            float(t["random_extra_s"]) if m=="random" else None,float(x["build_s"]),float(x["predict_s"])],
        counts=[int(g[f]) for f in ("resets","moves","redraws","coords")] if ps else [None]*4,
        win="/".join(g[f] for f in ("initial","reset","accepted_redraw","accepted_clean")) if ps else ""))
for batch in data.values():
    batch.sort(key=lambda r:r["k"])
    assert len(batch)==6

buffer = BytesIO()
book = xlsxwriter.Workbook(buffer)
book.set_properties({"title":"部分參數隨機生成 MNB 與 PSO 粒子速度限制","author":"江冠緯"})
font = "Microsoft JhengHei"
navy,wine,teal,gray,blue = "#17334D","#843D51","#19766E","#EEF3F6","#467BA2"
P,S,D,I,E,F = "0.00%","0.000","+0.00;-0.00;0.00","#,##0","0.0E+00","0.00"
cache = {}


def fmt(**opts):
    k = str(opts)
    if k not in cache:
        cache[k] = book.add_format(dict({"font_name":font,"font_size":10,"font_color":navy,
                                      "valign":"vcenter"},**opts))
    return cache[k]


titles = ["研究摘要","實驗資料集","實驗參數設定","分類方法比較","速度限制實驗","PSO搜尋診斷","運算效率","完整實驗紀錄","研究結論與限制"]
sheets = [book.add_worksheet(f"{i:02d}_{name}") for i,name in enumerate(titles,1)]
widths = {}
def setup(i,caption,w,end):
    sh = sheets[i-1]
    widths[sh]=w
    sh.hide_gridlines(2)
    sh.set_zoom(80 if i in (4,5,6,7,8) else 90)
    sh.set_tab_color([wine,blue,blue,teal,teal,teal,teal,blue,wine][i-1])
    sh.set_column(0,0,2)
    for j,x in enumerate(w,1):
        sh.set_column(j,j,x)
    sh.set_row(0,6)
    sh.set_row(1,30)
    sh.write(1,1,caption,fmt(bold=True,font_size=14,bottom=2,bottom_color=wine))
    for col in range(2,len(w)+1):
        sh.write_blank(1,col,None,fmt(bottom=2,bottom_color=wine))
    sh.write(2,1,sh.name,fmt(bold=True,font_color=wine))
    sh.set_landscape()
    sh.set_paper(8)
    sh.set_margins(.3,.3,.4,.45)
    sh.center_horizontally()
    sh.set_footer("&L成大資訊管理研究所    江冠緯&R開發驗證    &P / &N")
    sh.repeat_rows(0,2)
    sh.fit_to_pages(1,1)
    sh.print_area(0,0,end-1,len(w))
    sh.freeze_panes(3,2)
    return sh


def note(sh,r,text,section=False,h=27,end=None):
    sh.set_row(r-1,h)
    sh.merge_range(r-1,1,r-1,end or len(widths[sh]),text,fmt(text_wrap=True,indent=1,
                   bg_color=navy if section else gray,font_color="white" if section else navy,
                   bold=section,font_size=11 if section else 10))


def line(sh,r,values,formats=(),head=False,h=22):
    sh.set_row(r-1,h)
    bg = navy if head else "#DFEAF3" if values[0]=="V00" else "#F5E9ED" if values[0]=="V06" else gray if r%2 else "white"
    for c,val in enumerate(values,1):
        num = formats[c-1] if c<=len(formats) else None
        form = fmt(bold=head,bg_color=bg,font_color="white" if head else navy,
                   num_format=num or "General",text_wrap=not num,align="center" if head else
                   "right" if num else "left",indent=0 if head else 1)
        if isinstance(val,tuple):
            sh.write_formula(r-1,c,"="+val[0],form,val[1])
        else:
            sh.write(r-1,c,val,form)
        if num==D:
            for op,color in ((">","#126455"),("<","#A23246")):
                sh.conditional_format(r-1,c,r-1,c,{"type":"cell","criteria":op,"value":0,
                                            "format":fmt(font_color=color,bold=True)})


def header(sh,r,labels,h=37):
    line(sh,r,labels.split("|"),head=True,h=h)


def chart(sh,cell,title,first,last,cat,series,unit,width=525,height=242,kind="column",stack=False):
    ch = book.add_chart(dict(type=kind,**({"subtype":"stacked"} if stack else {})))
    ff = {"name":font,"size":9,"color":navy}
    for idx,(name,col,color,*extra) in enumerate(series):
        opts = dict(name=name,categories=[sh.name,first-1,cat,last-1,cat],
                    values=[sh.name,first-1,col,last-1,col],fill={"color":color},border={"none":True})
        if extra:
            opts["points"]=[{"fill":{"color":z}} for z in extra[0]]
        ch.add_series(opts)
    ch.set_title({"name":title,"name_font":dict(ff,size=11,bold=True)})
    val = {"num_font":ff,"num_format":"0%" if unit=="%" else "#,##0" if unit in ("座標","次") else "0.00",
           "name":unit,"name_font":ff,"major_gridlines":{"visible":True,"line":{"color":"#DFE7ED"}}}
    if "比例" in title:
        val["max"]=1.
    cats = {"num_font":ff,"label_position":"low"}
    ch.set_y_axis(cats if kind=="bar" else val)
    ch.set_x_axis(val if kind=="bar" else cats)
    ch.set_legend({"position":"bottom","font":ff} if len(series)>1 else {"none":True})
    ch.set_size({"width":width,"height":height})
    ch.set_chartarea({"border":{"none":True}})
    sh.insert_chart(cell,ch)


log = setup(8,"每列為一個資料集、分割、種子、速度設定與分類方法的集成結果",
    [27,14,14,22,11,13,13,10,14,10,9,9,9,10,10,12,12,12]+[12]*7+[13]*4+[31,12,32,32,26,23],378)
log.fit_to_pages(4,0)
log.repeat_rows(0,5)
log.repeat_columns(0,1)
log.freeze_panes(6,5)
note(log,4,"H 為先前比較。空白代表不適用或無可比較計時。速度研究依序記初始、重新生成、重抽後移動、未重抽移動的勝出次數。",h=34,end=9)
labels = ("實驗編號|資料集|方法版本|分類方法|速度代碼|下限|上限|單元|外層池雜湊|種子|成員|特徵數|粒子數|更新上限|更新總輪數|評估次數|搜尋正確率|驗證正確率|"
          "特徵秒|固定列秒|生成秒|PSO 秒|隨機加測秒|建構秒|預測秒|重新生成數|移動嘗試數|重抽數|速度座標數|勝出來源|狀態|收據 SHA256|設定 SHA256|程式版本|投票平手率")
header(log,6,labels,45)
ranges={}
r=7
for key3,group in sorted(data.items()):
    ranges[key3]=r
    for z in group:
        m = z["m"]
        isold = z["v"]=="H"
        meta = z["info"]
        ps = z["ps"]
        bounds = V["V00" if isold else z["v"]] if ps else [None,None]
        label=methods[m] if isold else dict(initial="初始最佳",random="等預算隨機",pso="PSO")[m]
        source = cases[z["k"]+"-V00"]["sources"]["training_index_archive"]
        line(log,r,[z["id"],names[z["d"]],z["arm"],label,z["v"],*bounds,z["unit"],source[:12],z["seed"],
             1 if m=="full" else 3,meta.get("vocabulary") if m=="full" else 128,
             50 if z["n"] and m!="prior_only" else None,5 if ps else None,z["it"],z["n"],z["search"],z["acc"],
             *z["ts"],*z["counts"],z["win"],"完成",meta["receipt"],meta["configuration"],
             meta["commit"] if isold else env["commit"],z["tie"]],
             [None]*5+[E,E,I,None,"0"]+[I]*6+[P,P]+[S]*7+[I]*4+[None]*5+[P],h=55)
        r+=1
assert r==379
log.add_table(5,1,r-2,35,{"name":"Measurements","style":None,
           "columns":[{"header":x,"header_format":fmt(bg_color=navy,font_color="white",bold=True,
                        text_wrap=True,align="center")} for x in labels.split("|")]})

def rg(key,col):
    a = ranges[key]
    return f"'{log.name}'!{col}{a}:{col}{a+5}"


def values(key,col):
    return [dict(S=z["acc"],R=z["search"],T=z["ts"][0],U=z["ts"][1],V=z["ts"][2],W=z["ts"][3],
                 X=z["ts"][4],Y=z["ts"][5],Q=z["n"],AJ=z["tie"])[col] for z in data[key]]


def avg(key,col="S",sd=False):
    x = [v for v in values(key,col) if v is not None]
    if not x:
        return None
    factor = 100 if sd and col=="S" else 1
    fn = "_xlfn.STDEV.P" if sd else "AVERAGE"
    return f"{fn}({rg(key,col)})"+("*100" if factor==100 else ""),(pstdev(x) if sd else mean(x))*factor


def diff(a,b,col="S"):
    x,y = avg(a,col),avg(b,col)
    if x is None or y is None:
        return None
    assert [z is None for z in values(a,col)]==[z is None for z in values(b,col)]
    return f"({x[0]}-{y[0]})"+("*100" if col=="S" else ""),(x[1]-y[1])*(100 if col=="S" else 1)


def results(a,b):
    pairs=list(zip(values(a,"S"),values(b,"S"),strict=True))
    counts=[sum(x>y for x,y in pairs),sum(x==y for x,y in pairs),sum(x<y for x,y in pairs)]
    return '&"/"&'.join(f'SUMPRODUCT(--({rg(a,"S")}{op}{rg(b,"S")}))' for op in ">=<"),"/".join(map(str,counts))


def sumdiag(d,v):
    batch = [diag[z["id"]] for z in data[d,v,"pso"]]
    return {k:sum(float(x[k]) for x in batch) for k in batch[0] if k!="id"}


def ratio(t,a,b):
    return t[a]/t[b] if t[b] else None


def hist(d,m):
    return d,"H",m


q = setup(4,"十種分類方法在開發驗證資料的表現",[21,14,14,14,14,14,14,14,14,12,13,30],43)
note(q,4,"完全與部分分別指完全隨機生成 MNB、部分參數隨機生成 MNB。隨機為等預算獨立搜尋。標準差採母體定義，正確率標準差與差值單位為百分點。")
header(q,5,"分類方法|20News 正確率|20News 標準差|20News 建構秒|20News 秒標準差|LSU 正確率|LSU 標準差|LSU 建構秒|LSU 秒標準差|各組例數|計時數 新聞／LSU|方法說明",45)
for i,(m,label) in enumerate(methods.items()):
    keys=[hist(d,m) for d in names]
    line(q,i+6,[label,*[avg(k,col,sd) for k in keys for col in ("S","Y") for sd in (False,True)],
               (f"COUNT({rg(keys[0],'S')})",6),"/".join(str(sum(x is not None for x in values(k,"Y"))) for k in keys),
               notes[i]],[None]+[P,F,S,S]*2+[I,None,None],h=24)
note(q,16,"空白代表沒有可比的建構計時。20News 單元 101、種子 42 的兩筆續跑只保留分類結果。完整與子集合 MNB 會在三個種子重複同一分割。")
note(q,17,"配對差異以部分參數隨機生成 MNB 的 PSO 結果減去各比較方法",True)
header(q,18,"比較方法|新聞差值|勝／和／負|建構差秒|計時對數|LSU 差值|勝／和／負|建構差秒|計時對數")
for i,m in enumerate(("total_pso","partial_initial","partial_independent","prior_only")):
    out=[methods[m]]
    for d in names:
        a,b=hist(d,"partial_pso"),hist(d,m)
        out.extend([diff(a,b),results(a,b),diff(a,b,"Y"),sum(x is not None for x in values(b,"Y"))])
    line(q,i+19,out,[None]+[D,None,S,I]*2)
colors=[blue,blue,wine,wine,wine,teal,teal,teal,"#846637","#846637"]
for cell,col,d in [("B24",2,"20News"),("G24",6,"LSU Family")]:
    chart(q,cell,d+" 各分類方法之分類正確率比較",6,15,1,[("正確率",col,blue,colors)],"%",535,275,"bar")
header(q,39,"分類方法|新聞建構秒|LSU 建構秒")
for i,r0 in enumerate((10,13)):
    line(q,i+40,[methods[list(methods)[r0-6]],*[(f"{col}{r0}",avg(hist(d,list(methods)[r0-6]),"Y")[1])
          for col,d in zip("EI",names)]],[None,S,S])
chart(q,"B42","有計時紀錄的兩種分類方法之建構時間",40,41,1,[("20News",2,blue),("LSU",3,teal)],"秒",590,190)
q.merge_range("H40:M44","計時範圍　　特徵階段的計算核心、各粒子群完整搜尋及集成建構。未計入載入資料、預測與獨立搜尋。",fmt(text_wrap=True,indent=1,bg_color=gray))
q.merge_range("H46:M50","無可比計時的分類方法未列入圖中。20News 的平均建構時間增加，LSU Family 則減少。粒子維度下降不保證總時間縮短。",fmt(text_wrap=True,indent=1,bg_color=gray))
q.print_area("A1:M52")

vsh = setup(5,"粒子速度限制與分類正確率的配對比較",[12,13,13,13,14,13,13,14,14,14,16,13,13,10,12],55)
note(vsh,4,"V00 是歷史設定重跑。V06 只允許正速度。差值以 PSO 減比較方法，單位為百分點。勝／和／負以等預算隨機搜尋為對照。每個設定均有六對。")
for j,d in enumerate(names):
    base=5+j*10
    note(vsh,base,names[d]+" 的 Dvalidation 結果",True,h=21)
    header(vsh,base+1,"編號|下限|上限|初始最佳正確率|等預算隨機正確率|PSO 正確率|標準差 百分點|較初始差值|較隨機差值|較 V00 差值|勝／和／負|PSO 秒|總建構秒|例數|狀態",42)
    for i,v in enumerate(V):
        a,b,c=( (d,v,m) for m in ("pso","initial","random") )
        line(vsh,base+2+i,[v,*V[v],avg(b),avg(c),avg(a),avg(a,"S",True),diff(a,b),diff(a,c),
                    diff(a,(d,"V00","pso")),results(a,c),avg(a,"W"),avg(a,"Y"),(f"COUNT({rg(a,'S')})",6),"完成"],
                    [None,E,E,P,P,P,F,D,D,D,None,S,S,I,None])
note(vsh,24,"V00 至 V05 的對稱上限每級增加十倍，V06 的下限為正。圖中依配置排列，最後一組與 V05 的速度方向限制不同。")
header(vsh,25,"編號|新聞正確率|LSU 正確率|新聞差值|LSU 差值|新聞秒|LSU 秒|三組比較|新聞正確率|LSU 正確率")
for i,v in enumerate(V):
    out=[v]
    for col,field in (("G","S"),("J","diff"),("M","W")):
        for j,d in enumerate(names):
            a=d,v,"pso"
            out.append((col+str(7+i+10*j),(diff(a,(d,v,"random")) if field=="diff" else avg(a,field))[1]))
    if i<3:
        idx=[0,5,6][i]
        out.extend([list(V)[idx],*[(col+str(26+idx),avg((d,list(V)[idx],"pso"))[1]) for col,d in zip("CD",names)]])
    line(vsh,i+26,out,[None,P,P,D,D,S,S,None,P,P],h=19)
for cell,title,col,unit in [("B34","速度設定與分類正確率",2,"%"),("I34","PSO 相較等預算隨機搜尋的差值",4,"百分點"),
                            ("B46","PSO 搜尋時間",6,"秒"),("I46","原設定、對稱大範圍與正速度比較",9,"%")]:
    chart(vsh,cell,title,26,28 if col==9 else 32,8 if col==9 else 1,[("20News",col,blue),("LSU",col+1,teal)],unit,575,220)
vsh.print_area("A1:P57")

gsh=setup(6,"PSO 搜尋行為與歷史最佳模型來源",[13,10,11,11,12,12,12,12,12,12,11,10,10,12,11,10,12,12],49)
note(gsh,4,"本頁為研究診斷。嚴格改善指接受移動後超越個人歷史最佳的次數。勝過新抽指最佳接受移動高於所有初始及重新生成模型的群數。")
header(gsh,5,"資料集|編號|低於下限|高於上限|速度重抽|重新生成|位置接受|位移 L2|速度餘弦|位移餘弦|嚴格改善|初始勝|重生勝|移動勝|勝過新抽|粒子群|評估次數|投票平手",42)
for j,d in enumerate(names):
    for i,v in enumerate(V):
        t=sumdiag(d,v)
        line(gsh,6+j*7+i,[names[d],v,*[ratio(t,a,"coords") for a in ("low","high","redraws")],
                ratio(t,"resets","moves"),ratio(t,"accepted","moves"),ratio(t,"l2","accepted"),
                ratio(t,"repair_cos_sum","repair_cos_n"),ratio(t,"actual_cos_sum","actual_cos_n"),
                t["strict_personal"],t["initial"],t["reset"],t["accepted_clean"]+t["accepted_redraw"],t["beats_fresh"],
                len([x for x in rows("winner_provenance") if x["id"].startswith(d) and x["id"].endswith(v)]),
                t["evaluations"],avg((d,v,"pso"),"AJ")],[None,None]+["0.0000%"]*3+[P]*2+["0.00000","0.0000","0.0000"]+[I]*7+[P])
note(gsh,20,"分母分別為速度座標及粒子移動次數。餘弦比較原速度與修復速度或正規化後實際位移。位移只計接受的位置，無接受或零向量時不計餘弦。")
note(gsh,21,"重新生成比例較低，仍須確認移動勝出與驗證正確率。下圖的模型來源合併兩資料集，每組 36 群。方向圖顯示速度修復前後的餘弦。")
header(gsh,22,"編號|新聞重抽|LSU 重抽|新聞重生|LSU 重生|新聞餘弦|LSU 餘弦|初始|重生|移動")
for i,v in enumerate(V):
    xx=[v]
    ts=[sumdiag(d,v) for d in names]
    for col,a,b in (("F","redraws","coords"),("G","resets","moves"),("J","repair_cos_sum","repair_cos_n")):
        xx.extend([(f"{col}{6+i+7*j}",ratio(t,a,b)) for j,t in enumerate(ts)])
    for col,k in zip("MNO",["initial","reset","accepted"]):
        xx.append((f"{col}{6+i}+{col}{13+i}",sum(t[k] if k!="accepted" else t["accepted_clean"]+t["accepted_redraw"] for t in ts)))
    line(gsh,i+23,xx,[None,P,P,P,P,S,S,I,I,I],h=18)
for cell,col,title,unit in [("B31",2,"粒子速度限制與速度座標重新抽取比例","%"),("K31",4,"粒子速度限制與粒子重新生成比例","%"),
                            ("B43",6,"PSO 方向保留程度","餘弦"),("K43",8,"PSO 歷史最佳模型來源","次")]:
    series=[("初始",8,blue),("重生",9,wine),("移動",10,teal)] if col==8 else [("20News",col,blue),("LSU",col+1,teal)]
    chart(gsh,cell,title,23,29,1,series,unit,570,215,stack=col==8)
gsh.print_area("A1:S54")

cost=setup(7,"模型建構時間與運算成本",[14,11,12,11,10,11,13,13,13,13,13,13,13,13,12,12],53)
note(cost,4,"單位為秒，標準差採母體定義。每列為六個案例的平均。PSO 已含固定列、快取、生成與評分。建構時間加計一次共用特徵時間與組裝，排除獨立搜尋、預測及檔案讀寫。")
header(cost,5,"資料集|編號|維度|降幅|粒子數|評估次數|特徵建構|固定條件|隨機生成|PSO 搜尋|PSO 標準差|隨機加測|總建構|建構標準差|計時數|預測",43)
for j,d in enumerate(names):
    for i,v in enumerate(V):
        a=d,v,"pso"
        line(cost,6+j*7+i,[names[d],v,int(diag[data[a][0]["id"]]["dimension"]),
            (f"1-D{6+j*7+i}/C{23+j}",1-(276 if not j else 425)/(2580 if not j else 21801)),
            settings["pso"]["n_particles"],avg(a,"Q"),*[avg(a,f) for f in "TUVW"],avg(a,"W",True),
            avg((d,v,"random"),"X"),avg(a,"Y"),avg(a,"Y",True),(f"COUNT({rg(a,'Y')})",6),
            mean(x["ts"][6] for x in data[a])],[None,None,I,P,I,I]+[S]*8+[I,S])
note(cost,20,"隨機加測只計共用初始評分後的追加搜尋。預測為 Dvalidation 投票含平手計數。各單元重用特徵建構時間，煙霧測試另計。歷史計時見第 04 頁，兩輪不可直接相減。")
note(cost,21,"工程量測只反映單一程序的歷來峰值，包含常駐資料與其他控制組。不能從搜尋維度直接推論整體記憶體節省。",True)
header(cost,22,"資料集|完全維度|部分維度|峰值 MiB|設定|新聞 PSO|LSU PSO|新聞建構|LSU 建構")
for i,v in enumerate(V):
    left=[None]*4
    if i<2:
        d=list(names)[i]
        left=[names[d],*[int(next(x["dimension"] for x in history if x["dataset"]==d and x["variant"]==arm+"_random")) for arm in ("total","partial")],
              max(float(t["peak_mib"]) for k,t in timing.items() if k.startswith(d))]
    line(cost,23+i,left+[v,*[(f"{col}{6+i+j*7}",avg((d,v,"pso"),field)[1])
                   for col,field in (("K","W"),("N","Y")) for j,d in enumerate(names)]],
         [None,I,I,F,None,S,S,S,S],h=19)
note(cost,30,f'{manifest["cpu_model"]}，{env["cores"]} 核心，{env["ram"]/2**30:.1f} GiB，Windows 11，Python {env["python"]}，NumPy {env["numpy"]}，SciPy {env["scipy"]}。單一工作程序，數值函式庫各一執行緒。')
chart(cost,"B32","完全與部分參數的搜尋維度",23,24,1,[("完全",2,wine),("部分",3,teal)],"座標",600,213)
for cell,col,title in [("J32",6,"PSO 搜尋時間"),("B44",8,"總模型建構時間")]:
    chart(cost,cell,title,23,29,5,[("20News",col,blue),("LSU",col+1,teal)],"秒",600,213)
cost.merge_range("J44:Q47","計時解讀　　各速度設定都採相同的 50 個粒子。更新上限為五輪，每例包含三個粒子群。PSO 搜尋時間包含量測方向的成本。",fmt(text_wrap=True,indent=1,bg_color=gray))
cost.merge_range("J49:Q52","分類方法是否更省時，應比較相同範圍的總建構秒數。特徵建構占主要時間，不能把共用特徵的重複計時視為獨立測量。",fmt(text_wrap=True,indent=1,bg_color=gray))
cost.print_area("A1:Q55")

ds=setup(2,"實驗來源與訓練池內的資料分割",[16,14,17,14,11,15,21,21,14,18,31],26)
note(ds,4,"完整資料特徵數指實際出現的特徵。20News 宣告欄數 83,635，LSU 的八連字理論欄數為 65,536。每次實驗只採 Dfit 可見的詞彙。")
header(ds,5,"資料集名稱|資料類型|資料筆數|完整資料特徵數|類別數|特徵值|特徵萃取|資料來源|標籤層級|資料版本|已知限制")
for j,z in enumerate([["20News","新聞文本",18828,83415,20,"整數次數","沿用詞項計數矩陣","20 Newsgroups 保存版","討論群組","保存計數版","原保留集曾經檢視，無法當作全新測試。"],
                      ["LSU Family","核酸序列",9103,64066,169,"整數次數","八連字累計次數","NCBI RefSeq LSU","科","暫定研究群體","標籤與分類版本尚待確認，暫作開發比較。"]]):
    line(ds,j+6,z,[None,None,I,I,I],h=58)
note(ds,9,"外層第 0 折訓練池內依群組隔離，目標比例為 60%、20%、20%。指紋顯示前 12 碼，完整值見 experiment_manifest.json。",True,h=35)
header(ds,10,"資料集|單元|外層索引|Dfit 筆數|Dsearch 筆數|驗證筆數|Dfit 詞彙數|三區類別涵蓋|群組隔離|分割指紋|各區最少類別筆數")
for j,d in enumerate(names):
    for i,u in enumerate((101,102)):
        ca=cases[f"{d}-{u}-42-V00"]
        line(ds,11+j*2+i,[names[d],u,ca["sources"]["training_index_archive"][:12],*ca["roles"]["rows"],ca["roles"]["vocabulary"],
              "全部類別" if min(ca["minimum_counts"]) else "缺類","已核對",ca["partition"][:12],"/".join(map(str,ca["minimum_counts"]))],
              [None,I,None,I,I,I,I],h=44)
for i,msg in enumerate(["Dfit 用於建立詞彙、監督式特徵評分及擬合候選分類模型。每輪先完成特徵子集合的選取，最後一輪保留三組。",
    "候選搜尋資料 Dsearch 決定候選子集合，估計未抽中類別的條件機率，同時提供 PSO 適應值。搜尋正確率不能獨立衡量泛化能力。",
    "Dvalidation 僅用於開發驗證，未使用 Dtest。單元 101 與 102 的訓練資料重疊，同一單元的三個種子沿用相同分割。",
    "完全隨機生成 MNB 搜尋全部類別先驗機率與所有類別條件特徵機率。部分參數隨機生成 MNB 保留所有先驗機率，只搜尋兩個類別的條件列。",
    "其餘類別以 Dsearch 的子集合詞頻加一平滑，分母為該類別在同一子集合的總次數加 128。類別配對與固定列在同一粒子群中保持不變。"]):
    note(ds,16+2*i,msg,h=36)

pr=setup(3,"固定實驗參數與速度限制的比較",[29,22,22,24,28,30,23],56)
note(pr,4,"表 A　共通實驗參數",True,h=21)
header(pr,5,"參數名稱|數學符號|設定值|參數用途|設定依據")
a=settings["adaptive"]
p=settings["pso"]
for i,(name,symbol,val,purpose) in enumerate([
    ("集成成員數","G",a["n_groups"],"保留子集合數"),("每組候選數","L",a["candidates_per_group"],"候選比較"),
    ("子集合大小","m",a["subspace_size"],"選取特徵數"),("特徵迭代上限","Tmax",a["tmax"],"限制迭代"),
    ("粒子數","Np",p["n_particles"],"群體大小"),("更新上限","Imax",p["max_iterations"],"限制搜尋"),
    ("平滑常數","α",a["alpha"],"保留正機率"),("初始混合比例","ε",a["epsilon"],"特徵抽樣"),
    ("特徵權重門檻","C₀",a["c0"],"更新抽樣權重"),("收斂容許差","δq",a["delta_q"],"比較抽樣權重"),
    ("連續收斂次數","Rq",a["rq"],"特徵停止規則"),("慣性權重","w",settings["w"],"保留既有速度"),
    ("認知係數","c₁",p["c1"],"個人最佳方向"),("社會係數","c₂",p["c2"],"群體最佳方向"),
    ("隨機類別數","|A|",settings["randomized_classes"],"等機率不放回抽取"),
    ("固定條件機率資料","Dsearch",settings["fixed_source"],"估計其餘類別"),
    ("抽樣程序與種子","特徵",settings["sampler"]+" / "+str(settings["feature_seed"]),"共用子集合"),
    ("配對種子","粒子群","42、43、44","重現初始化")]):
    line(pr,6+i,[name,symbol,val,purpose,"老師建議，抽法待議" if i==14 else "老師建議" if i==15 else "既有開發設定"],h=19)
note(pr,24,"表 B　粒子速度限制實驗配置",True,h=21)
header(pr,25,"實驗編號|速度下限|速度上限|是否對稱|上限相對原設定倍數|實驗目的|實驗狀態")
for i,v in enumerate(V):
    line(pr,i+26,[v,*V[v],"是" if i<6 else "否",(f"D{26+i}/$D$26",V[v][1]/V["V00"][1]),
                 ["歷史基準重跑","小幅放寬","中度放寬","大幅放寬","寬對稱區間","相同上限，允許負速度","何政賢正速度區間"][i],
                 f'{sum(x["config"]==v for x in cases.values())} 例完成'],[None,E,E,None,I],h=20)
note(pr,33,"表 C　比較何政賢（2024）表 5.2，印刷頁 36。僅移用速度上下限，實作仍採本研究的重抽與重新生成規則。",True,h=25)
header(pr,34,"參數|何政賢（2024）|本研究原設定|本研究 V06|說明")
for i,(label,senior,old,new,why) in enumerate([
    ("速度下限",1e-10,-1e-5,1e-10,"移用"),("速度上限",1,1e-5,1,"移用"),
    ("位置界限","[10⁻¹⁰, 1]","(0, 1)","(0, 1)","Q07 仍待確認"),("粒子數",50,50,50,"相同"),
    ("慣性權重",.9,.9,.9,"相同"),("認知與社會係數",2,1.4,1.4,"維持原設定"),
    ("更新上限",100,5,5,"維持原設定"),("正規化","未核實程式","機率分塊","機率分塊","三塊分別正規化"),
    ("模型類型","二類別 TRENB","多類別 MNB","多類別 MNB","非原方法重現")]):
    line(pr,35+i,[label,senior,old,new,why],[None,E,E,E] if i<2 else [],h=21)
note(pr,44,"表 D　執行規劃。兩筆 V06 先導案例計入排程。單一程序依序執行，V00 重跑補足診斷。",True,h=23)
header(pr,45,"資料集數|各資料集單元數|種子數|預定案例|完成|失敗|待執行")
line(pr,46,[2,2,3,("B46*C46*D46*COUNTA(B26:B32)",len(rows("experiment_schedule"))),
          ('COUNTIF(\'08_完整實驗紀錄\'!E7:E378,"PSO")',len(cases)),0,("E46-F46-G46",0)],[I]*7)
header(pr,48,"累計執行秒|原執行預算秒|工作程序|略過案例|續作時間限制")
line(pr,49,[manifest["elapsed_s"],settings["budget_s"],settings["workers"],0,"已解除，無待執行案例"],[S,I,I,I])
pr.print_area("A1:H49")

summary=setup(1,"高維度資料分類之隨機生成多項式簡易貝氏集成方法",[17,15,15,14,14,14,15,14,14,14,14,15],39)
note(summary,4,f'研究生　江冠緯　　　　指導教授　翁慈宗 教授　　　　報告日期　{datetime.now():%Y-%m-%d}　　　　速度研究版本　{env["commit"][:12]}')
note(summary,5,"研究問題為部分參數隨機生成能否提高分類正確率，以及放寬粒子速度限制後，PSO 能否勝過等預算獨立隨機搜尋。結果只用於開發驗證，未進行第四章正式測試。",h=35)
note(summary,6,"原方法與修正方法的 PSO 比較　　建構時間以秒計，差值為部分減完全，正確率差以百分點計",True,h=22)
header(summary,7,"資料集|完全正確率|部分正確率|正確率差|完全秒|部分秒|維度減幅|完全重生|部分重生|部分重抽|建構差秒|計時對數")
for j,d in enumerate(names):
    x,y=hist(d,"total_pso"),hist(d,"partial_pso")
    def pooled(k,num,den):
        return sum(z["counts"][num] for z in data[k])/sum(z["counts"][den] for z in data[k])
    line(summary,8+j,[names[d],avg(x),avg(y),diff(y,x),avg(x,"Y"),avg(y,"Y"),
         (f"'{cost.name}'!E{6+7*j}",1-sumdiag(d,"V00")["dimension"]/6/(2580 if j==0 else 21801)),
         pooled(x,0,1),pooled(y,0,1),pooled(y,2,3),diff(y,x,"Y"),(f"COUNT({rg(y,'Y')})",sum(z is not None for z in values(y,"Y")))],
         [None,P,P,D,S,S,P,P,P,P,S,I])
chart(summary,"B11","開發驗證分類正確率",8,9,1,[("完全",2,wine),("部分",3,teal)],"%",540,214)
chart(summary,"H11","總模型建構時間",8,9,1,[("完全",5,wine),("部分",6,teal)],"秒",540,214)
note(summary,22,f"速度限制研究已完成 {len(cases)} 例。V00 為原設定，V05 為正負 1，V06 採何政賢（2024）的正速度區間。",True,h=24)
header(summary,23,"資料集|V00|V05|V06|較 V00|較 V05|較隨機|勝／和／負|V06 秒|僅先驗|較僅先驗|例數")
for j,d in enumerate(names):
    a,b,c=((d,v,"pso") for v in ("V00","V05","V06"))
    rnd=d,"V06","random"
    prior=hist(d,"prior_only")
    line(summary,24+j,[names[d],avg(a),avg(b),avg(c),diff(c,a),diff(c,b),diff(c,rnd),results(c,rnd),
         avg(c,"Y"),avg(prior),diff(c,prior),len(data[c])],[None,P,P,P,D,D,D,None,S,P,D,I])
chart(summary,"B27","不同速度設定的驗證正確率",24,25,1,[("V00",2,blue),("V05",3,wine),("V06",4,teal)],"%",530,223)
def aside(r,text):
    summary.merge_range(r-1,7,r+1,12,text,fmt(text_wrap=True,bg_color=gray,indent=1))
aside(27,"正確率差以百分點計。勝／和／負比較 V06 與等預算隨機搜尋，秒數為 V06 總建構時間。")
aside(31,"V06 在兩資料集平均均高於 V00，但只在新聞資料穩定勝過隨機搜尋。LSU 的 V05 移動全數遭拒，分類改善不能歸功於方向移動。")
aside(35,"只隨機搜尋類別先驗機率的平均正確率仍較高。建議先釐清移動的貢獻，再決定是否增加迭代次數。")

last=setup(9,"研究結論、限制與待討論事項",[20]*8,38)
sections=[
("一、已完成研究成果",["保留全部類別先驗機率，僅搜尋兩類的類別條件特徵機率。其餘列以候選搜尋資料估計。數值測試涵蓋機率正規化、速度重抽、重新生成、固定列與重現性。",
 f"兩組資料各以兩個單元及三個種子比較七組粒子速度限制。完成 {len(cases)} 例，無遺漏。V00 與先前結果逐例核對。"]),
("二、分類效能與運算效率",[
 f'{names[d]} 的平均分類正確率由 {avg(hist(d,"total_pso"))[1]:.2%} 提高至 {avg(hist(d,"partial_pso"))[1]:.2%}，歷史平均建構時間由 {avg(hist(d,"total_pso"),"Y")[1]:.3f} 秒變為 {avg(hist(d,"partial_pso"),"Y")[1]:.3f} 秒。V06 較 V00、V05 各差 {diff((d,"V06","pso"),(d,"V00","pso"))[1]:+.2f}、{diff((d,"V06","pso"),(d,"V05","pso"))[1]:+.2f} 百分點。' for d in names]+[
 "V06 在兩資料集平均均勝過初始最佳。相較等預算隨機搜尋，新聞六例皆勝，LSU 僅兩勝。各速度設定的平均建構時間接近，分割共用特徵計時且執行順序固定。"]),
("三、PSO 搜尋行為觀察",["原速度限制下超過九成七的速度座標須重抽。放寬對稱界限降低重抽，但 V03 至 V05 所有粒子移動均觸發重新生成。V05 的歷史最佳只來自初始或重新生成。",
 "V06 的修復速度幾乎與原速度同向，正規化後的實際位移卻未保留同等方向。移動能在搜尋資料勝過新抽樣本，尚無法判定認知與社會項對驗證表現的個別貢獻。"]),
("四、目前研究限制",["分割重疊，LSU 科別資料暫定，Dsearch 同時估計條件列及評分。更新上限僅五輪，未進行 Dtest 評估。Q07 的嚴格開區間與整粒重生、均勻抽取兩類的方式均待確認。"]),
("五、建議與老師討論事項",["是否保留隨機兩類，或深入研究僅搜尋先驗機率的分類方法？是否接受正速度區間，或另行比較速度限制與位置越界處理？建議先固定其他參數，分別測試學習係數與迭代上限。",
 "第三章可修訂候選搜尋資料角色、粒子向量、固定列估計及速度界限。第四章另訂獨立評估，保留分類正確率與執行時間兩項主要指標。"]),
("六、參考來源與研究版本",["何政賢（2024）。《以粒子群最佳化方法優化應用於二類別資料之隨機集成演算法》。國立成功大學碩士論文，表 5.2，頁 36。https://nckur.lib.ncku.edu.tw/handle/987654321/315615",
 "12 月 11 日原稿對應 total-random-mnb-v1.0。修正方法為 partial-random-mnb-v1.0。V00 至 V06 執行版本 "+env["commit"],
 "配置見 configs/experiments/velocity.json。研究資料夾 reports/partial-random-mnb-velocity-study/ 收錄 experiment_manifest.json、paired_comparisons.csv、research_findings.md 與 evidence_index.md。"])]
r=4
for topic,paragraphs in sections:
    note(last,r,topic,True,h=24)
    r+=1
    for para in paragraphs:
        note(last,r,para,h=41)
        r+=1
    r+=1
last.print_area(0,0,r-2,8)
book.close()
# Excel calculation preferences. Keep XlsxWriter's chart and formula caches intact.
with ZipFile(buffer) as source, ZipFile(FILE, "w") as output:
    for part in source.infolist():
        content = source.read(part)
        if part.filename == "xl/workbook.xml":
            content = content.replace(b"<calcPr ", b'<calcPr calcMode="autoNoTable" iterate="1" '
                                      b'iterateCount="100" iterateDelta="0.001" ', 1)
        output.writestr(part,content)
print(FILE.name,FILE.stat().st_size)
