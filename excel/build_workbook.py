"""python excel/build_workbook.py -> Stair_Design_IS456.xlsx

Input page holds every flight, landing and beam variable. Calc/Landing/Beam
compute with live formulas, Checks grades. Equivalent-UDL and segmented are
both live; the segmented rows drive the landing and beam sheets.

Sheet_Index and CS-01..CS-18 mirror the computation sheets in
src/staircase/sheets.py so the workbook carries the same set as the PDF.

The Python engine (src/staircase) is authoritative; this workbook mirrors it.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation
from staircase import is456 as C

HDR = PatternFill("solid", fgColor="1F2937")
HDRF = Font(bold=True, color="FFFFFF", size=10)
IN = PatternFill("solid", fgColor="FEF3C7")
CALC = PatternFill("solid", fgColor="E0E7FF")
GOOD = PatternFill("solid", fgColor="DCFCE7")
BAD = PatternFill("solid", fgColor="FEE2E2")
WARN = PatternFill("solid", fgColor="FEF9C3")

wb = Workbook()

# =============== Inputs ===============
ws = wb.active
ws.title = "Inputs"
ws["A1"] = "RCC dog-legged stair flight + landing - IS 456:2000"
ws["A1"].font = Font(bold=True, size=13)
ws["A2"] = "Amber cells are the only inputs. Screening aid only."
ws["A2"].font = Font(italic=True, size=9)

INPUTS = [
    ("FLIGHT", None),
    ("Floor-to-floor height (mm)", 3000), ("Target riser (mm)", 150),
    ("Tread (mm)", 300), ("Landing width (mm)", 1200),
    ("Flight width (mm)", 1200), ("Waist depth (mm)", 180),
    ("fck (N/mm2)", 20), ("fy (N/mm2)", 500), ("Live load (kN/m2)", 3),
    ("Finishes (kN/m2)", 1), ("Nominal cover (mm)", 20),
    ("Main bar dia (mm)", 12), ("Distribution bar dia (mm)", 8),
    ("Main bar spacing (mm)", 200), ("Distribution spacing (mm)", 200),
    ("Support condition", "simply_supported"),
    ("LANDING", None),
    ("Landing thickness (mm)", 180), ("Landing support", "beam"),
    ("Wall thickness (mm)", 230), ("Wall load on beam (kN/m)", 0),
    ("LANDING BEAM", None),
    ("Beam clear span (mm)", 3000), ("Beam width (mm)", 300),
    ("Beam depth (mm)", 550), ("Stirrup dia (mm)", 8),
    ("Beam main bar dia (mm)", 16), ("Monolithic with flight", "YES"),
    ("End hooks", "YES"),
    ("COLUMN", None),
    ("Column width (mm)", 230), ("Column depth (mm)", 230),
    ("Column height (mm)", 3000), ("Column bar dia (mm)", 12),
    ("Column Pu (kN)", 0), ("Column Mux (kNm)", 0), ("Column Muy (kNm)", 0),
    ("Corner column", "NO"),
]
row = 3
for label, val in INPUTS:
    if val is None:
        ws[f"A{row}"] = label
        ws[f"A{row}"].fill = HDR
        ws[f"A{row}"].font = HDRF
    else:
        ws[f"A{row}"] = label
        ws[f"B{row}"] = val
        ws[f"B{row}"].fill = IN
    row += 1
ws.column_dimensions["A"].width = 34
ws.column_dimensions["B"].width = 18

# fixed addresses (Inputs rows are fixed by the list above)
ADDR = {"h": "B4", "riserT": "B5", "tread": "B6", "land": "B7", "bflight": "B8",
        "waist": "B9", "fck": "B10", "fy": "B11", "ll": "B12", "fin": "B13",
        "cover": "B14", "dmain": "B15", "ddist": "B16", "smain": "B17",
        "sdist": "B18", "support": "B19", "lthk": "B21", "lsupport": "B22",
        "wallt": "B23", "wallload": "B24", "bspan": "B26", "bwid": "B27",
        "bdep": "B28", "dstir": "B29", "bmain": "B30", "mono": "B31",
        "hook": "B32"}
ADDR.update({"colw": "B34", "cold": "B35", "colh": "B36", "colbar": "B37",
             "colpu": "B38", "colmux": "B39", "colmuy": "B40",
             "colcorner": "B41"})

for key, opts in [("lsupport", "beam,wall"), ("mono", "YES,NO"),
                  ("hook", "YES,NO"), ("colcorner", "YES,NO")]:
    dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ADDR[key])
dv = DataValidation(type="list",
                    formula1='"simply_supported,continuous"', allow_blank=False)
ws.add_data_validation(dv)
dv.add(ADDR["support"])

# =============== Tables ===============
t = wb.create_sheet("Tables")
t["A1"] = "pt %"
for j, f in enumerate([20, 25, 30, 35, 40]):
    cell = t.cell(row=1, column=2 + j, value=f)
    cell.fill, cell.font = HDR, HDRF
for i, pt in enumerate(C._PT):
    t.cell(row=2 + i, column=1, value=pt)
    for j, f in enumerate([20, 25, 30, 35, 40]):
        t.cell(row=2 + i, column=2 + j, value=C._TAU_C[f][i])
t["A16"] = "Table 19 - tau_c (N/mm2)"
t["A18"], t["B18"] = "pt %", "Kt (Fig. 4)"
t["A18"].fill = t["B18"].fill = HDR
t["A18"].font = t["B18"].font = HDRF
for i, (pt, kt) in enumerate(zip(C._KT_PT, C._KT)):
    t.cell(row=19 + i, column=1, value=pt)
    t.cell(row=19 + i, column=2, value=kt)
t["A32"], t["B32"] = "fck", "tau_bd x1.6 (deformed)"
t["A32"].fill = t["B32"].fill = HDR
t["A32"].font = t["B32"].font = HDRF
for i, (f, v) in enumerate([(20, 1.92), (25, 2.24), (30, 2.40), (35, 2.72), (40, 3.04)]):
    t.cell(row=33 + i, column=1, value=f)
    t.cell(row=33 + i, column=2, value=v)
t["A42"], t["B42"] = "fck", "tau_c,max"
t["A42"].fill = t["B42"].fill = HDR
t["A42"].font = t["B42"].font = HDRF
for i, (f, v) in enumerate([(20, 2.8), (25, 3.1), (30, 3.5), (35, 3.7), (40, 4.0)]):
    t.cell(row=43 + i, column=1, value=f)
    t.cell(row=43 + i, column=2, value=v)
t["A47"] = "Table 20 - tau_c,max (N/mm2)"
t.column_dimensions["A"].width = 24

# =============== Calc ===============
c = wb.create_sheet("Calc")
c["A1"] = "Flight"
c["A1"].font = Font(bold=True, size=11)
c.column_dimensions["A"].width = 34
c.column_dimensions["B"].width = 16
c.column_dimensions["C"].width = 10

I = lambda k: f"Inputs!{ADDR[k]}"
FCKCOL = f"IF({I('fy')}<=415,0.48,IF({I('fy')}<=500,0.46,0.44))"

ROWS = [
    ("Risers (raw)", f"=ROUND({I('h')}/{I('riserT')},0)", ""),
    ("Risers (even)", "=IF(MOD(B3,2)=1,B3+1,B3)", ""),
    ("Actual riser", f"={I('h')}/B4", "mm"),
    ("Risers per flight", "=B4/2", ""),
    ("Treads per flight", "=B6-1", ""),
    ("Going", f"=B7*{I('tread')}", "mm"),
    ("Span on plan", f"=B8+{I('land')}", "mm"),
    ("2R+T", f"=2*B5+{I('tread')}", "mm"),
    ("Waist max = L/20", "=B9/20", "mm"),
    ("Waist min = L/25", "=B9/25", "mm"),
    ("Slope factor", f"=SQRT(1+(B5/{I('tread')})^2)", "-"),
    ("Waist DL", f"={I('waist')}/1000*25*B13", "kN/m2"),
    ("Step DL", "=(B5/2)/1000*25", "kN/m2"),
    ("Finishes", f"={I('fin')}", "kN/m2"),
    ("DL total", "=B14+B15+B16", "kN/m2"),
    ("LL", f"={I('ll')}", "kN/m2"),
    ("Wu (equivalent)", "=1.5*(B17+B18)", "kN/m2"),
    ("Mu (equivalent)", "=B19*(B9/1000)^2/8", "kNm/m"),
    ("d", f"={I('waist')}-{I('cover')}-{I('dmain')}/2", "mm"),
    ("R = Mu/fck.b.d^2", f"=B20*10^6/(1000*B21^2*{I('fck')})", "-"),
    ("Mu,lim ratio", f"=0.36*{FCKCOL}*(1-0.42*{FCKCOL})", "-"),
    ("Ast required", f"=IF(B22>=B23,0,0.5*({I('fck')}/{I('fy')})"
                    f"*(1-SQRT(1-4.6*B22))*1000*B21)", "mm2/m"),
    ("Ast min 0.12%", f"=0.0012*1000*{I('waist')}", "mm2/m"),
    ("Ast design", "=MAX(B24,B25)", "mm2/m"),
    ("Ast provided", f"=1000*PI()*{I('dmain')}^2/4/{I('smain')}", "mm2/m"),
    ("s max main", "=MIN(3*B21,300)", "mm"),
    ("Dist required", f"=0.0012*1000*{I('waist')}", "mm2/m"),
    ("Dist provided", f"=1000*PI()*{I('ddist')}^2/4/{I('sdist')}", "mm2/m"),
    ("s max dist", "=MIN(5*B21,450)", "mm"),
    ("Vu", "=B19*B9/2000", "kN/m"),
    ("tau_v", "=B32*1000/(1000*B21)", "N/mm2"),
    ("pt", "=100*B27/(1000*B21)", "%"),
    ("k (40.2.1.1)", "=IF(B21<=150,1.3,IF(B21>=300,1,1.3-(B21-150)*0.002))", "-"),
    ("tau_c (Table 19)", f"=INDEX(Tables!$B$2:$F$14,MATCH(B34,Tables!$A$2:$A$14,1),"
                         f"MATCH({I('fck')},Tables!$B$1:$F$1,1))", "N/mm2"),
    ("k.tau_c", "=B36*B35", "N/mm2"),
    ("L/d", "=B9/B21", "-"),
    ("Basic L/d", f'=IF({I("support")}="continuous",26,20)', "-"),
    ("Kt available", "=INDEX(Tables!$B$19:$B$29,MATCH(B34,Tables!$A$19:$A$29,1))", "-"),
    ("L/d allowable", "=B39*B40", "-"),
    ("Kt required", "=B38/B39", "-"),
    ("", "", ""),
    ("SEGMENTED", "", ""),
    ("a - going (m)", "=B8/1000", "m"),
    ("b - landing (m)", f"={I('land')}/1000", "m"),
    ("w1 (flight)", "=1.5*(B14+B15+B16+B18)", "kN/m2"),
    ("w2 (landing)", f"=1.5*({I('waist')}/1000*25+B16+B18)", "kN/m2"),
    ("L (m)", "=B9/1000", "m"),
    ("R1 at landing beam", "=(B47*B45*(B49-B45/2)+B48*B46*(B46/2))/B49", "kN/m"),
    ("Mu (segmented)", "=MAX(B50*B45-B47*B45^2/2,"
                       "B50*B49-B47*B45*(B49-B45/2)-B48*B46*(B49-B46/2))", "kNm/m"),
]
for i, (label, formula, unit) in enumerate(ROWS, start=3):
    c[f"A{i}"] = label
    if formula:
        c[f"B{i}"] = formula
        c[f"B{i}"].fill = CALC
    c[f"C{i}"] = unit

# Calc row map (1-based sheet rows) for cross-sheet references
CALC_ROW = {label: 3 + i for i, (label, _, _) in enumerate(ROWS) if label}

# =============== Landing ===============
l = wb.create_sheet("Landing")
l["A1"] = "Landing slab"
l["A1"].font = Font(bold=True, size=11)
l.column_dimensions["A"].width = 30
l.column_dimensions["B"].width = 14

LROWS = [
    ("Span between beams", f"={I('bflight')}", "mm"),
    ("Thickness", f"={I('lthk')}", "mm"),
    ("fck", f"={I('fck')}", "N/mm2"),
    ("fy", f"={I('fy')}", "N/mm2"),
    ("LL", f"={I('ll')}", "kN/m2"),
    ("Finishes", f"={I('fin')}", "kN/m2"),
    ("Cover", f"={I('cover')}", "mm"),
    ("Main dia", f"={I('dmain')}", "mm"),
    ("Dist dia", f"={I('ddist')}", "mm"),
    ("DL", "=B4/1000*25+B8", "kN/m2"),
    ("wu", "=1.5*(B12+B7)", "kN/m2"),
    ("L", "=B3/1000", "m"),
    ("Mu", "=B13*B14^2/8", "kNm/m"),
    ("Vu", "=B13*B14/2", "kN/m"),
    ("d", "=B4-B9-B10/2", "mm"),
    ("R", "=B15*10^6/(1000*B17^2*B5)", "-"),
    ("Mu,lim ratio", "=0.36*IF(B6<=415,0.48,IF(B6<=500,0.46,0.44))"
                     "*(1-0.42*IF(B6<=415,0.48,IF(B6<=500,0.46,0.44)))", "-"),
    ("Ast required", "=IF(B18>=B19,0,0.5*(B5/B6)*(1-SQRT(1-4.6*B18))*1000*B17)", "mm2/m"),
    ("Ast min 0.12%", "=0.0012*1000*B4", "mm2/m"),
    ("Ast design", "=MAX(B20,B21)", "mm2/m"),
    ("Ast provided", f"=1000*PI()*B10^2/4/{I('smain')}", "mm2/m"),
    ("s max main", "=MIN(3*B17,300)", "mm"),
    ("Dist required", "=0.0012*1000*B4", "mm2/m"),
    ("Dist provided", f"=1000*PI()*B11^2/4/{I('sdist')}", "mm2/m"),
    ("s max dist", "=MIN(5*B17,450)", "mm"),
    ("tau_v", "=B16*1000/(1000*B17)", "N/mm2"),
    ("k", "=IF(B4<=150,1.3,IF(B4>=300,1,1.3-(B4-150)*0.002))", "-"),
    ("tau_c", "=INDEX(Tables!$B$2:$F$14,MATCH(100*B23/(1000*B17),"
               "Tables!$A$2:$A$14,1),MATCH(B5,Tables!$B$1:$F$1,1))", "N/mm2"),
    ("k.tau_c", "=B30*B29", "N/mm2"),
    ("Wall bearing stress", f'=IF({I("lsupport")}="wall",'
                             f'Calc!{CALC_ROW["R1 at landing beam"]}*1000/(1000*{I("wallt")}),0)',
     "N/mm2"),
    ("Bearing limit 0.45fck", "=0.45*B5", "N/mm2"),
]
for i, (label, formula, unit) in enumerate(LROWS, start=3):
    l[f"A{i}"] = label
    l[f"B{i}"] = formula
    l[f"B{i}"].fill = CALC
    l[f"C{i}"] = unit

# =============== Beam ===============
b = wb.create_sheet("Beam")
b["A1"] = "Landing beam (segmented)"
b["A1"].font = Font(bold=True, size=11)
b.column_dimensions["A"].width = 30
b.column_dimensions["B"].width = 14

R1 = f"Calc!B{CALC_ROW['R1 at landing beam']}"
W2 = f"Calc!B{CALC_ROW['w2 (landing)']}"

BROWS = [
    ("Clear span", f"={I('bspan')}", "mm"),
    ("Width", f"={I('bwid')}", "mm"),
    ("Depth", f"={I('bdep')}", "mm"),
    ("fck", f"={I('fck')}", "N/mm2"),
    ("fy", f"={I('fy')}", "N/mm2"),
    ("Flight reaction", f"={R1}", "kN/m"),
    ("Landing wu", f"={W2}", "kN/m2"),
    ("Tributary (m)", f"={I('land')}/2000", "m"),
    ("Wall load", f"={I('wallload')}", "kN/m"),
    ("Self weight", "=1.5*(B4/1000)*(B5/1000)*25", "kN/m"),
    ("wu", "=B8+B9*B10+B12+B11", "kN/m"),
    ("L (m)", "=B3/1000", "m"),
    ("Mu flex", "=B13*B14^2/8", "kNm"),
    ("Vu", "=B13*B14/2", "kN"),
    ("eccentricity e", f'=IF({I("mono")}="YES",({I("bflight")}+B4)/2000,0)', "m"),
    ("Tu", f'=IF({I("mono")}="YES",B8*B17*B14/2,0)', "kNm"),
    ("d", f"=B5-{I('cover')}-{I('dstir')}-{I('bmain')}/2", "mm"),
    ("Mt (41.3.2)", "=B18*(1+B5/B4)/1.7", "kNm"),
    ("Mu total", "=B15+B20", "kNm"),
    ("R", "=B21*10^6/(B6*B4*B19^2)", "-"),
    ("Mu,lim ratio", "=0.36*IF(B7<=415,0.48,IF(B7<=500,0.46,0.44))"
                     "*(1-0.42*IF(B7<=415,0.48,IF(B7<=500,0.46,0.44)))", "-"),
    ("Ast required", "=IF(B22>=B23,0,0.5*(B6/B7)*(1-SQRT(1-4.6*B22))*B4*B19)", "mm2"),
    ("Ast min 0.85bd/fy", "=0.85*B4*B19/B7", "mm2"),
    ("Ast max 0.04bD", "=0.04*B4*B5", "mm2"),
    ("Ast design", "=MAX(B24,B25)", "mm2"),
    ("Bars", f"=MAX(2,ROUNDUP(B27/(PI()*{I('bmain')}^2/4),0))", "no."),
    ("Ast provided", f"=B28*PI()*{I('bmain')}^2/4", "mm2"),
    ("pt", "=100*B29/(B4*B19)", "%"),
    ("Ve (41.3.1)", "=B16*1000+1.6*B18*10^6/B4", "N"),
    ("tau_ve", "=B31/(B4*B19)", "N/mm2"),
    ("tau_c,max", "=INDEX(Tables!$B$43:$B$47,MATCH(B6,Tables!$A$43:$A$47,1))", "N/mm2"),
    ("tau_c", "=INDEX(Tables!$B$2:$F$14,MATCH(B30,Tables!$A$2:$A$14,1),"
               "MATCH(B6,Tables!$B$1:$F$1,1))", "N/mm2"),
    ("Asv (2 leg)", f"=2*PI()*{I('dstir')}^2/4", "mm2"),
    ("Vus", "=MAX((B32-B34)*B4*B19,0)", "N"),
    ("sv by shear", "=IF(B36>0,B35*0.87*B7*B19/B36,9999)", "mm"),
    ("sv by min steel", "=B35*0.87*B7/(0.4*B4)", "mm"),
    ("sv adopted", "=MAX(75,FLOOR(MIN(B37,B38,0.75*B19,300),25))", "mm"),
    ("Ld", f"={I('bmain')}*0.87*B7/(4*INDEX(Tables!$B$33:$B$37,"
           f"MATCH(B6,Tables!$A$33:$A$37,1)))", "mm"),
    ("Anchorage provided", f'=IF({I("hook")}="YES",{I("wallt")}-{I("cover")}+'
                              f'8*{I("bmain")},{I("wallt")}-{I("cover")})', "mm"),
    ("Ld/3 required", "=B40/3", "mm"),
    ("Bearing stress", f"=B16*1000/(B4*{I('wallt')})", "N/mm2"),
    ("Bearing limit", "=0.45*B6", "N/mm2"),
]
for i, (label, formula, unit) in enumerate(BROWS, start=3):
    b[f"A{i}"] = label
    b[f"B{i}"] = formula
    b[f"B{i}"].fill = CALC
    b[f"C{i}"] = unit

# =============== Checks ===============
k = wb.create_sheet("Checks")
k["A1"] = "Checks"
k["A1"].font = Font(bold=True, size=12)
k["A2"], k["B2"] = "Overall", '=IF(COUNTIF(D4:D34,"FAIL")>0,"FAIL","PASS")'
k["B2"].font = Font(bold=True)
for j, h in enumerate(["Check", "Actual", "Limit", "Status", "Clause"], start=1):
    cell = k.cell(row=3, column=j, value=h)
    cell.fill, cell.font = HDR, HDRF

LAND = "Landing"
BM = "Beam"
COL = "'CS-17 Column'"
PAD = "'CS-18 Padstone'"
CHECKS = [
    ("2R+T within 550-700 mm", "=Calc!B10", '"550-700"',
     '=IF(AND(B4>=550,B4<=700),"PASS","FAIL")', ""),
    ("Riser within 150-190 mm", "=Calc!B5", '"150-190"',
     '=IF(AND(B4>=150,B4<=190),"PASS","FAIL")', ""),
    ("Tread within 250-300 mm", f"={I('tread')}", '"250-300"',
     '=IF(AND(B4>=250,B4<=300),"PASS","FAIL")', ""),
    ("Waist >= span/25", f"={I('waist')}", "=Calc!B12",
     '=IF(B4>=C4,"PASS","FAIL")', ""),
    ("Flight singly reinforced", "=Calc!B22", "=Calc!B23",
     '=IF(B4<C4,"PASS","FAIL")', ""),
    ("Flight Ast provided >= required", "=Calc!B27", "=Calc!B26",
     '=IF(B4>=C4,"PASS","FAIL")', ""),
    ("Flight main spacing <= min(3d,300)", f"={I('smain')}",
     "=Calc!B28", '=IF(B4<=C4,"PASS","FAIL")', "26.3.3"),
    ("Flight distribution >= 0.12%", "=Calc!B30", "=Calc!B29",
     '=IF(B4>=C4,"PASS","FAIL")', "26.5.2.1"),
    ("Flight dist spacing <= min(5d,450)", f"={I('sdist')}", "=Calc!B31",
     '=IF(B4<=C4,"PASS","FAIL")', "26.3.3"),
    ("Flight tau_v <= k.tau_c", "=Calc!B33", "=Calc!B37",
     '=IF(B4<=C4,"PASS","FAIL")', "40.2"),
    ("Flight L/d <= basic.Kt", "=Calc!B38", "=Calc!B41",
     '=IF(B4<=C4,"PASS","FAIL")', "23.2.1"),
    # landing slab (rows 15-20)
    ("Landing thickness >= span/25", f"={LAND}!B4", f"={LAND}!B3/25",
     '=IF(B4>=C4,"PASS","FAIL")', ""),
    ("Landing singly reinforced", f"={LAND}!B18", f"={LAND}!B19",
     '=IF(B4<C4,"PASS","FAIL")', ""),
    ("Landing Ast provided >= required", f"={LAND}!B23", f"={LAND}!B22",
     '=IF(B4>=C4,"PASS","FAIL")', ""),
    ("Landing main spacing <= min(3d,300)", f"={I('smain')}", f"={LAND}!B24",
     '=IF(B4<=C4,"PASS","FAIL")', "26.3.3"),
    ("Landing distribution >= 0.12%", f"={LAND}!B26", f"={LAND}!B25",
     '=IF(B4>=C4,"PASS","FAIL")', "26.5.2.1"),
    ("Landing tau_v <= k.tau_c", f"={LAND}!B28", f"={LAND}!B31",
     '=IF(B4<=C4,"PASS","FAIL")', "40.2"),
    ("Wall bearing <= 0.45 fck", f"={LAND}!B32", f"={LAND}!B33",
     '=IF(B4<=C4,"PASS","FAIL")', "34.4"),
    # beam (rows 22-28)
    ("Beam singly reinforced", f"={BM}!B22", f"={BM}!B23",
     '=IF(B4<C4,"PASS","FAIL")', ""),
    ("Beam Ast within min/max", f"={BM}!B29",
     f'={BM}!B25&"-"&{BM}!B26',
     f'=IF(AND(B4>={BM}!B25,B4<={BM}!B26),"PASS","FAIL")', "26.5.1"),
    ("Beam tau_ve <= tau_c,max", f"={BM}!B32", f"={BM}!B33",
     '=IF(B4<=C4,"PASS","FAIL")', "41.3.1"),
    ("Beam bearing stress <= 0.45 fck", f"={BM}!B43", f"={BM}!B44",
     '=IF(B4<=C4,"PASS","FAIL")', "34.4"),
    ("Beam stirrup sv <= 0.75d/300", f"={BM}!B39",
     f"=MIN(0.75*{BM}!B19,300)", '=IF(B4<=C4,"PASS","FAIL")', "26.5.1.5"),
    ("Beam anchorage >= Ld/3", f"={BM}!B41", f"={BM}!B42",
     '=IF(B4>=C4,"PASS","FAIL")', "26.2.3.3"),
    ("Beam torsion steel included", f'=IF({BM}!B18>0,"Mt added","n/a")',
     '"n/a"', f'=IF({BM}!B18>0,"PASS","WARN")', "41.3.2"),
    # column (rows 29-34)
    ("Column slenderness le/D <= 12", f"={I('colh')}/{I('cold')}", "12",
     '=IF(B4<=C4,"PASS","FAIL")', "25.3"),
    ("Pu within axial capacity", f"={I('colpu')}",
     f"=0.4*{I('fck')}*{COL}!B7/1000+0.67*{I('fy')}*{COL}!B15/1000",
     '=IF(B4<=C4,"PASS","FAIL")', "39.3"),
    ("Mu design <= interaction capacity", f"={COL}!B10", f"={COL}!B17",
     '=IF(B4<=C4,"PASS","FAIL")', "39.6"),
    ("Column steel within 0.8-6%", f"={COL}!B16", '"0.8-6"',
     '=IF(AND(B4>=0.8,B4<=6),"PASS","FAIL")', "26.5.3.1"),
    ("Tie dia >= max(5, phi/4)", "8", f"=MAX(5,{I('colbar')}/4)",
     '=IF(B4>=C4,"PASS","FAIL")', "26.5.3.2"),
    ("Biaxial interaction <= 1.0", f'=IF({I("colcorner")}="YES",{COL}!B21,0)',
     "1.000", '=IF(B4<=C4,"PASS","FAIL")', "39.6"),
    # padstone (rows 35-36)
    ("Padstone bearing stress <= 0.45 fck", f"={PAD}!B15", f"={PAD}!B9",
     '=IF(B4<=C4,"PASS","FAIL")', "34.4"),
    ("Padstone thickness >= projection", f"={PAD}!B14", f"={PAD}!B12",
     '=IF(B4>=C4,"PASS","FAIL")', "22.2"),
]
for i, (name, actual, limit, formula, clause) in enumerate(CHECKS, start=4):
    k[f"A{i}"] = name
    k[f"B{i}"] = actual
    k[f"C{i}"] = limit
    k[f"D{i}"] = formula
    k[f"E{i}"] = clause
k.column_dimensions["A"].width = 36
for col in "BCDE":
    k.column_dimensions[col].width = 14

for rng in ["D4:D36"]:
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="FAIL"'], fill=BAD))
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="WARN"'], fill=WARN))
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="PASS"'], fill=GOOD))
k.conditional_formatting.add("B2", FormulaRule(formula=['$B$2="FAIL"'], fill=BAD))
k.conditional_formatting.add("B2", FormulaRule(formula=['$B$2="PASS"'], fill=GOOD))

for sheet in wb.worksheets:
    sheet.freeze_panes = "A2"

# =============== CS sheet set (mirrors src/staircase/sheets.py) ===============
# Presentation layer over Calc / Landing / Beam so the workbook carries the
# same CS-01..CS-18 set as the PDF. Amber = input, blue = live formula.

def _verdict(rng):
    if rng is None:
        return "INFO"
    return (f'=IF(COUNTIF(Checks!{rng},"FAIL")>0,"FAIL",'
            f'IF(COUNTIF(Checks!{rng},"WARN")>0,"WARN","PASS"))')

CS = [
    ("CS-01", "Basis and materials", "General", "5, 6, Table 18", None,
     "Fix the code basis, materials and factors before any arithmetic.",
     [("Code", "IS 456:2000, limit state of collapse", "-", "5"),
      ("Concrete grade fck", f"={I('fck')}", "N/mm2", "6.1"),
      ("Steel grade fy", f"={I('fy')}", "N/mm2", "5.6, Table 22"),
      ("Partial safety factor", "1.5", "-", "Table 18"),
      ("Concrete unit weight", "25", "kN/m3", "IS 875-1"),
      ("Live load", f"={I('ll')}", "kN/m2", "IS 875-2 T1"),
      ("Minimum tension steel", "0.12", "%", "26.5.2.1"),
      ("Nominal cover", f"={I('cover')}", "mm", "26.4.1"),
      ("Analysis", "segmented, Calc rows 44-51", "-", "33.1"),
      ("Support condition", f"={I('support')}", "-", "22.2")]),
    ("CS-02", "Geometry", "Flight", "33.1, 33.2, 33.3", "4:6",
     "Riser and tread from the floor height, then the comfort rule.",
     [("Floor to floor", f"={I('h')}", "mm", "input"),
      ("Target riser", f"={I('riserT')}", "mm", "33.1"),
      ("Risers (evened)", "=Calc!B4", "no.", "-"),
      ("Risers per flight", "=Calc!B6", "no.", "dog-legged"),
      ("Going", "=Calc!B8", "mm", "-"),
      ("Comfort rule 2R+T", "=Calc!B10", "mm", "550-700"),
      ("Tread", f"={I('tread')}", "mm", "250-300")]),
    ("CS-03", "Span", "Flight", "22.2", None,
     "Effective span is c/c of supports, not clear span.",
     [("Going (clear)", "=Calc!B8", "mm", "CS-02"),
      ("Landing width", f"={I('land')}", "mm", "input"),
      ("Bearing allowance", "115 each end", "mm", "22.2(a)"),
      ("Effective span", "=Calc!B9", "mm", "22.2"),
      ("Span for analysis", "=Calc!B49", "m", "-")]),
    ("CS-04", "Waist", "Flight", "23.2.1", "7",
     "Waist governs stiffness; trial between span/25 and span/20.",
     [("Span", "=Calc!B9", "mm", "CS-03"),
      ("Minimum trial L/25", "=Calc!B12", "mm", "-"),
      ("Upper trial L/20", "=Calc!B11", "mm", "-"),
      ("Waist adopted", f"={I('waist')}", "mm", "input"),
      ("Check", '=IF(B9>=B7,"OK","SHORT")', "-", "-")]),
    ("CS-05", "Loads", "Flight", "22.1, Table 18", None,
     "Characteristic loads per m2 of plan, then factored.",
     [("Slope factor sec(theta)", "=Calc!B13", "-", "22.1"),
      ("Waist slab", "=Calc!B14", "kN/m2", "22.1"),
      ("Steps", "=Calc!B15", "kN/m2", "22.1"),
      ("Finishes", "=Calc!B16", "kN/m2", "-"),
      ("Dead load", "=Calc!B17", "kN/m2", "-"),
      ("Live load", "=Calc!B18", "kN/m2", "IS 875-2"),
      ("Factored load Wu", "=Calc!B19", "kN/m2", "Table 18")]),
    ("CS-06", "Moment", "Flight", "22.5.1, Annex G", "8",
     "Governing sagging moment, segmented and equivalent-UDL side by side.",
     [("Flight w1", "=Calc!B47", "kN/m2", "-"),
      ("Landing w2", "=Calc!B48", "kN/m2", "-"),
      ("Span L", "=Calc!B49", "m", "CS-03"),
      ("Reaction R1", "=Calc!B50", "kN/m", "-"),
      ("Mu segmented", "=Calc!B51", "kNm/m", "-"),
      ("Mu equivalent UDL", "=Calc!B20", "kNm/m", "22.5.1"),
      ("Design moment", "=MAX(Calc!B51,Calc!B20)", "kNm/m", "-")]),
    ("CS-07", "Main steel", "Flight", "26.5.2.1, Annex G", "9:10",
     "Singly reinforced section; steel from Annex G, spacing from 26.3.3.",
     [("Effective depth d", "=Calc!B21", "mm", "26.4.1"),
      ("Mu / (fck b d^2)", "=Calc!B22", "-", "Annex G"),
      ("Limiting ratio", "=Calc!B23", "-", "Annex G"),
      ("Ast required", "=Calc!B24", "mm2/m", "Annex G"),
      ("Ast minimum 0.12%", "=Calc!B25", "mm2/m", "26.5.2.1"),
      ("Ast design", "=Calc!B26", "mm2/m", "-"),
      ("Ast provided", "=Calc!B27", "mm2/m", "-"),
      ("Spacing limit", "=Calc!B28", "mm", "26.3.3")]),
    ("CS-08", "Distribution", "Flight", "26.5.2.1, 26.3.3", "11:12",
     "Shrinkage and temperature steel across the flight.",
     [("Required", "=Calc!B29", "mm2/m", "26.5.2.1"),
      ("Provided", "=Calc!B30", "mm2/m", "-"),
      ("Spacing limit", "=Calc!B31", "mm", "26.3.3")]),
    ("CS-09", "Shear", "Flight", "40.1, 40.2, Table 19", "13",
     "Shear stress against concrete capacity, enhanced for shallow depth.",
     [("Shear force Vu", "=Calc!B32", "kN/m", "22.6.1"),
      ("tau_v", "=Calc!B33", "N/mm2", "40.1"),
      ("Steel percentage", "=Calc!B34", "%", "-"),
      ("Depth factor k", "=Calc!B35", "-", "40.2.1.1"),
      ("tau_c, Table 19", "=Calc!B36", "N/mm2", "Table 19"),
      ("k.tau_c", "=Calc!B37", "N/mm2", "40.2"),
      ("Check", '=IF(B7<=B11,"OK","EXCEEDED")', "-", "-")]),
    ("CS-10", "Deflection", "Flight", "23.2.1, Fig. 4", "14",
     "Span/depth ratio against the basic value times the modification factor.",
     [("Actual L/d", "=Calc!B38", "-", "23.2.1"),
      ("Basic ratio", "=Calc!B39", "-", "23.2.1"),
      ("Kt available", "=Calc!B40", "-", "Fig. 4"),
      ("Allowable L/d", "=Calc!B41", "-", "-"),
      ("Kt required", "=Calc!B42", "-", "-"),
      ("Check", '=IF(B6<=B9,"OK","EXCEEDED")', "-", "-")]),
    ("CS-11", "Anchorage", "Flight", "26.2.1, 26.2.3.3", "27",
     "Anchorage of the main bars beyond the face of support.",
     [("Development length Ld", "=Beam!B40", "mm", "26.2.1"),
      ("Ld/3 required", "=Beam!B42", "mm", "26.2.3.3"),
      ("Available bearing", f"={I('wallt')}", "mm", "input"),
      ("Anchorage provided", "=Beam!B41", "mm", "-")]),
    ("CS-12", "Landing slab", "Landing", "33.1, 22.5.1", "15:20",
     "Landing designed as a slab spanning between its supports.",
     [("Span", "=Landing!B3", "mm", "input"),
      ("Thickness", "=Landing!B4", "mm", "adopted"),
      ("Moment", "=Landing!B15", "kNm/m", "22.5.1"),
      ("Ast design", "=Landing!B23", "mm2/m", "Annex G"),
      ("Distribution", "=Landing!B26", "mm2/m", "26.5.2.1"),
      ("tau_v", "=Landing!B28", "N/mm2", "40.1")]),
    ("CS-13", "Beam flexure", "Beam", "22.5.1, Annex G", "22:23",
     "Sagging and hogging steel for the beam carrying the landing.",
     [("Section b x D", '=Beam!B4&" x "&Beam!B5', "mm", "input"),
      ("Span", "=Beam!B3", "mm", "22.2"),
      ("Load wu", "=Beam!B13", "kN/m", "CS-05"),
      ("Flexural moment", "=Beam!B15", "kNm", "22.5.1"),
      ("Torsional moment Mt", "=Beam!B20", "kNm", "41.3.2"),
      ("Total design moment", "=Beam!B21", "kNm", "-"),
      ("Bars adopted", "=Beam!B28", "no.", "-")]),
    ("CS-14", "Torsion", "Beam", "41.3.1, 41.3.2", "28",
     "Torsion from the flight reaction, converted to an equivalent moment.",
     [("Torsional moment Tu", "=Beam!B18", "kNm", "41.3"),
      ("Mt for steel", "=Beam!B20", "kNm", "41.3.2"),
      ("Equivalent shear Ve", "=Beam!B31", "N", "41.3.1"),
      ("tau_ve", "=Beam!B32", "N/mm2", "41.3.1"),
      ("tau_c,max", "=Beam!B33", "N/mm2", "Table 20")]),
    ("CS-15", "Beam shear", "Beam", "26.5.1.6, 40.4", "24:26",
     "Stirrups for the equivalent shear, minimum steel satisfied.",
     [("Equivalent shear Ve", "=Beam!B31", "N", "41.3.1"),
      ("Asv provided", "=Beam!B35", "mm2", "-"),
      ("sv by shear", "=Beam!B37", "mm", "26.5.1.6"),
      ("sv adopted", "=Beam!B39", "mm", "26.5.1.5"),
      ("Bearing stress", "=Beam!B43", "N/mm2", "34.4"),
      ("Anchorage", "=Beam!B41", "mm", "26.2.3.3")]),
    ("CS-16", "Masonry", "Support", "34.4, IS 1905", "21",
     "Bearing under the landing end, padstone where masonry is overstressed.",
     [("Wall thickness", f"={I('wallt')}", "mm", "input"),
      ("Bearing stress", "=Landing!B32", "N/mm2", "34.4"),
      ("Permissible 0.45 fck", "=Landing!B33", "N/mm2", "34.4"),
      ("Padstone", "see Python engine padstone sheet", "-", "-")]),
    ("CS-17", "Column", "Column", "25.3, 25.4, 26.5.3, 39.3, 39.6", "29:34",
     "Column at the landing corner: e_min, axial capacity, steel, ties, biaxial.",
     [("Section b x D", f"={I('colw')}&\" x \"&{I('cold')}", "mm", "input"),
      ("Concrete area Ac", f"={I('colw')}*{I('cold')}", "mm2", "-"),
      ("Cover to bar centre d'", f"=40+{I('colbar')}/2", "mm", "26.4.1"),
      ("Minimum eccentricity", f"=MIN(20,{I('colh')}/500+{I('cold')}/30)", "mm", "25.4"),
      ("Design moment Mux", f"=MAX({I('colmux')},{I('colpu')}*B9/1000)", "kNm", "25.4"),
      ("Design moment Muy", f"=MAX({I('colmuy')},{I('colpu')}*B9/1000)", "kNm", "-"),
      ("Concrete capacity", f"=0.4*{I('fck')}*B7/1000", "kN", "39.3"),
      ("Asc required", f"=MAX(0.008*B7,({I('colpu')}-B12)/(0.67*{I('fy')})*1000)",
       "mm2", "39.3"),
      ("Bars", f"=MAX(4,ROUNDUP(B13/(PI()*{I('colbar')}^2/4),0))", "no.", "-"),
      ("Asc provided", f"=B14*PI()*{I('colbar')}^2/4", "mm2", "-"),
      ("Steel percentage", "=100*B15/B7", "%", "26.5.3.1"),
      ("Mu capacity (engine)", 0, "kNm", "39.6"),
      ("Slenderness le/D", f"={I('colh')}/{I('cold')}", "-", "25.3"),
      ("Tie dia required", f"=MAX(5,ROUNDUP({I('colbar')}/4,0))", "mm", "26.5.3.2"),
      ("Tie spacing limit", f"=MIN({I('cold')},16*{I('colbar')},300)", "mm", "26.5.3.2"),
      ("Biaxial ratio", f'=IF({I("colcorner")}="YES",B10/B17+B11/B17,"n/a")',
       "-", "39.6")]),
    ("CS-18", "Padstone", "Support", "34.4, 22.2", "35:36",
     "Concrete padstone under the landing end, spread at 2:1.",
     [("Landing reaction R1", "=Calc!B50", "kN/m", "CS-06"),
      ("Flight width", f"={I('bflight')}", "mm", "input"),
      ("Wall thickness", f"={I('wallt')}", "mm", "input"),
      ("Bearing limit 0.45 fck", f"=0.45*{I('fck')}", "N/mm2", "34.4"),
      ("Length required", "=ROUNDUP(B6*1000/(B9*B7)/25,0)*25", "mm", "-"),
      ("Length adopted", f"=MAX(B10,{I('wallt')}+150)", "mm", "-"),
      ("Projection each side", "=(B11-B8)/2", "mm", "-"),
      ("Thickness for 2:1", "=B12", "mm", "-"),
      ("Thickness adopted", "=ROUNDUP(MAX(B13,75)/25,0)*25", "mm", "-"),
      ("Stress under padstone", "=B6*1000/(B11*B7)", "N/mm2", "34.4"),
      ("Check", '=IF(B15<=B9,"OK","EXCEEDED")', "-", "-")]),
    ("CS-19", "Register", "Summary", "-", "4:36",
     "Every check with actual, limit and verdict.",
     [(f"=Checks!A{r}", f'=Checks!B{r}&" / "&Checks!C{r}', "-", f"=Checks!E{r}")
      for r in range(4, 37)]),
]

idx = wb.create_sheet("Sheet_Index")
idx["A1"] = "Computation sheet set - CS-01 to CS-19"
idx["A1"].font = Font(bold=True, size=12)
idx["A2"] = ("Mirrors src/staircase/sheets.py and the PDF page order. "
             "Amber = input, blue = live formula. Screening aid only.")
idx["A2"].font = Font(italic=True, size=9)
for j, h in enumerate(["Sheet", "Title", "Element", "Verdict"], start=1):
    cell = idx.cell(row=4, column=j, value=h)
    cell.fill, cell.font = HDR, HDRF

for n, (code, title, element, clause, vrng, purpose, rows) in enumerate(CS, start=5):
    name = f"{code} {title}"
    s = wb.create_sheet(name)
    s["A1"] = f"{code}  {title.upper()}"
    s["A1"].font = Font(bold=True, size=12)
    s["A2"] = f"IS 456:2000 - element {element} - clause {clause} - screening aid"
    s["A2"].font = Font(italic=True, size=9)
    s["A3"] = purpose
    s["A3"].font = Font(italic=True, size=9)
    s["E1"] = "VERDICT"
    s["F1"] = _verdict(vrng)
    s["F1"].font = Font(bold=True)
    for j, h in enumerate(["ITEM", "VALUE / FORMULA", "UNIT", "REF"], start=1):
        cell = s.cell(row=5, column=j, value=h)
        cell.fill, cell.font = HDR, HDRF
    for i, (item, formula, unit, ref) in enumerate(rows, start=6):
        s.cell(row=i, column=1, value=item)
        cell = s.cell(row=i, column=2, value=formula)
        cell.fill = CALC
        s.cell(row=i, column=3, value=unit)
        s.cell(row=i, column=4, value=ref)
    s.column_dimensions["A"].width = 30
    s.column_dimensions["B"].width = 26
    s.column_dimensions["C"].width = 9
    s.column_dimensions["D"].width = 18
    s.freeze_panes = "A6"
    if code == "CS-17":
        s["B17"].fill = IN          # Mu,cap comes back from the engine
        s["B17"].value = 0
    s.conditional_formatting.add("F1", FormulaRule(formula=['$F$1="FAIL"'], fill=BAD))
    s.conditional_formatting.add("F1", FormulaRule(formula=['$F$1="WARN"'], fill=WARN))
    s.conditional_formatting.add("F1", FormulaRule(formula=['$F$1="PASS"'], fill=GOOD))
    idx.cell(row=n, column=1, value=code).hyperlink = f"#'{name}'!A1"
    idx.cell(row=n, column=1).font = Font(bold=True, color="1F4ED8")
    idx.cell(row=n, column=2, value=title)
    idx.cell(row=n, column=3, value=element)
    idx.cell(row=n, column=4, value=_verdict(vrng))

idx.column_dimensions["A"].width = 10
idx.column_dimensions["B"].width = 26
idx.column_dimensions["C"].width = 12
idx.column_dimensions["D"].width = 10
idx.conditional_formatting.add("D5:D23", FormulaRule(formula=['$D5="FAIL"'], fill=BAD))
idx.conditional_formatting.add("D5:D23", FormulaRule(formula=['$D5="WARN"'], fill=WARN))
idx.conditional_formatting.add("D5:D23", FormulaRule(formula=['$D5="PASS"'], fill=GOOD))
wb.move_sheet(idx, offset=-wb.sheetnames.index("Sheet_Index"))

out = pathlib.Path(__file__).parent / "Stair_Design_IS456.xlsx"
wb.save(out)
print(f"wrote {out}")
