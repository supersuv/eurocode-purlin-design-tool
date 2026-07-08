"""
Design checks per EN 1993-1-3:2006.

Performs ultimate and serviceability limit state checks:
  6.1.4 - Bending moment resistance
  6.1.5 - Shear buckling resistance
  6.1.6 - Combined bending and shear
  6.2   - Lateral-torsional buckling (LTB) for uplift
  7.2   - Deflection (SLS)
"""

import math

from .models import (
    SectionProperties, DesignResult, PurlinDesignInput,
    SectionType, SteelGrade, SagBarArrangement, SupportCondition,
)
from .loads import calc_load_combinations
from .materials import get_steel_props
from .sections import get_full_section_properties, get_section_properties


def run_design_check(purlin_input):
    steel = get_steel_props(purlin_input.steel_grade)
    fy = steel["fy"]
    E = steel["E"]
    eps = steel["epsilon"]
    gamma_M0 = steel["gamma_M0"]
    gamma_M1 = steel["gamma_M1"]
    
    sec = get_full_section_properties(
        purlin_input.section_type, purlin_input.section_name,
        purlin_input.steel_grade,
    )
    
    Weff_y = sec.Weff_y_com if sec.Weff_y_com else sec.Wy_el
    Weff_y_ten = sec.Weff_y_ten if sec.Weff_y_ten else sec.Wy_el
    Iy_eff = sec.Iy_eff if sec.Iy_eff else sec.Iy
    
    loads = calc_load_combinations(purlin_input)
    gk = loads["gk"]
    qk_imp = loads["qk_imp"]
    qk_snow = loads["qk_snow"]
    qk_wind = loads["qk_wind"]
    M_ed_down = loads["M_ed_down"]
    M_ed_uplift = loads["M_ed_uplift"]
    V_ed_down = loads["V_ed_down"]
    V_ed_uplift = loads["V_ed_uplift"]
    q_sls = loads["q_sls"]
    
    # Bending resistance (6.1.4)
    Weff_min = min(Weff_y, Weff_y_ten)
    Mc_Rd = Weff_min * fy / gamma_M0 / 1e6
    ur_bending_down = abs(M_ed_down) / Mc_Rd if Mc_Rd > 0 else float("inf")
    
    # Shear resistance (6.1.5)
    hw = sec.h - 2 * sec.t_corr
    tw = sec.t_corr
    lambda_w = 0.346 * (hw / tw) * math.sqrt(fy / E)
    if hw / tw <= 0.83 * eps:
        fbv = fy / math.sqrt(3)
    else:
        if lambda_w <= 0.83:
            fbv = fy / math.sqrt(3)
        elif lambda_w < 1.08:
            fbv = 0.48 * fy * 0.83 / lambda_w
        else:
            fbv = 0.48 * fy / lambda_w
    Vb_Rd = hw * tw * fbv / gamma_M1 / 1e3
    ur_shear_down = abs(V_ed_down) / Vb_Rd if Vb_Rd > 0 else float("inf")
    ur_shear_uplift = abs(V_ed_uplift) / Vb_Rd if Vb_Rd > 0 else float("inf")
    ur_shear = max(ur_shear_down, ur_shear_uplift)
    
    # LTB for uplift (6.2)
    L_span = purlin_input.span * 1000
    sag_bar = purlin_input.sag_bar
    if sag_bar == SagBarArrangement.NONE:
        L_cr = L_span
    elif sag_bar == SagBarArrangement.MIDSPAN:
        L_cr = L_span / 2
    elif sag_bar == SagBarArrangement.THIRD_POINTS:
        L_cr = L_span / 3
    elif sag_bar == SagBarArrangement.QUARTER_POINTS:
        L_cr = L_span / 4
    else:
        L_cr = L_span
    
    C1 = 1.0
    Iz = sec.Iz
    Iw = sec.Iw
    It = sec.It
    G = steel["G"]
    
    if Iz > 0 and L_cr > 0:
        Mcr = C1 * (math.pi**2 * E * Iz) / L_cr**2 * math.sqrt(
            Iw / Iz + L_cr**2 * G * It / (math.pi**2 * E * Iz)
        ) / 1e6
    else:
        Mcr = float("inf")
    
    lambda_LT = math.sqrt(Weff_min * fy / (Mcr * 1e6)) if Mcr > 0 else 0
    alpha_LT = 0.34
    lambda_LT0 = 0.4
    beta_LT = 0.75
    
    if lambda_LT <= lambda_LT0:
        chi_LT = 1.0
    else:
        phi_LT = 0.5 * (1 + alpha_LT * (lambda_LT - lambda_LT0) + beta_LT * lambda_LT**2)
        chi_LT = min(1.0, 1.0 / (phi_LT + math.sqrt(phi_LT**2 - beta_LT * lambda_LT**2)))
    
    Mb_Rd = chi_LT * Weff_min * fy / gamma_M1 / 1e6
    
    # Uplift check - use absolute moment magnitude
    ur_bending_uplift = abs(M_ed_uplift) / Mb_Rd if Mb_Rd > 0 else float("inf")
    
    # Combined bending + shear (6.1.6)
    ur_combined = 0.0
    if Vb_Rd > 0:
        if abs(V_ed_down) > 0.5 * Vb_Rd:
            rho_v = (2 * abs(V_ed_down) / Vb_Rd - 1)**2
            Mc_Rd_reduced = min(Mc_Rd, (Weff_min * fy / gamma_M0 / 1e6) * (1 - rho_v))
            ur_combined = abs(M_ed_down) / Mc_Rd_reduced if Mc_Rd_reduced > 0 else float("inf")
        else:
            ur_combined = abs(M_ed_down) / Mc_Rd if Mc_Rd > 0 else float("inf")
    
    # Deflection (SLS)
    L_mm = purlin_input.span * 1000
    delta_actual = 5 * abs(q_sls * 1.0) * L_mm**4 / (384 * E * Iy_eff)
    delta_limit = L_mm / 200.0
    ur_deflection = delta_actual / delta_limit if delta_limit > 0 else float("inf")
    
    max_ur = max(ur_bending_down, ur_bending_uplift, ur_shear, ur_combined, ur_deflection)
    is_ok = max_ur <= 1.0
    
    return DesignResult(
        gk=gk, qk_imp=qk_imp, qk_snow=qk_snow, qk_wind=qk_wind,
        M_ed_down=M_ed_down, M_ed_uplift=M_ed_uplift,
        V_ed_down=V_ed_down, V_ed_uplift=V_ed_uplift,
        Mc_Rd=Mc_Rd, Mb_Rd=Mb_Rd, Vb_Rd=Vb_Rd,
        ur_bending_down=ur_bending_down,
        ur_bending_uplift=ur_bending_uplift,
        ur_shear=ur_shear, ur_combined=ur_combined,
        ur_deflection=ur_deflection,
        delta_actual=delta_actual, delta_limit=delta_limit,
        max_ur=max_ur, is_ok=is_ok,
    )


def format_design_summary(result, lang="en", purlin_input=None, sec=None, steel=None):
    L = purlin_input.span if purlin_input else 0
    lines = []
    
    def w(s):
        lines.append(s)
    
    if lang == "zh":
        # ==================== 中文版 ====================
        w("=" * 60)
        w("          檩条设计详细计算书")
        w("          依据 EN 1993-1-3:2006")
        w("=" * 60)
        w("")
        
        if purlin_input:
            w("一、设计参数")
            w(f"  截面: {purlin_input.section_name}  ({purlin_input.section_type.value})")
            w(f"  钢材: {purlin_input.steel_grade.value}")
            w(f"  跨度: {purlin_input.span:.2f}m  檩距: {purlin_input.spacing:.2f}m  坡度: {purlin_input.roof_pitch:.1f}°")
            w(f"  拉条: {purlin_input.sag_bar.value}")
            w("")
        
        if sec and steel:
            w("二、截面特性")
            w(f"  毛截面面积 A = {sec.A:.0f} mm²")
            w(f"  惯性矩 Iy = {sec.Iy:.0f} mm⁴")
            w(f"  惯性矩 Iz = {sec.Iz:.0f} mm⁴")
            w(f"  弹性模量 Wy,el = {sec.Wy_el:.0f} mm³")
            w(f"  扭转常数 It = {sec.It:.0f} mm⁴")
            w(f"  翘曲常数 Iw = {sec.Iw:.2e} mm⁶")
            if sec.Weff_y_com:
                w(f"  有效模量 Weff,y = {sec.Weff_y_com:.0f} mm³  (EN 1993-1-3 5.5 / EN 1993-1-5)")
            w("")
            w(f"  材料: fy = {steel['fy']} MPa")
            eps = steel['epsilon']
            w(f"         ε = √(235/fy) = {eps:.3f}")
            w(f"         E = {steel['E']} MPa, G = {steel['G']} MPa")
            w(f"         γM0 = {steel['gamma_M0']}, γM1 = {steel['gamma_M1']}")
            w("")
        
        w("三、荷载计算")
        alpha = purlin_input.roof_pitch if purlin_input else 0
        ca = __import__('math').cos(__import__('math').radians(alpha))
        gk = result.gk
        qk_imp = result.qk_imp
        qk_snow = result.qk_snow
        qk_wind = result.qk_wind
        w(f"  永久荷载:")
        w(f"    Gk = {gk:.4f} kN/m  (沿屋面法向)")
        w(f"  活荷载:")
        w(f"    Qk = {qk_imp:.4f} kN/m")
        w(f"  雪荷载 (EN 1991-1-3):")
        w(f"    Sk = {qk_snow:.4f} kN/m ")
        w(f"  风荷载 (EN 1991-1-4):")
        w(f"    Wk = {qk_wind:.4f} kN/m (吸力)")
        w("")
        
        w("四、荷载组合 (EN 1990 Eq 6.10)")
        gamma_G = 1.35
        gamma_G_fav = 1.0
        gamma_Q = 1.5
        psi0_snow = 0.5
        psi0_imp = 0.7
        comb1 = gamma_G * gk + gamma_Q * qk_imp + gamma_Q * psi0_snow * qk_snow
        comb2 = gamma_G * gk + gamma_Q * qk_snow + gamma_Q * psi0_imp * qk_imp
        comb3 = gamma_G * gk + gamma_Q * (qk_imp + qk_snow)
        comb_u = gamma_G_fav * gk - gamma_Q * qk_wind
        q_down = max(comb1, comb2, comb3)
        w(f"  组合1 (活载主导): 1.35×{gk:.4f} + 1.5×{qk_imp:.4f} + 1.5×0.5×{qk_snow:.4f} = {comb1:.4f} kN/m")
        w(f"  组合2 (雪载主导): 1.35×{gk:.4f} + 1.5×{qk_snow:.4f} + 1.5×0.7×{qk_imp:.4f} = {comb2:.4f} kN/m")
        w(f"  组合3 (全活载):  1.35×{gk:.4f} + 1.5×({qk_imp:.4f}+{qk_snow:.4f}) = {comb3:.4f} kN/m")
        w(f"  ──> 向下设计值: q_Ed = {q_down:.4f} kN/m")
        w(f"  组合4 (风吸力): 1.0×{gk:.4f} - 1.5×{qk_wind:.4f} = {comb_u:.4f} kN/m")
        w(f"  ──> 向上设计值: q_Ed,uplift = {abs(comb_u):.4f} kN/m")
        w("")
        
        w("五、内力计算")
        M_ed = result.M_ed_down
        M_up = abs(result.M_ed_uplift)
        V_ed = abs(result.V_ed_down)
        w(f"  跨中弯矩 (向下): M_Ed = q·L²/8 = {q_down:.4f}×{L:.2f}²/8 = {M_ed:.2f} kN·m")
        w(f"  跨中弯矩 (向上): M_Ed,uplift = {abs(comb_u):.4f}×{L:.2f}²/8 = {M_up:.2f} kN·m")
        w(f"  支座剪力 (向下): V_Ed = q·L/2 = {q_down:.4f}×{L:.2f}/2 = {V_ed:.2f} kN")
        w("")
        
        w("六、抗弯承载力验算 (EN 1993-1-3 6.1.4)")
        Mc_Rd = result.Mc_Rd
        w(f"  Mc,Rd = Weff,min × fy / γM0")
        w(f"        = {sec.Weff_y_com if sec and sec.Weff_y_com else sec.Wy_el:.0f} × {steel['fy'] if steel else 355} / {steel['gamma_M0'] if steel else 1.00}")
        w(f"        = {Mc_Rd*1e6:.0f} N·mm = {Mc_Rd:.2f} kN·m")
        ur_d = result.ur_bending_down
        w(f"  M_Ed / Mc,Rd = {M_ed:.2f} / {Mc_Rd:.2f} = {ur_d:.1%}  {'✓' if ur_d<=1 else '✗'}")
        w("")
        
        w("七、侧向扭转屈曲验算 (EN 1993-1-3 6.2)")
        L_span = L * 1000
        sag = purlin_input.sag_bar if purlin_input else None
        if sag and sag.name == "MIDSPAN":
            Lcr = L_span / 2
            n_seg = 2
        elif sag and sag.name == "THIRD_POINTS":
            Lcr = L_span / 3
            n_seg = 3
        elif sag and sag.name == "QUARTER_POINTS":
            Lcr = L_span / 4
            n_seg = 4
        else:
            Lcr = L_span
            n_seg = 1
        w(f"  屈曲长度: Lcr = {L:.3f}m / {n_seg} = {Lcr/1000:.3f}m (拉条{n_seg}段)")
        if sec:
            Iz = sec.Iz
            It = sec.It
            Iw = sec.Iw
            w(f"  Iz = {Iz:.0f} mm⁴")
            w(f"  It = {It:.0f} mm⁴")
            w(f"  Iw = {Iw:.2e} mm⁶")
            E2 = steel['E'] if steel else 210000
            G2 = steel['G'] if steel else 81000
            Wy = sec.Weff_y_com if sec.Weff_y_com else sec.Wy_el
            Mcr_num = __import__('math').pi**2 * E2 * Iz / Lcr**2
            Mcr_sqrt = (Iw/Iz + Lcr**2 * G2 * It / (__import__('math').pi**2 * E2 * Iz)) ** 0.5
            Mcr = Mcr_num * Mcr_sqrt / 1e6
            w(f"  Mcr = C1 × π²×E×Iz / Lcr² × √(Iw/Iz + Lcr²×G×It/(π²×E×Iz)")
            w(f"       = 1.0 × π²×{E2}×{Iz:.0f} / {Lcr:.0f}² × √(....)")
            w(f"       = {Mcr:.2f} kN·m")
            fy2 = steel['fy'] if steel else 355
            lam_LT = (Wy * fy2 / (Mcr * 1e6)) ** 0.5
            w(f"  λLT = √(Wy × fy / Mcr) = √({Wy:.0f}×{fy2}/{Mcr:.2f}×10⁶) = {lam_LT:.3f}")
            alpha_LT = 0.34
            lam0 = 0.4
            if lam_LT <= lam0:
                chi_LT = 1.0
            else:
                phi = 0.5 * (1 + alpha_LT * (lam_LT - lam0) + 0.75 * lam_LT**2)
                chi_LT = min(1.0, 1.0 / (phi + (phi**2 - 0.75 * lam_LT**2)**0.5))
            w(f"  χLT = 1/(φ + √(φ² - β·λLT²)) ... 弯曲线 b (αLT=0.34)")
            w(f"  χLT = {chi_LT:.4f}")
            Mb_Rd = result.Mb_Rd
            w(f"  Mb,Rd = χLT × Weff × fy / γM1 = {chi_LT:.4f}×{Wy:.0f}×{fy2}/{steel['gamma_M1'] if steel else 1.0} = {Mb_Rd:.2f} kN·m")
            ur_ltb = result.ur_bending_uplift
            w(f"  M_Ed,uplift / Mb,Rd = {M_up:.2f} / {Mb_Rd:.2f} = {ur_ltb:.1%}  {'✓' if ur_ltb<=1 else '✗'}")
        w("")
        
        w("八、抗剪验算 (EN 1993-1-3 6.1.5 / EN 1993-1-5 5.3)")
        Vb_Rd = result.Vb_Rd
        ur_v = result.ur_shear
        hw = sec.h - 2*sec.t_corr if sec else 0
        tw = sec.t_corr if sec else 0
        w(f"  腹板: hw = {hw:.1f}mm, tw = {tw:.2f}mm")
        w(f"  hw/tw = {hw/tw:.1f}")
        w(f"  Vb,Rd = {Vb_Rd:.2f} kN")
        w(f"  V_Ed / Vb,Rd = {V_ed:.2f} / {Vb_Rd:.2f} = {ur_v:.1%}  {'✓' if ur_v<=1 else '✗'}")
        w("")
        
        w("九、挠度验算 (SLS)")
        delta = result.delta_actual
        delta_lim = result.delta_limit
        w(f"  标准组合: Gk + Qk + ψ0×Sk = {gk:.3f} + {qk_imp:.3f} + {psi0_snow:.3f}×{qk_snow:.3f} = {gk+qk_imp+psi0_snow*qk_snow:.4f} kN/m")
        w(f"  δ = 5×q×L⁴/(384×E×I) = 5×{gk+qk_imp+psi0_snow*qk_snow:.4f}×{L*1000:.0f}⁴/(384×{steel['E'] if steel else 210000}×{sec.Iy_eff if sec and sec.Iy_eff else (sec.Iy if sec else 1):.0f})")
        w(f"  δ = {delta:.1f} mm")
        w(f"  δ_limit = L / 200 = {L*1000:.0f}/200 = {delta_lim:.0f} mm")
        w(f"  δ / δ_limit = {delta:.1f}/{delta_lim:.1f} = {result.ur_deflection:.1%}  {'✓' if result.ur_deflection<=1 else '✗'}")
        w("")
        
        w("十、汇总")
        w(f"  强度(向下): {result.ur_bending_down:.1%}  {'✓' if result.ur_bending_down<=1 else '✗'}")
        w(f"  LTB(向上):  {result.ur_bending_uplift:.1%}  {'✓' if result.ur_bending_uplift<=1 else '✗'}")
        w(f"  抗剪:       {result.ur_shear:.1%}  {'✓' if result.ur_shear<=1 else '✗'}")
        w(f"  挠度:       {result.ur_deflection:.1%}  {'✓' if result.ur_deflection<=1 else '✗'}")
        w("")
        w(f"  最大利用率: {result.max_ur:.1%}")
        w(f"  结论: {'✓ 通过' if result.is_ok else '✗ 不通过'}")
        w("=" * 60)
    else:
        # ==================== English version ====================
        w("=" * 60)
        w("       Purlin Design Detailed Calculation")
        w("         According to EN 1993-1-3:2006")
        w("=" * 60)
        w("")
        
        if purlin_input:
            w("1. Design Parameters")
            w(f"  Section: {purlin_input.section_name}  ({purlin_input.section_type.value})")
            w(f"  Steel: {purlin_input.steel_grade.value}")
            w(f"  Span: {purlin_input.span:.2f}m  Spacing: {purlin_input.spacing:.2f}m  Pitch: {purlin_input.roof_pitch:.1f}deg")
            w(f"  Sag bars: {purlin_input.sag_bar.value}")
            w("")
        
        if sec and steel:
            w("2. Section Properties")
            w(f"  Gross area A = {sec.A:.0f} mm2")
            w(f"  Second moment Iy = {sec.Iy:.0f} mm4")
            w(f"  Second moment Iz = {sec.Iz:.0f} mm4")
            w(f"  Elastic modulus Wy,el = {sec.Wy_el:.0f} mm3")
            w(f"  Torsion const It = {sec.It:.0f} mm4")
            w(f"  Warping const Iw = {sec.Iw:.2e} mm6")
            if sec.Weff_y_com:
                w(f"  Effective modulus Weff,y = {sec.Weff_y_com:.0f} mm3  (EN 1993-1-3 5.5)")
            w("")
            w(f"  Material: fy = {steel['fy']} MPa")
            eps = steel['epsilon']
            w(f"           eps = sqrt(235/fy) = {eps:.3f}")
            w(f"           E = {steel['E']} MPa, G = {steel['G']} MPa")
            w(f"           gamma_M0 = {steel['gamma_M0']}, gamma_M1 = {steel['gamma_M1']}")
            w("")
        
        w("3. Load Calculations")
        gk = result.gk; qk_i = result.qk_imp; qk_s = result.qk_snow; qk_w = result.qk_wind
        w(f"  Dead load: Gk = {gk:.4f} kN/m")
        w(f"  Imposed:   Qk = {qk_i:.4f} kN/m")
        w(f"  Snow:      Sk = {qk_s:.4f} kN/m (EN 1991-1-3)")
        w(f"  Wind:      Wk = {qk_w:.4f} kN/m (EN 1991-1-4, uplift)")
        w("")
        
        w("4. Load Combinations (EN 1990 Eq 6.10)")
        comb1 = 1.35*gk + 1.5*qk_i + 1.5*0.5*qk_s
        comb2 = 1.35*gk + 1.5*qk_s + 1.5*0.7*qk_i
        comb3 = 1.35*gk + 1.5*(qk_i + qk_s)
        comb_u = 1.0*gk - 1.5*qk_w
        q_down = max(comb1, comb2, comb3)
        w(f"  Comb.1 (imp. lead): {comb1:.4f} kN/m")
        w(f"  Comb.2 (snow lead): {comb2:.4f} kN/m")
        w(f"  Comb.3 (full LL):   {comb3:.4f} kN/m")
        w(f"  ==> q_Ed (down) = {q_down:.4f} kN/m")
        w(f"  Comb.4 (uplift):    {comb_u:.4f} kN/m")
        w(f"  ==> q_Ed (uplift) = {abs(comb_u):.4f} kN/m")
        w("")
        
        w("5. Internal Forces")
        M_ed = result.M_ed_down; M_up = abs(result.M_ed_uplift); V_ed = abs(result.V_ed_down)
        w(f"  M_Ed (down)  = q*L2/8 = {q_down:.3f}*{L:.2f}2/8 = {M_ed:.2f} kNm")
        w(f"  M_Ed (uplift) = {abs(comb_u):.3f}*{L:.2f}2/8 = {M_up:.2f} kNm")
        w(f"  V_Ed = q*L/2 = {q_down:.3f}*{L:.2f}/2 = {V_ed:.2f} kN")
        w("")
        
        w("6. Bending Check (EN 1993-1-3 6.1.4)")
        Mc_Rd = result.Mc_Rd; ur_d = result.ur_bending_down
        w(f"  Mc,Rd = Weff x fy / gamma_M0 = {Mc_Rd:.2f} kNm")
        w(f"  M_Ed/Mc,Rd = {M_ed:.2f}/{Mc_Rd:.2f} = {ur_d:.1%}  {'OK' if ur_d<=1 else 'FAIL'}")
        w("")
        
        w("7. LTB Check (EN 1993-1-3 6.2)")
        sag = purlin_input.sag_bar if purlin_input else None
        Lcr = L*1000
        n_seg = 1
        if sag:
            if sag.name == "MIDSPAN": Lcr, n_seg = L*500, 2
            elif sag.name == "THIRD_POINTS": Lcr, n_seg = L*1000/3, 3
            elif sag.name == "QUARTER_POINTS": Lcr, n_seg = L*250, 4
        w(f"  Lcr = {Lcr/1000:.3f}m ({n_seg} segments with sag bars)")
        Mb_Rd = result.Mb_Rd; ur_ltb = result.ur_bending_uplift
        w(f"  Mb,Rd = chi_LT x Weff x fy / gamma_M1 = {Mb_Rd:.2f} kNm")
        w(f"  M_Ed/Mb,Rd = {M_up:.2f}/{Mb_Rd:.2f} = {ur_ltb:.1%}  {'OK' if ur_ltb<=1 else 'FAIL'}")
        w("")
        
        w("8. Shear Check (EN 1993-1-3 6.1.5)")
        Vb_Rd = result.Vb_Rd; ur_v = result.ur_shear
        hw = sec.h - 2*sec.t_corr if sec else 0
        w(f"  Web: hw={hw:.1f}mm  hw/tw={hw/sec.t_corr:.1f}" if sec and sec.t_corr>0 else "")
        w(f"  Vb,Rd = {Vb_Rd:.2f} kN")
        w(f"  V_Ed/Vb,Rd = {V_ed:.2f}/{Vb_Rd:.2f} = {ur_v:.1%}  {'OK' if ur_v<=1 else 'FAIL'}")
        w("")
        
        w("9. Deflection Check (SLS)")
        delta = result.delta_actual; delta_lim = result.delta_limit
        w(f"  delta = {delta:.1f} mm")
        w(f"  delta_lim = L/200 = {L*1000:.0f}/200 = {delta_lim:.0f} mm")
        w(f"  delta/delta_lim = {result.ur_deflection:.1%}  {'OK' if result.ur_deflection<=1 else 'FAIL'}")
        w("")
        
        w("10. Summary")
        w(f"  Bending (down): {result.ur_bending_down:.1%}  {'OK' if result.ur_bending_down<=1 else 'FAIL'}")
        w(f"  LTB (uplift):   {result.ur_bending_uplift:.1%}  {'OK' if result.ur_bending_uplift<=1 else 'FAIL'}")
        w(f"  Shear:          {result.ur_shear:.1%}  {'OK' if result.ur_shear<=1 else 'FAIL'}")
        w(f"  Deflection:     {result.ur_deflection:.1%}  {'OK' if result.ur_deflection<=1 else 'FAIL'}")
        w("")
        w(f"  Max UR: {result.max_ur:.1%}")
        w(f"  Result: {'PASS' if result.is_ok else 'FAIL'}")
        w("=" * 60)
    
    return "\n".join(lines)