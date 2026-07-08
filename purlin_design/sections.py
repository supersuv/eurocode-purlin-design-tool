"""
Section database and cross-section properties for cold-formed C and Z purlins.
EN 1993-1-3:2006 Section 5 - Cross-section properties.
"""

from __future__ import annotations
import math
from typing import Dict, List, Tuple, Optional

from .models import SectionType, SectionProperties, SteelGrade
from .materials import get_steel_props


# Section database
# (name, h_mm, b_mm, c_mm, t_mm, r_mm)

_C_SECTIONS = [
    ("C100×50×20×2.0",  100, 50, 20, 2.0, 3.0),
    ("C120×50×20×2.0",  120, 50, 20, 2.0, 3.0),
    ("C120×50×20×2.5",  120, 50, 20, 2.5, 3.0),
    ("C140×50×20×2.0",  140, 50, 20, 2.0, 3.0),
    ("C140×50×20×2.5",  140, 50, 20, 2.5, 3.0),
    ("C150×50×20×2.5",  150, 50, 20, 2.5, 3.0),
    ("C150×50×20×3.0",  150, 50, 20, 3.0, 3.0),
    ("C160×60×20×2.5",  160, 60, 20, 2.5, 3.0),
    ("C160×60×20×3.0",  160, 60, 20, 3.0, 3.0),
    ("C180×60×20×2.5",  180, 60, 20, 2.5, 3.0),
    ("C180×60×20×3.0",  180, 60, 20, 3.0, 3.0),
    ("C200×74×20×2.5",  200, 74, 20, 2.5, 3.0),
    ("C200×74×20×3.0",  200, 74, 20, 3.0, 3.0),
    ("C220×75×20×2.5",  220, 75, 20, 2.5, 3.0),
    ("C220×75×20×3.0",  220, 75, 20, 3.0, 3.0),
    ("C250×75×20×3.0",  250, 75, 20, 3.0, 3.0),
    ("C250×80×25×3.0",  250, 80, 25, 3.0, 3.0),
    ("C300×85×25×3.0",  300, 85, 25, 3.0, 3.0),
]

_Z_SECTIONS = [
    ("Z140×50×20×2.5",  140, 50, 20, 2.5, 3.0),
    ("Z150×50×20×2.5",  150, 50, 20, 2.5, 3.0),
    ("Z160×60×20×2.0",  160, 60, 20, 2.0, 3.0),
    ("Z160×60×20×2.5",  160, 60, 20, 2.5, 3.0),
    ("Z180×60×20×2.5",  180, 60, 20, 2.5, 3.0),
    ("Z180×60×20×3.0",  180, 60, 20, 3.0, 3.0),
    ("Z200×60×20×2.5",  200, 60, 20, 2.5, 3.0),
    ("Z200×74×20×2.5",  200, 74, 20, 2.5, 3.0),
    ("Z200×74×20×3.0",  200, 74, 20, 3.0, 3.0),
    ("Z220×75×20×2.5",  220, 75, 20, 2.5, 3.0),
    ("Z220×75×20×3.0",  220, 75, 20, 3.0, 3.0),
    ("Z250×75×20×3.0",  250, 75, 20, 3.0, 3.0),
    ("Z280×85×25×3.0",  280, 85, 25, 3.0, 3.0),
    ("Z300×85×25×3.0",  300, 85, 25, 3.0, 3.0),
]


def get_section_list(section_type: SectionType):
    db = _C_SECTIONS if section_type == SectionType.C else _Z_SECTIONS
    return [s[0] for s in db]


def _get_section_params(section_type, name):
    db = _C_SECTIONS if section_type == SectionType.C else _Z_SECTIONS
    for s in db:
        if s[0] == name:
            return s[1:]
    raise ValueError(f"Section {name} not found for type {section_type}")


# ---------------------------------------------------------------------------
# Gross cross-section property calculation
# ---------------------------------------------------------------------------

def calc_gross_section_props(section_type, h, b, c, t, r, t_corr=None):
    if t_corr is None:
        t_corr = t
    tc = t_corr
    r_mid = r + tc / 2.0
    if section_type == SectionType.C:
        return _calc_C_props(h, b, c, t, tc, r, r_mid)
    else:
        return _calc_Z_props(h, b, c, t, tc, r, r_mid)


def _calc_C_props(h, b, c, tb_nom, tc, r, r_mid):
    """Calculate C-section (lipped channel) gross properties."""
    bf_width = b - tc
    hp = h - 2 * tc
    cp = c - tc

    A_lip = cp * tc
    z_lip = cp / 2 + tc / 2
    x_lip = -(b - tc / 2)
    Iy_lip = tc * cp**3 / 12
    Iz_lip = cp * tc**3 / 12

    A_bf = bf_width * tc
    z_bf = tc / 2
    x_bf = -(b - tc) / 2
    Iy_bf = tc * bf_width**3 / 12
    Iz_bf = bf_width * tc**3 / 12

    A_web = hp * tc
    x_web = 0
    z_web = h / 2
    Iy_web = tc * hp**3 / 12
    Iz_web = hp * tc**3 / 12

    A_tf = bf_width * tc
    z_tf = h - tc / 2
    x_tf = -(b - tc) / 2
    Iy_tf = tc * bf_width**3 / 12
    Iz_tf = bf_width * tc**3 / 12

    A_tlip = cp * tc
    z_tlip = h - cp / 2 - tc / 2
    x_tlip = -(b - tc / 2)
    Iy_tlip = tc * cp**3 / 12
    Iz_tlip = cp * tc**3 / 12

    corner_len = (math.pi / 2) * r_mid
    A_cb = corner_len * tc
    A_ct = corner_len * tc

    total_A = A_lip + A_bf + A_web + A_tf + A_tlip + 2 * A_cb + 2 * A_ct

    Sz = (A_lip * z_lip + A_bf * z_bf + A_web * z_web +
          A_tf * z_tf + A_tlip * z_tlip +
          2 * A_cb * tc + 2 * A_ct * (h - tc))
    z_cg = Sz / total_A

    Sx = (A_lip * x_lip + A_bf * x_bf + A_web * x_web +
          A_tf * x_tf + A_tlip * x_tlip +
          2 * A_cb * (-b / 2) + 2 * A_ct * (-b / 2))
    y_cg = Sx / total_A

    Iy = (Iy_lip + A_lip * (z_lip - z_cg)**2 +
          Iy_bf + A_bf * (z_bf - z_cg)**2 +
          Iy_web + A_web * (z_web - z_cg)**2 +
          Iy_tf + A_tf * (z_tf - z_cg)**2 +
          Iy_tlip + A_tlip * (z_tlip - z_cg)**2 +
          2 * A_cb * (tc - z_cg)**2 +
          2 * A_ct * (h - tc - z_cg)**2)

    Iz = (Iz_lip + A_lip * (x_lip - y_cg)**2 +
          Iz_bf + A_bf * (x_bf - y_cg)**2 +
          Iz_web + A_web * (x_web - y_cg)**2 +
          Iz_tf + A_tf * (x_tf - y_cg)**2 +
          Iz_tlip + A_tlip * (x_tlip - y_cg)**2 +
          2 * A_cb * (-b / 2 - y_cg)**2 +
          2 * A_ct * (-b / 2 - y_cg)**2)

    z_max = max(h - z_cg, z_cg)
    Wy_el = Iy / z_max
    Wz_el = Iz / max(b + abs(y_cg), abs(y_cg))
    Wy_pl = 1.2 * Wy_el

    sum_lens = 2 * cp + 2 * bf_width + hp + 4 * (math.pi / 2) * r_mid
    It = sum_lens * tc**3 / 3
    Iw = Iy * (h - tc)**2 / 4.0
    mass = total_A * 7850 / 1e6

    return SectionProperties(
        h=h, b=b, c=c, t=tb_nom, t_corr=tc, r=r,
        A=total_A, Iy=Iy, Iz=Iz,
        Wy_el=Wy_el, Wz_el=Wz_el, Wy_pl=Wy_pl,
        y_cg=abs(y_cg), z_cg=z_cg,
        It=It, Iw=Iw, mass_per_m=mass,
    )


def _calc_Z_props(h, b, c, tb_nom, tc, r, r_mid):
    """Calculate Z-section gross properties."""
    bf_width = b - tc
    hp = h - 2 * tc
    cp = c - tc

    A_lip_b = cp * tc
    x_lip_b = -(b - tc / 2)
    z_lip_b = cp / 2 + tc / 2

    A_bf = bf_width * tc
    x_bf = -(b - tc / 2) / 2
    z_bf = tc / 2

    A_web = hp * tc
    x_web = 0
    z_web = h / 2

    A_tf = bf_width * tc
    x_tf = (b - tc / 2) / 2
    z_tf = h - tc / 2

    A_lip_t = cp * tc
    x_lip_t = (b - tc / 2)
    z_lip_t = h - cp / 2 - tc / 2

    corner_len = (math.pi / 2) * r_mid
    A_cb = corner_len * tc
    A_ct = corner_len * tc

    total_A = A_lip_b + A_bf + A_web + A_tf + A_lip_t + A_cb + A_ct

    Sz = (A_lip_b * z_lip_b + A_bf * z_bf + A_web * z_web +
          A_tf * z_tf + A_lip_t * z_lip_t +
          A_cb * tc + A_ct * (h - tc))
    z_cg = Sz / total_A

    Sx = (A_lip_b * x_lip_b + A_bf * x_bf + A_web * x_web +
          A_tf * x_tf + A_lip_t * x_lip_t +
          A_cb * (-(b - tc / 2) / 2) +
          A_ct * ((b - tc / 2) / 2))
    y_cg = Sx / total_A

    Iy = (tc * cp**3 / 12 + A_lip_b * (z_lip_b - z_cg)**2 +
          tc * bf_width**3 / 12 + A_bf * (z_bf - z_cg)**2 +
          tc * hp**3 / 12 + A_web * (z_web - z_cg)**2 +
          tc * bf_width**3 / 12 + A_tf * (z_tf - z_cg)**2 +
          tc * cp**3 / 12 + A_lip_t * (z_lip_t - z_cg)**2 +
          A_cb * (tc - z_cg)**2 + A_ct * (h - tc - z_cg)**2)

    Iz = (cp * tc**3 / 12 + A_lip_b * (x_lip_b - y_cg)**2 +
          bf_width * tc**3 / 12 + A_bf * (x_bf - y_cg)**2 +
          hp * tc**3 / 12 + A_web * (x_web - y_cg)**2 +
          bf_width * tc**3 / 12 + A_tf * (x_tf - y_cg)**2 +
          cp * tc**3 / 12 + A_lip_t * (x_lip_t - y_cg)**2 +
          A_cb * (-(b - tc / 2) / 2 - y_cg)**2 +
          A_ct * ((b - tc / 2) / 2 - y_cg)**2)

    z_max = max(h - z_cg, z_cg)
    Wy_el = Iy / z_max
    Wz_el = Iz / max((b - tc / 2) + abs(y_cg), abs(y_cg))
    Wy_pl = 1.2 * Wy_el

    sum_lens = 2 * cp + 2 * bf_width + hp + math.pi * r_mid
    It = sum_lens * tc**3 / 3
    Iw = Iy * (h - tc)**2 / 6.0
    mass = total_A * 7850 / 1e6

    return SectionProperties(
        h=h, b=b, c=c, t=tb_nom, t_corr=tc, r=r,
        A=total_A, Iy=Iy, Iz=Iz,
        Wy_el=Wy_el, Wz_el=Wz_el, Wy_pl=Wy_pl,
        y_cg=abs(y_cg), z_cg=z_cg,
        It=It, Iw=Iw, mass_per_m=mass,
    )


# ---------------------------------------------------------------------------
# Effective section (EN 1993-1-3 5.5 & EN 1993-1-5)
# ---------------------------------------------------------------------------

def calc_effective_section(sec, sec_type, steel_props):
    fy = steel_props["fy"]
    E = steel_props["E"]
    eps = steel_props["epsilon"]
    nu = steel_props["nu"]
    tc = sec.t_corr
    h = sec.h
    b = sec.b
    c = sec.c

    b_p = b - 2 * tc
    c_p = c - tc
    h_p = h - 2 * tc

    # Edge stiffener (EN 1993-1-3 5.5.3)
    A_s = (b_p + c_p) * tc
    y_s = (b_p * tc * (b_p / 2) + c_p * tc * (b_p + tc / 2)) / A_s if A_s > 0 else 0
    I_s_self = (tc * b_p**3 / 12 + c_p * tc**3 / 12 +
                b_p * tc * (b_p / 2 - y_s)**2 +
                c_p * tc * (b_p + tc / 2 - y_s)**2)

    b1 = b_p
    b2 = h_p
    K1 = (E * tc**3) / (4 * (1 - nu**2)) * (1 / (b1**2 + b2**2)) if (b1 > 0 and b2 > 0) else 1.0
    sigma_cr_s = (2 * math.sqrt(K1 * E * I_s_self)) / (A_s * b1) if (A_s > 0 and b1 > 0) else 1e10

    lambda_d = math.sqrt(fy / sigma_cr_s) if sigma_cr_s > 0 else 0
    if lambda_d <= 0.65:
        chi_d = 1.0
    elif lambda_d < 1.38:
        chi_d = 1.47 - 0.723 * lambda_d
    else:
        chi_d = 0.66 / lambda_d
    chi_d = max(0.1, min(1.0, chi_d))

    # Web effective width
    z_cg_loc = sec.z_cg
    z_comp = z_cg_loc - tc / 2
    z_tens = h - z_cg_loc - tc / 2

    if z_comp <= 0 or z_tens <= 0:
        return (sec.A, sec.Wy_el, sec.Wy_el, sec.Iy)

    psi_w = -z_tens / z_comp
    psi_w = max(-1.0, min(1.0, psi_w))

    if -1.0 <= psi_w <= 1.0:
        k_sigma_w = 7.81 - 6.29 * psi_w + 9.78 * psi_w**2
    else:
        k_sigma_w = 23.9

    lambda_p_w = (h_p / tc) / (28.4 * eps * math.sqrt(k_sigma_w))
    rho_w = 1.0
    threshold = 0.5 + math.sqrt(0.085 - 0.055 * psi_w) if psi_w >= -1 else 0.5
    if lambda_p_w > threshold and lambda_p_w > 0:
        rho_w = min(1.0, (lambda_p_w - 0.055 * (3 + psi_w)) / lambda_p_w**2)
    rho_w = max(0.0, min(1.0, rho_w))

    bc_w = h_p * z_comp / (z_comp + z_tens) if (z_comp + z_tens) > 0 else h_p
    beff_w = rho_w * bc_w
    loss_h = max(0, bc_w - beff_w)

    Iy_eff = sec.Iy
    if loss_h > 0 and bc_w > 0:
        loss_z = z_cg_loc - (bc_w - loss_h / 2)
        A_loss = loss_h * tc
        Iy_eff = sec.Iy - A_loss * loss_z**2

    if chi_d < 1.0:
        stiff_loss_factor = 1.0 - chi_d
        A_stiff = A_s
        z_stiff = h - tc / 2
        Iy_eff -= stiff_loss_factor * A_stiff * (z_stiff - sec.z_cg)**2

    Iy_eff = max(Iy_eff, sec.Iy * 0.5)

    z_max_eff = max(h - sec.z_cg, sec.z_cg)
    Weff_com = Iy_eff / z_max_eff
    Weff_ten = Iy_eff / sec.z_cg

    A_eff = sec.A
    if loss_h > 0:
        A_eff -= loss_h * tc
    if chi_d < 1.0:
        A_eff -= (1.0 - chi_d) * A_s

    return (A_eff, Weff_com, Weff_ten, Iy_eff)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_section_properties(section_type, section_name, section_params=None):
    if section_params:
        h, b, c, t, r_ = (section_params["h"], section_params["b"],
                          section_params["c"], section_params["t"],
                          section_params.get("r", 3.0))
    else:
        h, b, c, t, r_ = _get_section_params(section_type, section_name)
    return calc_gross_section_props(section_type, h, b, c, t, r_)


def get_full_section_properties(section_type, section_name, steel_grade=SteelGrade.S355, section_params=None):
    if section_params:
        h, b, c, t, r_ = (section_params["h"], section_params["b"],
                          section_params["c"], section_params["t"],
                          section_params.get("r", 3.0))
    else:
        h, b, c, t, r_ = _get_section_params(section_type, section_name)
    sec = calc_gross_section_props(section_type, h, b, c, t, r_)
    steel = get_steel_props(steel_grade, t)
    A_eff, Weff_c, Weff_t, Iy_eff = calc_effective_section(sec, section_type, steel)
    sec.A_eff = A_eff
    sec.Weff_y_com = Weff_c
    sec.Weff_y_ten = Weff_t
    sec.Iy_eff = Iy_eff
    return sec
