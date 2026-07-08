"""
Material properties - Steel grades per EN 1993-1-1 Table 3.1.
"""

from .models import SteelGrade


STEEL_PROPERTIES = {
    SteelGrade.S235: {
        "fy": 235,
        "fu": 360,
        "E": 210000,
        "G": 81000,
        "nu": 0.3,
        "gamma_M0": 1.00,
        "gamma_M1": 1.00,
        "gamma_M2": 1.25,
        "rho": 7850,
    },
    SteelGrade.S275: {
        "fy": 275,
        "fu": 430,
        "E": 210000,
        "G": 81000,
        "nu": 0.3,
        "gamma_M0": 1.00,
        "gamma_M1": 1.00,
        "gamma_M2": 1.25,
        "rho": 7850,
    },
    SteelGrade.S355: {
        "fy": 355,
        "fu": 510,
        "E": 210000,
        "G": 81000,
        "nu": 0.3,
        "gamma_M0": 1.00,
        "gamma_M1": 1.00,
        "gamma_M2": 1.25,
        "rho": 7850,
    },
    SteelGrade.S460: {
        "fy": 460,
        "fu": 540,
        "E": 210000,
        "G": 81000,
        "nu": 0.3,
        "gamma_M0": 1.00,
        "gamma_M1": 1.00,
        "gamma_M2": 1.25,
        "rho": 7850,
    },
}


def get_steel_props(grade: SteelGrade, t_mm: float = 5.0):
    """Get steel material properties per EN 1993-1-3.
    
    Parameters
    ----------
    grade : SteelGrade
    t_mm : float
        Nominal thickness in mm
    
    Returns
    -------
    dict with material properties
    """
    props = dict(STEEL_PROPERTIES[grade])
    fy = props["fy"]
    
    # EN 1993-1-3 3.2.2: strength reduction for t <= 1mm (rare for purlins)
    if t_mm <= 1.0:
        fy = fy * (0.8 + 0.2 * t_mm)
    
    props["fy"] = fy
    props["epsilon"] = (235 / fy) ** 0.5
    return props


def get_steel_grades_list():
    return [
        ("S235 (fy=235 MPa)", SteelGrade.S235),
        ("S275 (fy=275 MPa)", SteelGrade.S275),
        ("S355 (fy=355 MPa)", SteelGrade.S355),
        ("S460 (fy=460 MPa)", SteelGrade.S460),
    ]
