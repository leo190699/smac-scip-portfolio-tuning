#!/usr/bin/env python3
"""Render a local PDF preview when a TeX distribution is unavailable."""

from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "paper" / "research_report.pdf"
TEAL = colors.HexColor("#087E8B")
AMBER = colors.HexColor("#D98C10")
INK = colors.HexColor("#30343B")
LIGHT = colors.HexColor("#EEF2F3")
RED = colors.HexColor("#C14953")


def page_frame(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9DDE2"))
    canvas.line(20 * mm, A4[1] - 17 * mm, A4[0] - 20 * mm, A4[1] - 17 * mm)
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(20 * mm, A4[1] - 13 * mm, "SMAC3-Tuned SCIP for Index Tracking")
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, str(doc.page))
    canvas.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle("Title2", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=24, leading=29, textColor=INK, alignment=TA_CENTER, spaceAfter=12))
styles.add(ParagraphStyle("Subtitle", parent=styles["Normal"], fontSize=12, leading=17, textColor=TEAL, alignment=TA_CENTER, spaceAfter=18))
styles.add(ParagraphStyle("H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=INK, spaceBefore=8, spaceAfter=8))
styles.add(ParagraphStyle("H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=TEAL, spaceBefore=7, spaceAfter=5))
styles.add(ParagraphStyle("Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK, spaceAfter=7))
styles.add(ParagraphStyle("Smallx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8, leading=11, textColor=INK))
styles.add(ParagraphStyle("Callout", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=10, leading=15, textColor=INK, backColor=LIGHT, borderColor=TEAL, borderWidth=1, borderPadding=9, spaceBefore=6, spaceAfter=10))


def p(text, style="Bodyx"):
    return Paragraph(text, styles[style])


def table(data, widths, header=True, font_size=7.5):
    item = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold" if header else "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CDD3D8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
        for row in range(1, len(data)):
            if row % 2 == 0:
                commands.append(("BACKGROUND", (0, row), (-1, row), colors.HexColor("#F7F8F9")))
    item.setStyle(TableStyle(commands))
    return item


benchmark = pd.read_csv(ROOT / "results/processed/benchmark_summary.csv")
robustness = pd.read_csv(ROOT / "results/processed/scip_robustness_summary.csv")

doc = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=A4,
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=23 * mm,
    bottomMargin=19 * mm,
    title="Automated Configuration of SCIP for Cardinality-Constrained Index Tracking",
    author="Leo Linkamto",
)
story = []

story += [
    Spacer(1, 35 * mm),
    p("Automated Configuration of SCIP for Cardinality-Constrained Index Tracking", "Title2"),
    p("A reproducible SMAC3 study of fixed-budget MIQP incumbent quality", "Subtitle"),
    Spacer(1, 8 * mm),
    p("Leo Linkamto | 11 July 2026", "Subtitle"),
    Spacer(1, 18 * mm),
    p("Research question", "H2x"),
    p("Can automated configuration make SCIP a competitive open-source solver for sparse quadratic index tracking without overstating what the experiments prove?", "Callout"),
    Spacer(1, 12 * mm),
    p("The repository accompanying this report contains the final English notebook, reusable Python package, raw machine-readable artifacts, processed tables, figures, tests, and LaTeX manuscript.", "Bodyx"),
    PageBreak(),
]

story += [
    p("Abstract", "H1x"),
    p("We tune 17 SCIP parameters with SMAC3 for a convex mixed-integer quadratic index-tracking model. Four scales range from 30 assets and cardinality 5 to 250 assets and cardinality 20. Finalists are re-evaluated over three SCIP seeds and compared with Gurobi and MOSEK under matched solver budgets. Gurobi returns the best incumbent at every larger scale and proves optimality on the small case. Tuned SCIP nevertheless produces a closer feasible incumbent than MOSEK at 50, 100, and 250 assets. No solver proves global optimality at these larger scales, so the results concern incumbent quality rather than certification."),
    p("Principal findings", "H1x"),
    p("1. Gurobi remains strongest: it is fastest and proven optimal at n=30, and has the best known incumbent at every larger scale."),
    p("2. SMAC tuning is effective: median-seed SCIP shortfalls are 0.167%, 0.352%, and 0.496% at n=50, 100, and 250, all below MOSEK's corresponding shortfalls."),
    p("3. The retained SCIP champions are robust enough to be useful: all nine three-seed validation runs are feasible and the worst observed shortfall remains below 0.7%."),
    p("4. The full-scale tuning run is partially censored by an early accounting rule. A targeted re-score does not displace the original global champion, but a clean rerun is recommended."),
    Spacer(1, 5 * mm),
    Image(str(ROOT / "figures/equal_budget_shortfall.png"), width=165 * mm, height=95 * mm),
    PageBreak(),
]

story += [
    p("1. Mathematical formulation", "H1x"),
    p("Let R contain asset returns and r_b the benchmark return. Expanding Var(Rx - r_b) yields x'Qx + q'x + Var(r_b), where Q = Cov(R) is positive semidefinite and q = -2 Cov(R, r_b). The constant benchmark variance is omitted because it does not affect the optimizer."),
    p("The convex MIQP", "H2x"),
    p("minimize  x' Q x + q' x"),
    p("subject to  sum(x) = 1;  0 <= x_i <= y_i;  sum(y) = K;  y_i in {0,1}.", "Callout"),
    p("The budget constraint enforces full investment. The linking constraints disable unselected instruments, and the binary equality selects exactly K instruments. Because selected assets have no positive minimum weight, exactly K binaries may be one while fewer than K weights are numerically active."),
    p("Objective and feasibility checks", "H2x"),
    p("Every published objective is independently recomputed from the returned weights. Accepted incumbents must satisfy the budget equality, non-negativity, linking constraints, active-position count, and exact binary selection count. Negative reported objectives are not negative variances: the positive constant Var(r_b) was omitted from every solver equally."),
    p("Data", "H1x"),
    p("The workbook contains 783 weekly prices from 1 January 2009 through 28 December 2023, 428 asset columns, and one benchmark series. Simple percentage returns are aligned by date. The workbook is not redistributed because its publication rights were not documented."),
    table(
        [["Assets", "K", "SMAC trials", "Trial limit", "Final budget"], [30,5,40,"20 s","120 s"], [50,10,40,"30 s","180 s"], [100,15,30,"60 s","300 s"], [250,20,25,"120 s","600 s"]],
        [24*mm,18*mm,30*mm,29*mm,30*mm],
    ),
    PageBreak(),
]

story += [
    p("2. Configuration methodology", "H1x"),
    p("SMAC3 performs sequential model-based configuration. The search space is a structured 17-parameter subset that can alter incumbent discovery, tree search, presolving, and numerical behavior."),
    table(
        [["Mechanism", "Parameters"],
         ["Branching", "preferbinary, scorefac, scorefunc"],
         ["Primal heuristics", "actconsdiving, adaptivediving, RINS, rounding, shifting, veclendiving frequencies"],
         ["Presolving", "donotaggr, maxrounds"],
         ["Separation", "clique frequency, Gomory rounds, max rounds, root rounds"],
         ["Numerics", "feasibility tolerance"],
         ["Node selection", "DFS standard priority"]],
        [37*mm, 125*mm], font_size=8,
    ),
    p("Fixed-budget target", "H2x"),
    p("For a feasible configuration, relative shortfall is max(0, f - f_ref) / max(|f_ref|, 10^-12). The revised publication target uses cost = 100 x shortfall + 0.01 x min(time / limit, 1). Quality dominates; time breaks near-ties. Infeasible, invalid, or materially over-budget runs receive a crash cost of one million."),
    p("Scaling and validation", "H2x"),
    p("Experiments proceed from 30 to 250 assets. A preceding scale's robust champion is inserted into the next initial design. Several unique finalists are re-run at seeds 0, 1, and 2. The final representative SCIP result is the median-seed run of the robust champion."),
    p("Reference semantics", "H2x"),
    p("At n=30, the commercial reference is proven optimal. At n>=50, no solver proves optimality within the final budget. Gurobi's lowest feasible objective is therefore a best known incumbent, not a global optimum. This distinction is preserved in every processed table and conclusion."),
    PageBreak(),
]

rows = [["n", "K", "Solver", "Status", "Time (s)", "Objective", "Shortfall"]]
for row in benchmark.itertuples():
    rows.append([
        int(row.n_assets), int(row.cardinality), row.solver, str(row.status), f"{row.solve_time_s:.2f}",
        f"{row.objective:.10f}", f"{100*row.relative_shortfall_vs_gurobi:.4f}%",
    ])
story += [
    p("3. Equal-budget results", "H1x"),
    p("Lower objective values are better. A zero shortfall identifies the Gurobi baseline at each scale; it implies proven optimality only at n=30."),
    table(rows, [11*mm,11*mm,26*mm,34*mm,20*mm,35*mm,23*mm], font_size=6.8),
    Spacer(1, 5*mm),
    p("Interpretation", "H2x"),
    p("At n=30, all solvers agree numerically, but SCIP takes 79.71 seconds compared with 0.91 seconds for Gurobi. At the larger scales, tuned SCIP is consistently closer to Gurobi than MOSEK. The largest relative gain occurs at n=100, where the shortfall falls from 0.9621% for MOSEK to 0.3522% for tuned SCIP."),
    p("These observations establish that tuning improves SCIP's feasible incumbent quality in this study. They do not establish that SCIP beats Gurobi, proves stronger bounds, or generalizes to new market windows."),
    PageBreak(),
]

rob_rows = [["n", "Trial", "Runs", "Feasible", "Mean time", "Mean shortfall", "Worst shortfall"]]
for row in robustness.itertuples():
    rob_rows.append([int(row.n_assets), int(row.source_trial), int(row.runs), f"{row.feasible_rate:.0%}", f"{row.mean_time_s:.2f} s", f"{100*row.mean_relative_shortfall:.4f}%", f"{100*row.worst_relative_shortfall:.4f}%"])
story += [
    p("4. Robustness and tuning behavior", "H1x"),
    table(rob_rows, [14*mm,17*mm,16*mm,22*mm,27*mm,34*mm,34*mm], font_size=7.5),
    Spacer(1, 5*mm),
    Image(str(ROOT / "figures/scip_seed_robustness.png"), width=165*mm, height=95*mm),
    p("All nine champion validation runs are feasible. Mean shortfall remains below 0.5%, and worst-seed shortfall remains below 0.7%. The seed spread is material enough that single-run comparisons should be avoided."),
    PageBreak(),
    p("5. Tuning trajectory", "H1x"),
    Image(str(ROOT / "figures/smac_tuning_progress.png"), width=172*mm, height=56*mm),
    Spacer(1, 4*mm),
    p("The 50- and 100-asset campaigns score every completed trial. In the historical 250-asset campaign, only 4 of 25 trials are scored because a 0.25-second external grace period is too strict around SCIP's 120-second internal limit. Feasible calls completing around 120.3 to 120.5 seconds receive a crash cost."),
    p("A targeted three-seed re-score of trials 2, 3, and 22 produces mean shortfalls of 0.7031%, 0.5747%, and 1.1540%. None beats global champion trial 14, whose mean shortfall is 0.4644%. The audit supports the selected champion but does not recover SMAC's lost learning opportunity."),
    p("Native bounds", "H2x"),
    p("Gurobi reports remaining native gaps of approximately 2.697%, 2.341%, and 1.826% at n=50, 100, and 250. SCIP and MOSEK gaps are missing through the executed CVXPY bridge. Missing values are unknown, not zero."),
    PageBreak(),
]

story += [
    p("6. Limitations", "H1x"),
    p("Single data source. All instances derive from one workbook and the first n asset columns; results may depend on asset ordering and market period."),
    p("No held-out tuning instances. Multi-seed validation measures randomized solver stability on the same instance, not configuration generalization."),
    p("Incomplete bound telemetry. Direct PySCIPOpt callbacks would expose SCIP primal and dual progress, node counts, and primal integrals more reliably."),
    p("Hardware record. Historical artifacts preserve software versions, limits, and seeds, but not a complete hardware fingerprint. Wall-clock comparisons should be reproduced on the target machine."),
    p("Censored full-scale tuning. The targeted audit supports the champion but a clean rerun with corrected accounting is still scientifically preferable."),
    p("Commercial interface overhead. Native solver limits and observed CVXPY wall time are not identical; MOSEK exceeds the nominal 180-second budget at n=50 because the measurement includes interface overhead."),
    p("7. Recommended next study", "H1x"),
    p("Construct several rolling train and validation windows and multiple asset subsets per scale. Tune configurations on aggregate normalized primal integral or quality rank, freeze them, and evaluate on held-out windows. Run multiple independent SMAC seeds. Compare scale transfer with tuning from scratch. Record native SCIP progress directly through PySCIPOpt."),
    p("This design would answer the question left open here: whether the learned configurations capture reusable structure in cardinality-constrained tracking or specialize to one instance."),
    PageBreak(),
]

story += [
    p("8. Conclusion", "H1x"),
    p("SMAC3 successfully identifies SCIP configurations that improve fixed-budget incumbent quality for the quadratic cardinality-constrained tracking model. Tuned SCIP is closer to Gurobi's best known incumbent than MOSEK at 50, 100, and 250 assets, and every champion validation run is feasible. Gurobi remains strongest and is the only solver to provide the best incumbent at every scale and an optimality proof on the small case."),
    p("The practical conclusion is not that open-source SCIP replaces commercial solvers. It is that disciplined automated configuration can narrow the quality gap substantially, provided that experimental claims preserve the difference between a strong incumbent and a certified optimum."),
    p("Reproducibility", "H1x"),
    p("The companion repository contains the English notebook, reusable package, raw JSON/CSV artifacts, processed tables, figure-generation code, tests, LaTeX manuscript, and this rendered preview. The source workbook and solver licenses are intentionally excluded."),
    p("Recorded software: Python 3.11.11; NumPy 2.4.6; pandas 2.3.2; CVXPY 1.7.2; SMAC 2.4.0; ConfigSpace 1.2.0; PySCIPOpt 6.2.1; Gurobi 12.0.2; Matplotlib 3.10.6; openpyxl 3.1.5."),
    p("Selected references", "H1x"),
    p("Markowitz (1952), Portfolio Selection. The Journal of Finance 7(1), 77-91."),
    p("Hutter, Hoos and Leyton-Brown (2011), Sequential Model-Based Optimization for General Algorithm Configuration. LION."),
    p("Lindauer et al. (2022), SMAC3: A Versatile Bayesian Optimization Package. JMLR 23(54), 1-9."),
    p("Diamond and Boyd (2016), CVXPY: A Python-Embedded Modeling Language for Convex Optimization. JMLR 17(83), 1-5."),
    p("Bestuzheva et al. (2023), Enabling Research through the SCIP Optimization Suite 8.0. ACM TOMS 49(2)."),
    p("Bertsimas and Shioda (2009), Algorithm for Cardinality-Constrained Quadratic Optimization. COAP 43, 1-22."),
]

doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
print(f"Wrote {OUTPUT}")
