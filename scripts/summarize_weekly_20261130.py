"""Build the November 30 delivery tables and one-page Traditional Chinese PDF."""
import argparse
import csv
from io import BytesIO
import json
from pathlib import Path
from statistics import mean, pstdev

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle
from fontTools.ttLib import TTFont as OpenTypeFont
from fontTools.varLib.instancer import instantiateVariableFont


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)


def collect_runs(root):
    document = read_json(root / "20news-controls/run.json")
    original = read_json(root / "20news-primary/run.json")
    lsu = [read_json(root / f"{name}/run.json") for name in ("lsu-fold0", "lsu-fold1to4")]
    for reference, replay in zip(original["folds"], document["folds"], strict=True):
        for key in ("split", "test_correct", "test_samples", "final_source_feature_ids"):
            if reference[key] != replay[key]:
                raise ValueError(f"Document replay differs at {key}")
    studies = [
        ("20Newsgroups", "20 newsgroup topics", [document], "20news_20261130_v1.json"),
        ("NCBI RefSeq Fungal LSU", "Family", lsu, "ncbi_lsu_family_20261130_v1.json"),
    ]
    for _, _, runs, _ in studies:
        if len({(r["config_sha256"], r["source_fingerprint_sha256"]) for r in runs}) != 1:
            raise ValueError("Cannot combine runs with different frozen inputs")
        folds = sorted(f["fold"] for run in runs for f in run["folds"])
        if folds != list(range(5)):
            raise ValueError("Expected one measurement for each of the five outer folds")
    return studies


def result_tables(studies, output):
    rows, per_class, summaries = [], [], []
    diagnostics = ["d_fit_features", "d_fit_samples", "d_search_samples",
                   "feature_search_s", "pso_s", "ensemble_construction_s", "prediction_s",
                   "model_building_s", "fold_runtime_s", "control_evaluation_s", "weight_iterations",
                   "weight_stop", "candidate_evaluations", "independent_pso_searches", "fitness_evaluations",
                   "particle_resets", "velocity_coordinate_redraws"]
    for name, target, runs, config in studies:
        folds = [f for run in runs for f in run["folds"]]
        for strategy in folds[0]["test_metrics"]:
            scores = [f["test_metrics"][strategy] for f in folds]
            for fold, score in zip(folds, scores, strict=True):
                seconds = fold["seconds"]
                pso = fold["pso"]
                timing = [fold["fit_features"], fold["split"]["roles"]["fit"]["samples"],
                          fold["split"]["roles"]["search"]["samples"], seconds["feature_search"],
                          seconds["random_generation_and_pso"], seconds["ensemble_construction"],
                          seconds["ensemble_prediction"], seconds["model_building"], seconds["fold_runtime"],
                          seconds["control_evaluation"], fold["weight_iterations"], fold["stop"],
                          fold["candidate_evaluations"], fold["independent_searches"],
                          sum(p["fitness_evaluations"] for p in pso),
                          sum(s["particle_reset_count"] for p in pso for s in p["history"]),
                          sum(s["velocity_redraw_count"] for p in pso for s in p["history"])]
                rows.append([name, target, config, strategy, fold["fold"], "Experiment completed",
                             score["correct"], score["n"], score["accuracy"], None, score["macro_f1"],
                             score["balanced_accuracy"], score.get("voting_ties"),
                             mean(score["pair_disagreement"]) if score.get("pair_disagreement") else None,
                             *(timing if strategy == "afs_rgmnb" else [None] * len(diagnostics)), None, None])
                for i, label in enumerate(fold["classes"]):
                    per_class.append([name, fold["fold"], strategy, label,
                                      sum(score["confusion"][i]), score["confusion"][i][i],
                                      score["predicted_counts"][i], score["recall"][i]])
            correct, samples = sum(s["correct"] for s in scores), sum(s["n"] for s in scores)
            acc = [s["accuracy"] for s in scores]
            build = mean(f["seconds"]["model_building"] for f in folds)
            aggregate_diagnostics = [None] * len(diagnostics)
            aggregate_diagnostics[7] = build
            rows.append([name, target, config, strategy, "CV mean", "Experiment completed (5/5)",
                         correct, samples, mean(acc), pstdev(acc), mean(s["macro_f1"] for s in scores),
                         mean(s["balanced_accuracy"] for s in scores),
                         sum(s["voting_ties"] for s in scores) if "voting_ties" in scores[0] else None,
                         mean([mean(s["pair_disagreement"]) for s in scores])
                         if scores[0].get("pair_disagreement") else None,
                         *(aggregate_diagnostics if strategy == "afs_rgmnb" else [None] * len(diagnostics)),
                         sum(r["total_runtime_seconds"] for r in runs) if strategy == "afs_rgmnb" else None,
                         max(r["peak_process_rss_bytes"] for r in runs) if strategy == "afs_rgmnb" else None])
            if strategy == "afs_rgmnb":
                summaries.append((name, mean(acc), pstdev(acc), build, correct, samples))
    write_csv(output / "experiment_results.csv",
              ["dataset", "classification_target", "config", "method", "fold", "status", "correct",
               "evaluated", "accuracy", "accuracy_population_sd", "macro_f1", "balanced_accuracy",
               "voting_ties", "mean_pair_disagreement", *diagnostics, "total_process_runtime_s",
               "peak_process_rss_bytes"], rows)
    write_csv(output / "experiment_per_class.csv",
              ["dataset", "fold", "method", "class_id", "support", "correct", "predicted", "recall"], per_class)
    return summaries


def dataset_table(ncbi, unite, midori, output):
    evidence = "來源已確認、已下載、分類階層已驗證、特徵維度已驗證"
    rows = [
        ["NCBI RefSeq Fungal LSU", "2026-11-24 快照", "28S rRNA",
         "以下載快照實測", ncbi["rows"], ncbi["observed_features"], ncbi["complete"],
         ncbi["family_subset"]["classes"], None, evidence + "、切分可行性已驗證、實驗已完成",
         "暫定科級子集完成五折，保留類別的自然筆數",
         "https://www.ncbi.nlm.nih.gov/bioproject/PRJNA51803/",
         "https://ftp.ncbi.nlm.nih.gov/refseq/TargetedLoci/Fungi/fungi.28SrRNA.fna.gz"],
        ["UNITE Fungi", "10.2 / 2026-11-20", "真菌 ITS",
         "資料庫頁面列 91,821 筆。下載檔另含指定參考序列", unite["rows"],
         unite["observed_features"], unite["complete"], unite["ranks"]["family"]["pure_guarded_classes_ge5"],
         unite["ranks"]["genus"]["pure_guarded_classes_ge5"], evidence + "、暫定子集切分可行性已驗證",
         "科與屬級可評估。種假說與物種名稱須分開處理",
         "https://doi.org/10.15156/BIO/3671841",
         "https://s3.hpc.ut.ee/plutof-public/original/510d9d0c-d035-4f6f-a561-937728e25fdd.tgz"],
        ["MIDORI2", "GB274 NUC LONGEST", "粒線體 COI",
         "官方 RAW COI LONGEST 244,322 筆", midori["rows"], midori["observed_features"], midori["complete"],
         midori["ranks"]["family"]["pure_guarded_classes_ge5"],
         midori["ranks"]["genus"]["pure_guarded_classes_ge5"], evidence + "、暫定子集切分可行性已驗證",
         "科與屬級可評估。每種一筆的發行設計使種級五折不可行",
         "https://doi.org/10.5281/zenodo.24122066",
         "https://zenodo.org/api/records/24122066/files/MIDORI2_GB274_RAW.zip/content"],
    ]
    rank_details = "dna_taxonomy_inspection.md#rank-mapping-completeness-and-group-feasibility（界、門、綱、目、科、屬、種）"
    write_csv(output / "dna_dataset_candidates.csv",
              ["資料集", "版本", "標記", "官方公布統計", "實測序列數", "實測八聯體特徵數",
               "七階完整筆數", "符合群組條件科數", "符合群組條件屬數", "驗證狀態", "適用性", "來源", "下載位置",
               "七階分類覆蓋明細"],
              [row + [rank_details] for row in rows])
    exclusions = ncbi["family_subset"]["excluded_classes"]
    write_csv(output / "ncbi_family_exclusions.csv", ["family_taxid", "family", "rows", "pure_groups", "reason"],
              [[label, row["name"], row["rows"], row["groups"], "Under five Family-pure groups"]
               for label, row in exclusions.items()] +
              [[None, None, ncbi["family_subset"]["missing_family"], None, "Missing resolved Family label"]])


def render_pdf(path, font, font_bold, audit, results):
    for label, source, weight in (("TC", font, 400), ("TCB", font_bold, 700)):
        with OpenTypeFont(source, fontNumber=0) as face:
            font_stream = BytesIO()
            if "fvar" in face:
                instantiateVariableFont(face, {"wght": weight}, inplace=True)
            face.save(font_stream)
        font_stream.seek(0)
        pdfmetrics.registerFont(TTFont(label, font_stream))
    w, h = A4
    pdf = Canvas(str(path), pagesize=A4, invariant=True)
    pdf.setTitle("AFS-RGMNB 論文研究週報")
    pdf.setAuthor("江冠緯")
    navy = colors.HexColor("#172F43")
    teal = colors.HexColor("#146B66")
    gray = colors.HexColor("#465966")
    pale = colors.HexColor("#F0F6F5")
    left, width = 43, w - 86

    def line(text, y, size, face="TC", color=navy):
        pdf.setFont(face, size)
        pdf.setFillColor(color)
        pdf.drawString(left, y, text)

    def paragraph(text, y, size=11, color=gray):
        style = ParagraphStyle("text", fontName="TC", fontSize=size, leading=size * 1.58,
                               textColor=color, wordWrap="CJK", alignment=TA_LEFT)
        item = Paragraph(text, style)
        _, height = item.wrap(width, 200)
        item.drawOn(pdf, left, y - height)
        return y - height

    def table(rows, widths, y):
        item = Table(rows, colWidths=widths, rowHeights=[25] + [30] * (len(rows) - 1))
        item.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "TC"),
            ("FONTNAME", (0, 0), (-1, 0), "TCB"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("TEXTCOLOR", (0, 1), (-1, -1), navy),
            ("BACKGROUND", (0, 0), (-1, 0), teal),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [pale, colors.white]),
            ("LINEBELOW", (0, -1), (-1, -1), .4, colors.HexColor("#CBDAD9")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ]))
        _, height = item.wrap(width, 240)
        item.drawOn(pdf, left, y - height)
        return y - height

    pdf.setFillColor(teal)
    pdf.rect(left, h - 45, 31, 3, fill=1, stroke=0)
    line("AFS-RGMNB 論文研究週報", h - 83, 24, "TCB")
    line("2026 年 11 月 30 日　｜　翁老師　｜　江冠緯", h - 110, 11, color=gray)
    y = h - 154
    line("一、本週新增基因序列資料集", y, 15, "TCB")
    y = table([["資料集／標記", "序列數", "實測 8-mer", "評估進度"],
               ["NCBI RefSeq LSU (28S)", f"{audit[0]['rows']:,}", f"{audit[0]['observed_features']:,}", "暫定科級完成五折"],
               ["UNITE 10.2 (ITS)", f"{audit[1]['rows']:,}", f"{audit[1]['observed_features']:,}", "科、屬級通過群組切分"],
               ["MIDORI2 GB274 (COI)", f"{audit[2]['rows']:,}", f"{audit[2]['observed_features']:,}", "科、屬級通過群組切分"]],
              [165, 77, 92, width - 334], y - 15)
    y = paragraph("三份資料均查核界至種的原始標記。UNITE 的種假說可能缺正式種名。"
                  "MIDORI2 LONGEST 每種選一筆，種級評估缺乏重複樣本。", y - 12, 10.4)
    y -= 35
    line("二、文件與基因序列分類實驗成果", y, 15, "TCB")
    y = table([["資料集／分類目標", "完成折數", "AFS-RGMNB 準確率", "平均建模"],
               ["20Newsgroups／20 個主題", "5 / 5", f"{results[0][1]:.2%} ± {results[0][2] * 100:.2f} 點",
                f"{results[0][3]:.2f} 秒／折"],
               ["RefSeq LSU／169 科", "5 / 5", f"{results[1][1]:.2%} ± {results[1][2] * 100:.2f} 點",
                f"{results[1][3]:.2f} 秒／折"]], [178, 68, 145, width - 391], y - 15)
    y = paragraph("準確率為五折平均與母體標準差。文件使用既有詞頻。原始開發折曾查閱。"
                  "DNA 暫定子集保留 9,103 筆，同屬記錄不跨切分，測試折大小因此不均。", y - 12, 10.4)
    y = paragraph("全特徵擬合 MNB 平均為 86.74%（文件）與 72.93%（DNA），"
                  "目前結果顯示仍需檢查隨機參數搜尋。", y - 5, 10.4)
    y -= 34
    line("三、後續研究工作", y, 15, "TCB")
    y = paragraph("和老師確認科級子集、跨屬序列相似度與切分規則，再用固定預算比較 PSO 和獨立隨機搜尋，"
                  "並確認卡方與 Bagging-MNB 的實作規格。本週結果供方法開發，正式第四章另行驗證。", y - 13)
    if y < 62:
        raise ValueError("Report exceeds the one-page layout")
    pdf.setStrokeColor(colors.HexColor("#CBDAD9"))
    pdf.line(left, 52, w - left, 52)
    line("國立成功大學　資訊管理研究所", 33, 9, color=gray)
    pdf.showPage()
    pdf.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=Path("outputs/2026-11-30"))
    parser.add_argument("--audits", type=Path, default=Path("data/extracted/2026-11-30"))
    parser.add_argument("--output", type=Path, default=Path("reports/2026-11-30"))
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/NotoSansTC-VF.ttf"))
    parser.add_argument("--font-bold", type=Path, default=Path("C:/Windows/Fonts/NotoSansTC-VF.ttf"))
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    audits = [read_json(a.audits / f"{name}/audit.json") for name in ("ncbi-family", "unite-final", "midori-final")]
    dataset_table(*audits, a.output)
    summaries = result_tables(collect_runs(a.runs), a.output)
    render_pdf(a.output / "weekly_summary_zh-TW.pdf", a.font, a.font_bold, audits, summaries)


if __name__ == "__main__":
    main()
