"""python excel/build_workbook.py -> Stair_Design_IS456.xlsx

Input page holds every flight, landing and beam variable. Calc/Landing/Beam
compute with live formulas, Checks grades. Equivalent-UDL and segmented are
both live; the segmented rows drive the landing and beam sheets.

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

for key, opts in [("lsupport", "beam,wall"), ("mono", "YES,NO"),
                  ("hook", "YES,NO")]:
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
    ("Wall bearing stress", f'=IF({I("lsupport")}"="wall",'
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
    ("eccentricity e", f'=IF({I("mono")}"="YES",({I("bflight")}+B4)/2000,0)', "m"),
    ("Tu", f'=IF({I("mono")}"="YES",B8*B17*B14/2,0)', "kNm"),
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
    ("Anchorage provided", f'=IF({I("hook")}"="YES",{I("wallt")}-{I("cover")}+'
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
k["A2"], k["B2"] = "Overall", '=IF(COUNTIF(D4:D28,"FAIL")>0,"FAIL","PASS")'
k["B2"].font = Font(bold=True)
for j, h in enumerate(["Check", "Actual", "Limit", "Status", "Clause"], start=1):
    cell = k.cell(row=3, column=j, value=h)
    cell.fill, cell.font = HDR, HDRF

LAND = "Landing"
BM = "Beam"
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

for rng in ["D4:D28"]:
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="FAIL"'], fill=BAD))
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="WARN"'], fill=WARN))
    k.conditional_formatting.add(rng, FormulaRule(formula=['$D4="PASS"'], fill=GOOD))
k.conditional_formatting.add("B2", FormulaRule(formula=['$B$2="FAIL"'], fill=BAD))
k.conditional_formatting.add("B2", FormulaRule(formula=['$B$2="PASS"'], fill=GOOD))

for sheet in wb.worksheets:
    sheet.freeze_panes = "A2"

out = pathlib.Path(__file__).parent / "Stair_Design_IS456.xlsx"
wb.save(out)
print(f"wrote {out}")
