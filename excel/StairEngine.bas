Attribute VB_Name = "StairEngine"
Option Explicit

' RCC dog-legged stair engine — mirrors src/staircase (IS 456:2000).
' Import: Alt+F11 -> File -> Import File -> StairEngine.bas
' Run RunDesign for the flight block, RunSegmented for landing + beam.

Private Const LF As Double = 1.5
Private Const GC As Double = 25#

Private Function TauC(ByVal pt As Double, ByVal fck As Double) As Double
    Dim col As Long, i As Long, lo As Long, hi As Long
    col = WorksheetFunction.Max(2, WorksheetFunction.Min(6, 1 + Int(fck / 5)))
    pt = WorksheetFunction.Max(0.15, WorksheetFunction.Min(3#, pt))
    For i = 2 To 14
        If pt <= ThisWorkbook.Sheets("Tables").Cells(i, 1).Value Then
            lo = i - 1: hi = i: Exit For
        End If
    Next i
    If lo = 0 Then TauC = ThisWorkbook.Sheets("Tables").Cells(14, col).Value: Exit Function
    Dim p1 As Double, p2 As Double, t1 As Double, t2 As Double
    p1 = ThisWorkbook.Sheets("Tables").Cells(lo, 1).Value
    p2 = ThisWorkbook.Sheets("Tables").Cells(hi, 1).Value
    t1 = ThisWorkbook.Sheets("Tables").Cells(lo, col).Value
    t2 = ThisWorkbook.Sheets("Tables").Cells(hi, col).Value
    If p2 = p1 Then TauC = t2 Else TauC = t1 + (pt - p1) / (p2 - p1) * (t2 - t1)
End Function

Private Function KDepth(ByVal d As Double) As Double
    If d <= 150 Then KDepth = 1.3 Else If d >= 300 Then KDepth = 1# Else KDepth = 1.3 - (d - 150) * 0.002
End Function

Private Function Kt(ByVal pt As Double) As Double
    Dim i As Long, lo As Long, hi As Long
    pt = WorksheetFunction.Max(0.2, WorksheetFunction.Min(3#, pt))
    For i = 19 To 29
        If pt <= ThisWorkbook.Sheets("Tables").Cells(i, 1).Value Then lo = i - 1: hi = i: Exit For
    Next i
    Dim p1 As Double, p2 As Double, k1 As Double, k2 As Double
    p1 = ThisWorkbook.Sheets("Tables").Cells(lo, 1).Value
    p2 = ThisWorkbook.Sheets("Tables").Cells(hi, 1).Value
    k1 = ThisWorkbook.Sheets("Tables").Cells(lo, 2).Value
    k2 = ThisWorkbook.Sheets("Tables").Cells(hi, 2).Value
    If p2 = p1 Then Kt = k2 Else Kt = k1 + (pt - p1) / (p2 - p1) * (k2 - k1)
End Function

Private Function MuLimRatio(ByVal fy As Double) As Double
    Dim x As Double
    If fy <= 415 Then x = 0.48 Else If fy <= 500 Then x = 0.46 Else x = 0.44
    MuLimRatio = 0.36 * x * (1 - 0.42 * x)
End Function

Private Function AstFromMoment(ByVal mu As Double, ByVal b As Double, ByVal d As Double, _
                               ByVal fck As Double, ByVal fy As Double) As Double
    Dim r As Double
    r = mu / (fck * b * d * d)
    If r >= MuLimRatio(fy) Then AstFromMoment = -1: Exit Function
    AstFromMoment = 0.5 * (fck / fy) * (1 - Sqr(1 - 4.6 * r)) * b * d
End Function

Private Function PickSpacing(ByVal req As Double, ByVal dia As Double, ByVal smax As Double) As Double
    Dim ab As Double, s As Double
    ab = 3.14159265358979 * dia * dia / 4
    If req <= 0 Then PickSpacing = WorksheetFunction.Min(smax, 300): Exit Function
    s = WorksheetFunction.Min(Int((ab * 1000 / req) / 25) * 25, smax)
    Do While s >= 75 And ab * 1000 / s < req
        s = s - 25
    Loop
    PickSpacing = WorksheetFunction.Max(s, 0)
End Function

Public Sub RunDesign()
    Dim I As Worksheet, C As Worksheet, K As Worksheet
    Set I = ThisWorkbook.Sheets("Inputs"): Set C = ThisWorkbook.Sheets("Calc"): Set K = ThisWorkbook.Sheets("Checks")

    Dim h As Double, rT As Double, T As Double, land As Double, bf As Double
    h = I.Range("B4"): rT = I.Range("B5"): T = I.Range("B6"): land = I.Range("B7"): bf = I.Range("B8")
    Dim tw As Double, fck As Double, fy As Double, LL As Double, fin As Double
    tw = I.Range("B9"): fck = I.Range("B10"): fy = I.Range("B11"): LL = I.Range("B12"): fin = I.Range("B13")
    Dim cvr As Double, dm As Double, dd As Double, sm As Double, sd As Double
    cvr = I.Range("B14"): dm = I.Range("B15"): dd = I.Range("B16"): sm = I.Range("B17"): sd = I.Range("B18")

    Dim n As Double, riser As Double, treads As Double, going As Double, span As Double
    n = Round(h / rT, 0)
    If n Mod 2 = 1 Then n = n + 1
    riser = h / n: treads = n / 2 - 1: going = treads * T: span = going + land

    C.Range("B3").Value = n: C.Range("B4").Value = n: C.Range("B5").Value = riser
    C.Range("B6").Value = n / 2: C.Range("B7").Value = treads: C.Range("B8").Value = going
    C.Range("B9").Value = span: C.Range("B10").Value = 2 * riser + T
    C.Range("B11").Value = span / 20: C.Range("B12").Value = span / 25
    C.Range("B13").Value = Sqr(1 + (riser / T) ^ 2)
    C.Range("B14").Value = tw / 1000 * GC * C.Range("B13").Value
    C.Range("B15").Value = (riser / 2) / 1000 * GC: C.Range("B16").Value = fin
    C.Range("B17").Value = C.Range("B14").Value + C.Range("B15").Value + fin
    C.Range("B18").Value = LL: C.Range("B19").Value = LF * (C.Range("B17").Value + LL)
    C.Range("B20").Value = C.Range("B19").Value * (span / 1000) ^ 2 / 8
    Dim d As Double
    d = tw - cvr - dm / 2: C.Range("B21").Value = d
    Dim mu As Double, R As Double
    mu = C.Range("B20").Value * 1000000#
    R = mu / (fck * 1000 * d * d): C.Range("B22").Value = R
    C.Range("B23").Value = MuLimRatio(fy)
    Dim aReq As Double
    aReq = AstFromMoment(mu, 1000, d, fck, fy)
    C.Range("B24").Value = WorksheetFunction.Max(aReq, 0)
    C.Range("B25").Value = 0.0012 * 1000 * tw
    C.Range("B26").Value = WorksheetFunction.Max(C.Range("B24").Value, C.Range("B25").Value)
    C.Range("B27").Value = 1000 * 3.14159265358979 * dm ^ 2 / 4 / sm
    C.Range("B28").Value = WorksheetFunction.Min(3 * d, 300)
    C.Range("B29").Value = 0.0012 * 1000 * tw
    C.Range("B30").Value = 1000 * 3.14159265358979 * dd ^ 2 / 4 / sd
    C.Range("B31").Value = WorksheetFunction.Min(5 * d, 450)
    C.Range("B32").Value = C.Range("B19").Value * span / 2000
    C.Range("B33").Value = C.Range("B32").Value * 1000 / (1000 * d)
    C.Range("B34").Value = 100 * C.Range("B27").Value / (1000 * d)
    C.Range("B35").Value = KDepth(d)
    C.Range("B36").Value = TauC(C.Range("B34").Value, fck)
    C.Range("B37").Value = C.Range("B36").Value * C.Range("B35").Value
    C.Range("B38").Value = span / d
    C.Range("B39").Value = IIf(I.Range("B19").Value = "continuous", 26, 20)
    C.Range("B40").Value = Kt(C.Range("B34").Value)
    C.Range("B41").Value = C.Range("B39").Value * C.Range("B40").Value
    C.Range("B42").Value = C.Range("B38").Value / C.Range("B39").Value

    Dim st(1 To 11) As String, i As Long
    st(1) = IIf(2 * riser + T >= 550 And 2 * riser + T <= 700, "PASS", "FAIL")
    st(2) = IIf(riser >= 150 And riser <= 190, "PASS", "FAIL")
    st(3) = IIf(T >= 250 And T <= 300, "PASS", "FAIL")
    st(4) = IIf(tw >= span / 25, "PASS", "FAIL")
    st(5) = IIf(aReq > 0, "PASS", "FAIL")
    st(6) = IIf(C.Range("B27").Value >= C.Range("B26").Value, "PASS", "FAIL")
    st(7) = IIf(sm <= C.Range("B28").Value, "PASS", "FAIL")
    st(8) = IIf(C.Range("B30").Value >= C.Range("B29").Value, "PASS", "FAIL")
    st(9) = IIf(sd <= C.Range("B31").Value, "PASS", "FAIL")
    st(10) = IIf(C.Range("B33").Value <= C.Range("B37").Value, "PASS", "FAIL")
    st(11) = IIf(C.Range("B38").Value <= C.Range("B41").Value, "PASS", "FAIL")

    For i = 1 To 11
        K.Cells(3 + i, 4).Value = st(i)
        K.Cells(3 + i, 4).Interior.Color = IIf(st(i) = "PASS", RGB(220, 252, 231), RGB(254, 226, 226))
    Next i
End Sub

Public Sub RunSegmented()
    RunDesign
    Dim I As Worksheet, C As Worksheet, Bm As Worksheet, Ld As Worksheet, K As Worksheet
    Set I = ThisWorkbook.Sheets("Inputs"): Set C = ThisWorkbook.Sheets("Calc")
    Set Bm = ThisWorkbook.Sheets("Beam"): Set Ld = ThisWorkbook.Sheets("Landing")
    Set K = ThisWorkbook.Sheets("Checks")

    ' segmented flight rows B45:B51
    C.Range("B45").Value = C.Range("B8").Value / 1000
    C.Range("B46").Value = I.Range("B7").Value / 1000
    C.Range("B47").Value = LF * (C.Range("B14").Value + C.Range("B15").Value + _
                                 C.Range("B16").Value + C.Range("B18").Value)
    C.Range("B48").Value = LF * (I.Range("B9").Value / 1000 * GC + C.Range("B16").Value + C.Range("B18").Value)
    C.Range("B49").Value = C.Range("B9").Value / 1000
    C.Range("B50").Value = (C.Range("B47").Value * C.Range("B45").Value * _
        (C.Range("B49").Value - C.Range("B45").Value / 2) + _
        C.Range("B48").Value * C.Range("B46").Value * (C.Range("B46").Value / 2)) / C.Range("B49").Value
    C.Range("B51").Value = Application.Max( _
        C.Range("B50").Value * C.Range("B45").Value - C.Range("B47").Value * C.Range("B45").Value ^ 2 / 2, _
        C.Range("B50").Value * C.Range("B49").Value - C.Range("B47").Value * C.Range("B45").Value * _
            (C.Range("B49").Value - C.Range("B45").Value / 2) - _
        C.Range("B48").Value * C.Range("B46").Value * (C.Range("B49").Value - C.Range("B46").Value / 2))

    ' beam statuses, Checks rows 22-28
    Dim d As Double
    d = Bm.Range("B19").Value
    Dim stB(1 To 7) As String
    stB(1) = IIf(Bm.Range("B22").Value < Bm.Range("B23").Value, "PASS", "FAIL")
    stB(2) = IIf(Bm.Range("B29").Value >= Bm.Range("B25").Value And _
                 Bm.Range("B29").Value <= Bm.Range("B26").Value, "PASS", "FAIL")
    stB(3) = IIf(Bm.Range("B32").Value <= Bm.Range("B33").Value, "PASS", "FAIL")
    stB(4) = IIf(Bm.Range("B43").Value <= Bm.Range("B44").Value, "PASS", "FAIL")
    stB(5) = IIf(Bm.Range("B39").Value <= Application.Min(0.75 * d, 300), "PASS", "FAIL")
    stB(6) = IIf(Bm.Range("B41").Value >= Bm.Range("B42").Value, "PASS", "FAIL")
    stB(7) = IIf(Bm.Range("B18").Value > 0, "PASS", "WARN")

    Dim i As Long, bad As Boolean
    For i = 1 To 7
        K.Cells(21 + i, 4).Value = stB(i)
        Select Case stB(i)
            Case "PASS": K.Cells(21 + i, 4).Interior.Color = RGB(220, 252, 231)
            Case "FAIL": K.Cells(21 + i, 4).Interior.Color = RGB(254, 226, 226)
            Case "WARN": K.Cells(21 + i, 4).Interior.Color = RGB(254, 249, 195)
        End Select
    Next i

    ' wall-bearing branch status (Checks row 21) when support = wall
    If I.Range("B22").Value = "wall" Then
        K.Range("D21").Value = IIf(Ld.Range("B32").Value <= Ld.Range("B33").Value, "PASS", "FAIL")
    End If

    bad = False
    For i = 4 To 28
        bad = bad Or (K.Cells(i, 4).Value = "FAIL")
    Next i
    K.Range("B2").Value = IIf(bad, "FAIL", "PASS")
    K.Range("B2").Interior.Color = IIf(bad, RGB(254, 226, 226), RGB(220, 252, 231))

    If Bm.Range("B32").Value > Bm.Range("B33").Value Then MsgBox _
        "Equivalent shear exceeds tau_c,max - torsion governs. " & _
        "Deepen the beam or take the landing onto the wall.", vbExclamation
End Sub
