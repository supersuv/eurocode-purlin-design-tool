"""
Data structures for purlin design.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SectionType(Enum):
    C = "C"
    Z = "Z"


class SteelGrade(Enum):
    S235 = "S235"
    S275 = "S275"
    S355 = "S355"
    S460 = "S460"


class TerrainCategory(Enum):
    """EN 1991-1-4 Table 4.1 terrain categories."""
    ZERO = "0 - 海域"
    I = "I - 开阔湖泊/海岸"
    II = "II - 开阔乡村（有低矮植被）"
    III = "III - 郊区/森林/住宅区"
    IV = "IV - 城市区域（15%以上建筑高于15m）"


class RoofType(Enum):
    """Roof type for wind pressure calculation."""
    FLAT = "平屋面 (α≤5°)"
    MONOPITCH = "单坡屋面"
    DUOPITCH = "双坡屋面"


class SnowLoadZone(Enum):
    """Simplified snow load zones (characteristic ground snow load sk)."""
    ZONE_1 = "Zone 1 (sk=0.5 kN/m²)"
    ZONE_2 = "Zone 2 (sk=1.0 kN/m²)"
    ZONE_3 = "Zone 3 (sk=1.5 kN/m²)"
    ZONE_4 = "Zone 4 (sk=2.0 kN/m²)"
    ZONE_5 = "Zone 5 (sk=2.5 kN/m²)"
    ZONE_6 = "Zone 6 (sk=3.0 kN/m²)"
    CUSTOM = "自定义"


class WindZone(Enum):
    """Simplified European wind zones (basic wind velocity)."""
    ZONE_1 = "Zone 1 (vb=22 m/s)"
    ZONE_2 = "Zone 2 (vb=24 m/s)"
    ZONE_3 = "Zone 3 (vb=26 m/s)"
    ZONE_4 = "Zone 4 (vb=28 m/s)"
    ZONE_5 = "Zone 5 (vb=30 m/s)"
    CUSTOM = "自定义"


class SagBarArrangement(Enum):
    """Intermediate lateral restraint (sag bar / 拉条) arrangement."""
    NONE = "无拉条"
    MIDSPAN = "跨中一道"
    THIRD_POINTS = "三分点（两道）"
    QUARTER_POINTS = "四分点（三道）"


class SupportCondition(Enum):
    """Support condition."""
    SIMPLE = "简支"
    CONTINUOUS_C = "连续（搭接）"


@dataclass
class SectionProperties:
    """Calculated section properties."""
    h: float                # Total height (mm)
    b: float                # Flange width (mm)
    c: float                # Lip height (mm)
    t: float                # Thickness (mm) - nominal
    t_corr: float           # Thickness - corrosion allowance deducted (mm)
    r: float                # Internal radius (mm)
    A: float                # Gross cross-sectional area (mm²)
    Iy: float               # Second moment about y-y axis (mm⁴)
    Iz: float               # Second moment about z-z axis (mm⁴)
    Wy_el: float            # Elastic section modulus about y-y (mm³)
    Wz_el: float            # Elastic section modulus about z-z (mm³)
    Wy_pl: float            # Plastic section modulus about y-y (mm³)
    y_cg: float             # Centroid distance from left (mm)
    z_cg: float             # Centroid distance from bottom (mm)
    It: float               # Torsion constant (mm⁴)
    Iw: float               # Warping constant (mm⁶)
    mass_per_m: float       # Mass per meter (kg/m)
    # Effective section properties (for bending about y-y)
    A_eff: Optional[float] = None
    Weff_y_com: Optional[float] = None
    Weff_y_ten: Optional[float] = None
    Iy_eff: Optional[float] = None


@dataclass
class DesignResult:
    """Results of design checks."""
    # Loads
    gk: float               # Permanent load (kN/m)
    qk_imp: float           # Imposed load (kN/m)
    qk_snow: float          # Snow load (kN/m)
    qk_wind: float          # Wind load (kN/m) - uplift
    # ULS combinations
    M_ed_down: float
    M_ed_uplift: float
    V_ed_down: float
    V_ed_uplift: float
    # Resistance
    Mc_Rd: float            # Bending moment resistance (kN·m)
    Mb_Rd: float            # LTB resistance - uplift (kN·m)
    Vb_Rd: float            # Shear buckling resistance (kN)
    # Utilization ratios
    ur_bending_down: float
    ur_bending_uplift: float
    ur_shear: float
    ur_combined: float
    ur_deflection: float
    # Deflection
    delta_actual: float
    delta_limit: float
    # Overall
    max_ur: float
    is_ok: bool


@dataclass
class PurlinDesignInput:
    """Complete input for a purlin design check."""
    section_type: SectionType
    section_name: str
    steel_grade: SteelGrade
    span: float
    spacing: float
    roof_pitch: float
    sag_bar: SagBarArrangement
    support_condition: SupportCondition = SupportCondition.SIMPLE
    # Loads
    dead_load_roof: float = 0.15
    imposed_load: float = 0.6
    # Wind
    wind_zone: WindZone = WindZone.ZONE_3
    wind_velocity_custom: float = 26.0
    terrain_category: TerrainCategory = TerrainCategory.II
    building_height: float = 10.0
    building_width: float = 30.0
    roof_type: RoofType = RoofType.DUOPITCH
    wind_zone_roof: str = "F"
    # Snow
    snow_zone: SnowLoadZone = SnowLoadZone.ZONE_2
    snow_load_custom: float = 1.0
    # Deflection limits
    delta_span_ratio_total: float = 200.0
    delta_span_ratio_imposed: float = 250.0
    # LTB restraint
    restraint_factor: float = 1.0
    # Corrosion
    corrosion_mm: float = 0.0
    num_spans: int = 1
