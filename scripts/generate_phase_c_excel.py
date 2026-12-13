"""Regenerate Phase C workbook and tables from one or more disjoint verified exports."""
import argparse
from datetime import datetime
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

FILE="AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx"
TITLES="研究摘要 實驗資料集 實驗參數設定 Bagging基準比較 規模擴增結果 方法配對比較 PSO搜尋診斷 運算效率 完整實驗紀錄 研究結論與限制".split()
P="0.00%"
S="0.000"
D="+0.00;-0.00;0.00"
I="#,##0"
E="0.0E+00"
F="0.00"
NAVY="#19364F"
WINE="#843A50"
GREEN="#167260"
LIGHT="#EAF0F4"
FONT="Microsoft JhengHei"
METHODS={"B01":"一般袋裝","B01F":"一般袋裝 Dfit","B02":"卡方袋裝","B02F":"卡方袋裝 Dfit",
         "B03":"完整擬合","BAG":"另設卡方袋裝","P01":"子集合擬合","P02":"只搜尋先驗",
         "P03":"初始最佳","P04":"獨立搜尋","P05":"完整 PSO","P06":"只有慣性"}


def build(payload,t,folder):
    import xlsxwriter
    from scripts.progressive.design import PINS, STAGES, variants
    buffer=BytesIO()
    wb=xlsxwriter.Workbook(buffer,{"strings_to_formulas":False,"strings_to_urls":False})
    wb.set_properties({"author":"江冠緯","title":"規模擴增與 Bagging 比較實驗報告"})
    fmt={}
    def style(**options):
        key=str(options)
        if key not in fmt:
            fmt[key]=wb.add_format(dict({"font_name":FONT,"font_size":10,"font_color":NAVY,
                "valign":"vcenter","text_wrap":True},**options))
        return fmt[key]
    sheets=[wb.add_worksheet(f"{i:02d}_{name}") for i,name in enumerate(TITLES,1)]
    def band(sh,r,end,text,section=False,h=31):
        sh.set_row(r-1,h)
        sh.merge_range(r-1,1,r-1,end,text,style(bold=section,indent=1,font_color="white" if section else NAVY,
                       bg_color=NAVY if section else LIGHT,font_size=11 if section else 10))
    def layout(i,title,widths,n):
        sh=sheets[i-1]
        sh.hide_gridlines(2)
        sh.set_zoom(85)
        sh.set_tab_color(WINE if i in (1,10) else GREEN if i in (4,5,6) else NAVY)
        sh.set_column(0,0,2)
        for j,w in enumerate(widths,1):
            sh.set_column(j,j,w)
        sh.set_row(0,7)
        sh.set_row(1,30)
        sh.merge_range(1,1,1,min(10,len(widths)),title,style(font_size=14,bold=True,bottom=2,bottom_color=WINE))
        sh.merge_range(2,1,2,4,sh.name,style(font_color=WINE,bold=True))
        sh.set_landscape()
        sh.set_paper(8)
        sh.set_margins(.3,.3,.45,.45)
        sh.set_footer("&L成大資管所　江冠緯&R開發驗證　&P / &N")
        sh.set_default_row(20)
        sh.freeze_panes(5,3)
        sh.repeat_rows(0,4)
        sh.fit_to_pages(3 if i==9 else 1,1 if i!=9 and n<=42 else 0)
        sh.print_area(0,0,n-1,len(widths))
        if i==9:
            sh.repeat_columns(0,4)
        return sh
    def line(sh,r,vals,formats=(),head=False,h=26):
        sh.set_row(r-1,h)
        for j,value in enumerate(vals,1):
            num=formats[j-1] if j<=len(formats) else None
            f=style(bg_color=NAVY if head else LIGHT if r%2==0 else "white",
                    font_color="white" if head else NAVY,bold=head,
                    align="center" if head else "right" if num else "left",
                    num_format=num or "General",indent=0 if head else 1,text_wrap=not num)
            if isinstance(value,tuple):
                sh.write_formula(r-1,j,value[0],f,value[1])
            else:
                sh.write(r-1,j,value,f)
            if num==D:
                for symbol,color in ((">",GREEN),("<",WINE)):
                    sh.conditional_format(r-1,j,r-1,j,dict(type="cell",criteria=symbol,value=0,
                        format=style(font_color=color,bold=True)))
    def table(i,title,note,labels,widths,formats,body,h=26):
        sh=layout(i,title,widths,max(7,5+len(body)))
        band(sh,4,min(10,len(widths)),note,h=40)
        line(sh,5,labels.split("|"),head=True,h=45)
        for r,vals in enumerate(body,6):
            line(sh,r,vals,formats,h=h)
        if body:
            sh.autofilter(4,1,4+len(body),len(widths))
        else:
            band(sh,6,len(widths),"本次匯入範圍尚無適用的完成紀錄。")
        return sh
    def chart(sh,cell,title,count,items,unit):
        ch=wb.add_chart({"type":"column"})
        for label,col,color in items:
            ch.add_series(dict(name=label,categories=[sh.name,7,1,6+count,1],
                               values=[sh.name,7,col,6+count,col],fill={"color":color}))
        f=dict(name=FONT,size=9,color=NAVY)
        ch.set_title({"name":title,"name_font":dict(f,size=11,bold=True)})
        ch.set_legend({"position":"bottom","font":f})
        ch.set_y_axis({"name":unit,"name_font":f,"num_font":f,"num_format":"0%" if unit=="正確率" else "0.00",
                       "major_gridlines":{"visible":True,"line":{"color":"#E4E8ED"}}})
        ch.set_x_axis({"num_font":f,"label_position":"low"})
        ch.set_size({"width":530,"height":255})
        ch.set_chartarea({"border":{"none":True}})
        sh.insert_chart(cell,ch)
    rec=payload["records"]
    completed=sum(bool(x["record"]) for x in rec)
    smoke=payload["profile"]=="local_smoke"
    tag="本機先導驗證，實驗室伺服器全數待執行" if smoke else "開發驗證，僅統計本次匯入範圍"
    def ds(d):
        return "20News" if d=="20news" else "LSU"
    def prefix(x):
        return [ds(x["dataset"]),x["stage"],x["level"]]
    def method(label):
        return label+" "+METHODS[label]
    sums={(r["dataset"],r["stage"],r["level"],r["method"]):r for r in t["summary"]}
    keys=sorted({k[:3] for k in sums if k[-1]=="P05"})
    count=len(keys)
    sh=layout(1,"高維度資料分類之隨機生成多項式簡易貝氏集成方法",[28,13,14,14,14,14,14,14,15,14,15],max(31,26+count))
    sh.freeze_panes(7,2)
    sh.repeat_rows(0,6)
    band(sh,4,11,f"江冠緯　指導教授 翁慈宗 教授　　{datetime.now():%Y-%m-%d}　　{tag}　　所選案例完成 {completed} / {len(rec)}。")
    band(sh,5,11,"部分參數隨機生成 MNB 能否超越袋裝法？比較相同驗證樣本的平均分類正確率。差值為 P05 減基準，單位為百分點。正值表示平均較高。",True,h=36)
    bag=rec[0]["job"]["bag"]
    band(sh,6,11,f"B01 使用全部 Dfit 詞彙。B02 以卡方選出與 P05 相同數量的特徵。兩者均從 Dfit 與 Dsearch 合併的資料重抽。另設 BAG 使用 {bag['m']} 個特徵、{bag['G']} 個成員。建構秒數排除中斷續跑。",h=42)
    line(sh,7,"資料集與設定|例數|B01 正確率|B02 正確率|P05 正確率|較 B01|較 B02|勝 B01？|勝 B02？|B01 秒|P05 秒".split("|"),head=True,h=35)
    for i,key in enumerate(keys,8):
        a,b,p=[sums[key+(k,)] for k in ("B01","B02","P05")]
        delta=[100*(p["accuracy"]-z["accuracy"]) for z in (a,b)]
        line(sh,i,[ds(key[0])+" "+key[1]+" "+key[2],p["n"],a["accuracy"],b["accuracy"],p["accuracy"],
             *[(f"=(F{i}-{c}{i})*100",v) for c,v in zip("DE",delta)],
             *[("是" if x>0 else "平手" if x==0 else "否") for x in delta],a["build_s"],p["build_s"]],
             [None,I,P,P,P,D,D,None,None,S,S])
    if count:
        band(sh,8+count,11,"圖表顯示上表前六組。完整配對、速度與資源量測分列於第 06 至 09 頁。",h=24)
        chart(sh,f"B{10+count}","驗證分類正確率",min(count,6),[("一般袋裝",3,NAVY),("卡方袋裝",4,WINE),("完整 PSO",5,GREEN)],"正確率")
        chart(sh,f"G{10+count}","相對於配對基準的分類正確率差",min(count,6),[("較一般袋裝",6,NAVY),("較卡方袋裝",7,WINE)],"百分點")
    else:
        band(sh,8,11,"本次尚無完整 PSO 配對。S0 僅建立基準，請見第 04 頁。")
    datasets=[]
    for name,pins in PINS.items():
        for u,unit in pins["units"].items():
            roles=unit["roles"]
            datasets.append([ds(name),int(u),18828 if name=="20news" else 9103,83415 if name=="20news" else 64066,
                pins["classes"],*roles["rows"],roles["vocabulary"],unit["partition"]])
    table(2,"資料集規模與凍結分割","20News 沿用保存詞頻，LSU 為暫定科別的八連字計數。原始筆數與觀察特徵數為完整資料，實驗只使用外層訓練池。群組隔離且各區涵蓋所有類別。",
        "資料集|單元|原始筆數|觀察特徵|類別|Dfit|Dsearch|Dvalidation|Dfit 詞彙|分割指紋 SHA-256",
        [16,10,14,14,11,13,14,16,14,43],[None]+[I]*8+[None],datasets,48)
    params=[]
    for stage in STAGES:
        for level,v in variants(stage).items():
            selected=[r for r in rec if r["job"]["stage"]==stage and r["job"]["level"]==level]
            if selected:
                v=selected[0]["job"]["values"]
            params.append([stage,level,*[v[k] for k in ("m","G","L","Tmax","Np","Imax")],
                1e-10 if stage!="S0" else None,1. if stage!="S0" else None,len(selected),
                sum(bool(x["record"]) for x in selected),"已匯入" if selected else "未匯入"])
    table(3,"S0 至 S8 規模設定及本次完成範圍","未匯入列為預設排程。α＝1，ε＝0.05，C₀＝1，δq＝0.01，Rq＝2。V06 慣性 0.9，認知與社會係數各 1.4，P06 兩者為零。抽兩類，其他條件列由 Dsearch 估計。",
        "階段|設定|特徵 m|成員 G|候選 L|Tmax|粒子 Np|Imax|速度下限|速度上限|匯入案例|完成|狀態",
        [11,20,11,11,11,11,11,11,14,14,13,12,15],[None,None]+[I]*6+[E,E,I,I,None],params,20)
    for i,letter in ((4,"B"),(5,"P")):
        rows=[]
        for x in t["summary"]:
            if x["method"].startswith(letter):
                rows.append([*prefix(x),method(x["method"]),x["n"],x["accuracy"],100*x["accuracy_sd"],
                    x["timed"],x["build_s"],x["build_s_sd"],x["predict_s"],x["member_mean"],
                    x["union"],x["jaccard"],x["disagreement"],x["tie_rate"]])
        table(i,"袋裝法及完整擬合基準" if i==4 else "部分參數隨機生成與規模擴增結果",
             ("F 為僅 Dfit，BAG 為獨立設定，B03 為完整擬合。" if i==4 else "P01 亦為 B04。P04 共用 P05 初始粒子及評估預算。")+
             "標準差採母體定義。空白為無可比較計時或不適用。欄位為本次匯入的平均值，單例標準差為零，無法估計重複性。",
             "資料集|階段|設定|分類方法|例數|正確率|標準差 百分點|計時數|建構秒|時間標準差 秒|預測秒|成員正確率|聯集特徵數|平均 Jaccard|預測歧異率|平手率",
             [13,9,17,25,9,12,12,10,12,12,12,13,13,13,13,12],
             [None]*4+[I,P,F,I,S,S,S,P,F,P,P,P],rows)
    table(6,"完整 PSO 相對各分類方法的配對差異","在相同資料集、單元、種子與設定逐例相減。正確率差為百分點，時間差為秒，負的時間差代表 P05 較快。勝／和／負依未四捨五入的正確率計算。",
        "資料集|階段|設定|比較方法|配對數|正確率差|標準差 百分點|勝|和|負|計時數|建構秒差|秒差標準差",
        [15,10,18,26,11,13,13,9,9,9,11,14,14],[None]*4+[I,D,F,I,I,I,I,S,S],
        [[*prefix(x),method(x["against"]),*[x[k] for k in ("n","delta_pp","sd_pp","wins","ties","losses","timed","delta_s","sd_s")]] for x in t["comparisons"]])
    table(7,"PSO 搜尋診斷","診斷用。重抽比例以速度座標為分母，重新生成比例以移動次數為分母。位移與方向只計有效移動。勝出來源依序為初始、重新生成及接受移動。",
        "資料集|階段|設定|單元|種子|方法|維度|輪數|候選數|重抽|重生|接受|位移 L2|方向餘弦|初始勝|重生勝|移動勝|評估數",
        [13,9,16,10,10,11,11,10,12,12,12,12,12,13,11,11,11,13],
        [None]*3+[I,I,None,I,I,I,P,P,P,"0.00000","0.0000",I,I,I,I],
        [[*prefix(x),*[x[k] for k in ("unit","seed","method","dimension","rounds","candidates","redraw","reset","acceptance","displacement","alignment","initial","regenerated","moved","evaluations")]] for x in t["diagnostics"]])
    table(8,"運算效率與工程量測","此頁為整個案例，包含各方法、檔案及診斷。建構時間與預測時間另見第 04、05 頁。峰值為程序歷來記憶體高點，CPU 為紀錄點樣本平均。共用結果沿用原案例資源紀錄。",
        "資料集|階段|設定|單元|種子|準備秒|案例秒|估計 MiB|可用 MiB|峰值 MiB|程序 CPU %|共用|續跑",
        [14,10,17,10,10,13,13,14,14,14,14,10,10],[None]*3+[I,I,S,S,I,I,F,F,None,None],
        [[*prefix(x),*[x[k] for k in ("unit","seed","preparation_s","wall_s","estimate_mib","available_mib","peak_mib","cpu_pct")],
          *["是" if x[k] else "否" for k in ("reused","resumed")]] for x in t["engineering"]])
    fields="unit seed method actual_m actual_G L Tmax Np Imax search accuracy evaluations feature_s bootstrap_s estimation_s initialization_s random_s pso_s assembly_s build_s predict_s timing_eligible id commit".split()
    body=[]
    for x in t["results"]:
        body.append([*prefix(x),*[x[k] if k!="timing_eligible" else ("納入" if x[k] else "排除") for k in fields]])
    table(9,"完整實驗紀錄","每列為已完成案例的一個分類方法。時間為秒，PSO 包含初始化及估計，勿重複加總。原始識別資訊與待執行清單見匯出的 manifest.json 與 status.csv。",
        "資料集|階段|設定|單元|種子|方法|特徵|成員|L 設定|Tmax|Np 設定|Imax|搜尋正確率|驗證正確率|評估數|特徵秒|重抽樣秒|估計秒|初始化秒|隨機搜尋秒|PSO 秒|組裝秒|建構秒|預測秒|計時|案例 ID|程式版本",
        [13,10,17,11,10,11]+[11]*6+[14]*3+[13]*9+[12,38,30],
        [None]*3+[I,I,None]+[I]*6+[P,P,I]+[S]*9+[None]*3,body,47)
    sh=layout(10,"研究結論、限制與建議",[20]*8,23)
    sh.freeze_panes(3,1)
    sh.repeat_rows(0,2)
    for r,label in enumerate(["B01","B02","BAG","P04","P06"]):
        pairs=[x for x in t["paired"] if x["against"]==label]
        msg=f"共 {len(pairs)} 對，完整 PSO 正確率較高 {sum(x['delta_pp']>0 for x in pairs)} 對，平手 {sum(x['delta_pp']==0 for x in pairs)} 對。" if pairs else "本次沒有可比結果。"
        band(sh,4+r*2,8,method(label)+"　"+msg,h=32)
    band(sh,14,8,"解讀限制與後續判斷",True)
    for i,msg in enumerate([tag+"。相同單元與種子的各設定重複使用資料，以上勝負僅為描述統計。",
        "卡方分數依出現與否及類別比例計算，MNB 仍使用次數。bootstrap 缺類時採先驗加一平滑。此作法待指導教授確認。",
        "LSU 科別資料暫定。Dsearch 同時估計條件機率及篩選模型，搜尋正確率不具獨立性。Dvalidation 用於開發，未評估 Dtest。",
        "先檢視各組的分類正確率、建構時間與粒子重生，再明確選擇下一階段參數。完整驗證前不宣稱優於袋裝法。"]):
        band(sh,15+2*i,8,msg,h=42)
    wb.close()
    with ZipFile(buffer) as src, ZipFile(folder/FILE,"x") as dst:
        for part in src.infolist():
            content=src.read(part)
            if part.filename=="xl/workbook.xml":
                content=content.replace(b"<calcPr ",b'<calcPr calcMode="autoNoTable" iterate="1" iterateCount="100" iterateDelta="0.001" ',1)
            dst.writestr(part,content)


def main():
    from scripts.phase_c_report import unpack,write_report
    p=argparse.ArgumentParser()
    p.add_argument("--packages",nargs="+",required=True,type=Path)
    p.add_argument("--destination",type=Path,required=True)
    p.add_argument("--local-smoke",action="store_true")
    a=p.parse_args()
    inputs=[unpack(x) for x in a.packages]
    records=[x for package in inputs for x in package["records"]]
    signatures={}
    if any(x["job"]["bag"]!=records[0]["job"]["bag"] for x in records):
        raise ValueError("Separate independently configured Bagging comparators")
    for r in records:
        job=r["job"]
        key=(job["stage"],job["level"])
        signature=(job["env"],job["values"],job["bag"],job["arms"],job["lineage"])
        if signatures.setdefault(key,signature)!=signature:
            raise ValueError("Do not pool incompatible configurations or environments")
    write_report(dict(schema=1,profile="local_smoke" if a.local_smoke else "development",records=records),a.destination)


if __name__=="__main__":
    main()
