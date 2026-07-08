"""
Load calculation per EN 1991.

EN 1991-1-3: Snow loads
EN 1991-1-4: Wind actions
EN 1990:     Load combinations
"""

from __future__ import annotations
import math

from .models import (
    TerrainCategory, RoofType, SnowLoadZone, WindZone,
    SagBarArrangement, SupportCondition, PurlinDesignInput,
    SectionType,
)


# ===========================================================================
# EN 1991-1-4: Wind Loads
# ===========================================================================

# Basic wind velocity for each zone (m/s)
WIND_VELOCITY_MAP = {
    WindZone.ZONE_1: 22.0,
    WindZone.ZONE_2: 24.0,
    WindZone.ZONE_3: 26.0,
    WindZone.ZONE_4: 28.0,
    WindZone.ZONE_5: 30.0,
}

# Terrain parameters (EN 1991-1-4 Table 4.1)
# z0 = roughness length, z_min = minimum height
TERRAIN_PARAMS = {
    TerrainCategory.ZERO:  {"z0": 0.003,  "z_min": 1.0},
    TerrainCategory.I:     {"z0": 0.01,   "z_min": 1.0},
    TerrainCategory.II:    {"z0": 0.05,   "z_min": 2.0},
    TerrainCategory.III:   {"z0": 0.3,    "z_min": 5.0},
    TerrainCategory.IV:    {"z0": 1.0,    "z_min": 10.0},
}


def calc_wind_pressure(
    wind_velocity: float,
    terrain: TerrainCategory,
    building_height: float,
) -> tuple:
    """Calculate peak velocity pressure qp(z) per EN 1991-1-4.
    
    Returns
    -------
    (qp, vb) where qp = peak velocity pressure (kN/m²), vb = basic wind velocity (m/s)
    """
    rho_air = 1.25  # kg/m³  (EN 1991-1-4 4.5)
    
    # Basic wind velocity vb (EN 1991-1-4 4.2)
    vb = wind_velocity
    
    # Basic velocity pressure qb (EN 1991-1-4 4.5(1))
    qb = 0.5 * rho_air * vb**2 / 1000  # kN/m²
    
    # Terrain roughness factors
    # z0 and z_min from table
    tp = TERRAIN_PARAMS[terrain]
    z0 = tp["z0"]
    z_min = tp["z_min"]
    
    # Reference height ze = max(building_height, z_min)
    ze = max(building_height, z_min)
    
    # Terrain factor kr (EN 1991-1-4 Eq 4.5)
    z0_II = 0.05  # roughness length for Terrain Category II
    kr = 0.19 * (z0 / z0_II)**0.07
    
    # Roughness factor cr(z) (EN 1991-1-4 Eq 4.4)
    if z0 > 0:
        cr_z = kr * math.log(ze / z0)
    else:
        cr_z = 1.0
    cr_z = max(cr_z, 0.1)
    
    # Orography factor c0(z) - assume flat terrain
    c0_z = 1.0
    
    # Mean wind velocity vm(z) (EN 1991-1-4 Eq 4.3)
    vm_z = cr_z * c0_z * vb
    
    # Turbulence intensity Iv(z) (EN 1991-1-4 Eq 4.7)
    # For ze >= z_min
    if z0 > 0 and ze > 0:
        Iv_z = 1.0 / (math.log(ze / z0) * c0_z)
    else:
        Iv_z = 0.2
    Iv_z = max(Iv_z, 0.1)
    Iv_z = min(Iv_z, 0.5)
    
    # Peak velocity pressure qp(z) (EN 1991-1-4 Eq 4.8)
    qp_z = (1 + 7 * Iv_z) * 0.5 * rho_air * vm_z**2 / 1000  # kN/m²
    
    return qp_z, vb


def get_roof_external_pressure_coefficients(
    roof_type: RoofType,
    roof_pitch: float,
    h: float,
    b_width: float,
    zone_id: str = "F",
) -> float:
    """Get external pressure coefficient c_pe for roof (EN 1991-1-4 Section 7.2).
    
    Parameters
    ----------
    roof_type : RoofType
    roof_pitch : float in degrees
    h : building height (m)
    b_width : building width (m)
    zone_id : str - roof zone (F, G, H, I for duopitch)
    
    Returns
    -------
    c_pe : external pressure coefficient
    
    Notes
    -----
    For duopitch roofs, zones per EN 1991-1-4 Figure 7.8:
    - F: windward eaves
    - G: windward gable edge (not directly applicable to purlins)
    - H: windward interior (central zone)
    - I: leeward roof
    
    For purlin design, typically use zone H (central windward) for the worst case.
    """
    alpha = roof_pitch
    
    if roof_type == RoofType.FLAT and alpha <= 5.0:
        alpha = 0.0
        # Flat roof C_pe per EN 1991-1-4 Table 7.1
        c_pe_vals = {"F": -1.8, "G": -1.2, "H": -0.7, "I": -0.2}
        return c_pe_vals.get(zone_id, -0.7)
    
    elif roof_type == RoofType.DUOPITCH:
        # Duopitch roof per EN 1991-1-4 Table 7.4a
        # For each zone and pitch angle
        
        # Interpolation/extrapolation from the table
        # Table gives coefficients for alpha = -5°, 0°, 5°, 15°, 30°, 45°, 60°, 75°
        alpha_vals = [-5, 0, 5, 15, 30, 45, 60, 75]
        
        # c_pe values for each zone: {zone: [values at each alpha]}
        table_data = {
            "F": {
                "downward": [None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                "uplift": [None, -1.8, -1.6, -1.3, -1.1, -0.9, -0.7, -0.5],
            },
            "G": {
                "downward": [None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                "uplift": [None, -1.2, -1.3, -1.3, -1.1, -0.9, -0.7, -0.5],
            },
            "H": {
                "downward": [None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                "uplift": [None, -0.7, -0.7, -0.7, -0.6, -0.5, -0.4, -0.3],
            },
            "I": {
                "downward": [None, None, None, -0.6, -0.5, -0.4, -0.3, -0.2],
                "uplift": [None, -0.2, -0.2, -0.2, -0.2, -0.2, -0.2, -0.2],
            },
        }
        
        if zone_id in table_data:
            # Determine windward/leeward
            # For purlin design, we use the worst case (uplift)
            # c_pe (uplift) is the most negative value for the zone
            cpe_list = table_data[zone_id]["uplift"]
            # Linear interpolation
            filtered = [(a, c) for a, c in zip(alpha_vals, cpe_list) if c is not None]
            if not filtered:
                return -0.7
            
            alphas_f, cpes_f = zip(*filtered)
            if alpha <= alphas_f[0]:
                return cpes_f[0]
            elif alpha >= alphas_f[-1]:
                return cpes_f[-1]
            else:
                for i in range(len(alphas_f) - 1):
                    if alphas_f[i] <= alpha <= alphas_f[i + 1]:
                        t = (alpha - alphas_f[i]) / (alphas_f[i + 1] - alphas_f[i])
                        return cpes_f[i] + t * (cpes_f[i + 1] - cpes_f[i])
                return cpes_f[-1]
        return -0.7
    
    elif roof_type == RoofType.MONOPITCH:
        # Monopitch roof per EN 1991-1-4 Table 7.2
        # Zones: F (windward edge), G (leeward edge), H (central)
        if zone_id == "F":
            cpe = -0.5 if alpha >= 15 else -1.0 + alpha * (0.5 / 15)
        elif zone_id == "G":
            cpe = -0.5 if alpha >= 15 else -1.0 + alpha * (0.5 / 15)
        elif zone_id == "H":
            cpe = -0.3 if alpha >= 15 else -0.6 + alpha * (0.3 / 15)
        else:
            cpe = -0.7
        return cpe
    
    return -0.7


def calc_wind_load_on_purlin(
    purlin_input: PurlinDesignInput,
) -> tuple:
    """Calculate wind load on a single purlin.
    
    Returns (w_wind_uplift_kN_per_m, w_wind_downward_kN_per_m, qp_kN_per_m2, vb_m_s).
    
    Wind load on purlin = qp(ze) * c_pe * purlin_spacing (kN/m)
    """
    # Get wind velocity
    if purlin_input.wind_zone == WindZone.CUSTOM:
        vb = purlin_input.wind_velocity_custom
    else:
        vb = WIND_VELOCITY_MAP[purlin_input.wind_zone]
    
    # Peak velocity pressure
    qp, _ = calc_wind_pressure(vb, purlin_input.terrain_category, purlin_input.building_height)
    
    # External pressure coefficient
    # For purlin design, the critical case is typically wind uplift
    # Use zone H (central windward) as representative
    c_pe = get_roof_external_pressure_coefficients(
        purlin_input.roof_type,
        purlin_input.roof_pitch,
        purlin_input.building_height,
        purlin_input.building_width,
        purlin_input.wind_zone_roof,
    )
    
    # Internal pressure coefficient (EN 1991-1-4 7.2.9)
    # Assume no dominant openings: c_pi = +0.2 or -0.2 (conservative for uplift: +0.2)
    c_pi = 0.2
    
    # Net pressure coefficient for uplift
    # c_net = c_pe - c_pi (external - internal)
    # For uplift, c_pe is negative, so net is more negative
    c_net_uplift = c_pe - c_pi
    
    # Wind pressure on roof (kN/m²)
    w_wind_uplift = qp * abs(c_net_uplift)
    
    # Convert to line load on purlin (kN/m)
    w_per_m = w_wind_uplift * purlin_input.spacing
    
    return w_per_m, qp, vb


# ===========================================================================
# EN 1991-1-3: Snow Loads
# ===========================================================================

# Characteristic ground snow loads (kN/m²)
SNOW_LOAD_MAP = {
    SnowLoadZone.ZONE_1: 0.5,
    SnowLoadZone.ZONE_2: 1.0,
    SnowLoadZone.ZONE_3: 1.5,
    SnowLoadZone.ZONE_4: 2.0,
    SnowLoadZone.ZONE_5: 2.5,
    SnowLoadZone.ZONE_6: 3.0,
}


def calc_snow_load_on_roof(
    purlin_input: PurlinDesignInput,
) -> float:
    """Calculate snow load on roof (kN/m²) per EN 1991-1-3.
    
    s = μi * Ce * Ct * sk
    
    where:
    - sk = characteristic ground snow load (kN/m²)
    - μi = roof shape coefficient
    - Ce = exposure coefficient (assumed 1.0)
    - Ct = thermal coefficient (assumed 1.0)
    
    Returns snow load on roof in kN/m².
    """
    # Ground snow load
    if purlin_input.snow_zone == SnowLoadZone.CUSTOM:
        sk = purlin_input.snow_load_custom
    else:
        sk = SNOW_LOAD_MAP[purlin_input.snow_zone]
    
    # Roof shape coefficient (EN 1991-1-3 5.3)
    alpha = purlin_input.roof_pitch
    
    if purlin_input.roof_type in [RoofType.FLAT, RoofType.DUOPITCH]:
        # EN 1991-1-3 Table 5.1 for duopitch roofs
        if alpha <= 30:
            mu1 = 0.8
        elif alpha < 60:
            mu1 = 0.8 * (60 - alpha) / 30
        else:
            mu1 = 0.0
    elif purlin_input.roof_type == RoofType.MONOPITCH:
        # EN 1991-1-3 Table 5.1 for monopitch roofs
        if alpha <= 15:
            mu1 = 0.8
        elif alpha < 30:
            mu1 = 0.8 + 0.4 * (alpha - 15) / 15
        elif alpha < 60:
            mu1 = 1.2 * (60 - alpha) / 30
        else:
            mu1 = 0.0
    else:
        mu1 = 0.8
    
    # Exposure coefficient (assume normal - Ce = 1.0)
    Ce = 1.0
    # Thermal coefficient (Ct = 1.0 for normal thermal conditions)
    Ct = 1.0
    
    # Roof snow load
    s = mu1 * Ce * Ct * sk
    
    return s


def calc_snow_load_on_purlin(purlin_input: PurlinDesignInput) -> float:
    """Calculate snow load on purlin (kN/m)."""
    s_roof = calc_snow_load_on_roof(purlin_input)
    return s_roof * purlin_input.spacing


# ===========================================================================
# Load Combinations (EN 1990:2002)
# ===========================================================================

def calc_load_combinations(
    purlin_input: PurlinDesignInput,
) -> dict:
    """Calculate load combinations per EN 1990.
    
    Returns dict with line loads in kN/m:
      - gk: permanent (dead) load
      - qk_imp: imposed load
      - qk_snow: snow load
      - qk_wind: wind load
      - M_ed_down: ULS moment - downward (kN·m)
      - M_ed_uplift: ULS moment - uplift (kN·m)
      - V_ed_down: ULS shear - downward (kN)
      - V_ed_uplift: ULS shear - uplift (kN)
    """
    span = purlin_input.span
    spacing = purlin_input.spacing
    pitch_rad = math.radians(purlin_input.roof_pitch)
    
    # --- Permanent load ---
    # Purlin self-weight (estimated, will be refined after section selection)
    # For now, assume ~8 kg/m ≈ 0.08 kN/m, will be recalculated
    purlin_sw_guess = 0.15  # kN/m (approximate)
    
    # Roof dead load
    roof_dead = purlin_input.dead_load_roof * spacing  # kN/m (along slope)
    
    # Total permanent load (along slope)
    gk_along = roof_dead + purlin_sw_guess  # kN/m along roof slope
    
    # Convert to horizontal projection for bending
    # For purlin design, the load component normal to the roof is:
    gk = gk_along * math.cos(pitch_rad)  # kN/m normal to roof
    
    # --- Imposed load ---
    # Imposed load on roof per EN 1991-1-1 (typically 0.6 kN/m² for inaccessible roofs)
    qk_imp_along = purlin_input.imposed_load * spacing  # kN/m along slope
    qk_imp = qk_imp_along * math.cos(pitch_rad)  # kN/m normal to roof
    
    # --- Snow load ---
    s_roof = calc_snow_load_on_roof(purlin_input)
    qk_snow_along = s_roof * spacing  # kN/m along slope
    qk_snow = qk_snow_along * math.cos(pitch_rad)  # kN/m normal to roof
    
    # --- Wind load ---
    qk_wind, qp_vb, vb_v = calc_wind_load_on_purlin(purlin_input)
    # Wind is already calculated as normal to roof (using net pressure coefficient)
    
    # --- EN 1990 load combinations ---
    # STR limit state - fundamental combinations (Eq 6.10)
    # γ_G * G + γ_Q * Q + γ_Q * ψ0 * S (when Q is leading)
    # γ_G * G + γ_Q * S + γ_Q * ψ0 * Q (when S is leading)
    # γ_G * G + γ_Q * W (when W is leading)
    # For simplicity: use the conservative approach
    
    gamma_G = 1.35  # unfavorable permanent
    gamma_G_fav = 1.0  # favorable permanent (for uplift)
    gamma_Q = 1.5  # variable
    psi0_imp = 0.7  # EN 1990 Table A1.1 - for imposed load on roofs (Category H)
    psi0_snow = 0.5  # for snow (at altitudes < 1000m)
    psi0_wind = 0.6  # for wind
    
    # Comb 1: Imposed leading (downward)
    # 1.35G + 1.5Q_imp + 1.5*ψ0*S
    q_uls_down_1 = gamma_G * gk + gamma_Q * qk_imp + gamma_Q * psi0_snow * qk_snow
    
    # Comb 2: Snow leading (downward)
    # 1.35G + 1.5S + 1.5*ψ0*Q_imp
    q_uls_down_2 = gamma_G * gk + gamma_Q * qk_snow + gamma_Q * psi0_imp * qk_imp
    
    # Comb 3: Both snow and imposed (downward)
    # 1.35G + 1.5*Q_imp + 1.5*S
    q_uls_down_3 = gamma_G * gk + gamma_Q * (qk_imp + qk_snow)
    
    # Uplift: Wind leading
    # 1.0G + 1.5W (favorable permanent, unfavorable wind)
    q_uls_uplift = gamma_G_fav * gk - gamma_Q * qk_wind
    
    # Take the most severe downward combination
    q_uls_down = max(q_uls_down_1, q_uls_down_2, q_uls_down_3)
    
    # Uplift (negative = upward)
    q_uls_uplift = q_uls_uplift  # upward load (typically negative = suction)
    
    # --- Bending moments ---
    # For simply supported beam
    M_ed_down = q_uls_down * span**2 / 8.0  # kN·m
    M_ed_uplift = q_uls_uplift * span**2 / 8.0  # kN·m (upward, positive = uplift)
    
    # Shear
    V_ed_down = q_uls_down * span / 2.0  # kN
    V_ed_uplift = abs(q_uls_uplift) * span / 2.0  # kN
    
    # Serviceability combinations (characteristic)
    # SLS: G + Q_imp + ψ0*S (characteristic combination)
    q_sls = gk + qk_imp + psi0_snow * qk_snow
    
    return {
        "gk": gk,
        "qk_imp": qk_imp,
        "qk_snow": qk_snow,
        "qk_wind": qk_wind,
        "q_uls_down": q_uls_down,
        "q_uls_uplift": q_uls_uplift,
        "q_sls": q_sls,
        "M_ed_down": M_ed_down,
        "M_ed_uplift": M_ed_uplift,
        "V_ed_down": V_ed_down,
        "V_ed_uplift": V_ed_uplift,
    }


# ===========================================================================
# Utility
# ===========================================================================

WIND_ZONE_OPTIONS = {
    "Zone 1 (22 m/s)": WindZone.ZONE_1,
    "Zone 2 (24 m/s)": WindZone.ZONE_2,
    "Zone 3 (26 m/s)": WindZone.ZONE_3,
    "Zone 4 (28 m/s)": WindZone.ZONE_4,
    "Zone 5 (30 m/s)": WindZone.ZONE_5,
    "自定义": WindZone.CUSTOM,
}

SNOW_ZONE_OPTIONS = {
    "Zone 1 (sk=0.5 kN/m²)": SnowLoadZone.ZONE_1,
    "Zone 2 (sk=1.0 kN/m²)": SnowLoadZone.ZONE_2,
    "Zone 3 (sk=1.5 kN/m²)": SnowLoadZone.ZONE_3,
    "Zone 4 (sk=2.0 kN/m²)": SnowLoadZone.ZONE_4,
    "Zone 5 (sk=2.5 kN/m²)": SnowLoadZone.ZONE_5,
    "Zone 6 (sk=3.0 kN/m²)": SnowLoadZone.ZONE_6,
    "自定义": SnowLoadZone.CUSTOM,
}

TERRAIN_OPTIONS = {
    "0 - 海域": TerrainCategory.ZERO,
    "I - 开阔湖泊/海岸": TerrainCategory.I,
    "II - 开阔乡村（有低矮植被）": TerrainCategory.II,
    "III - 郊区/森林/住宅区": TerrainCategory.III,
    "IV - 城市区域": TerrainCategory.IV,
}
