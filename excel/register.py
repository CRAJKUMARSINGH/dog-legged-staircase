"""Check register, tab verdicts and index wiring.

Full register/tab writer lands with the workbook rework; for now this module
carries the canonical sheet-code -> title map shared by the builder, the
staleness gates and the tests.
"""

TITLES = {
    "CS-01": "Design basis and materials", "CS-02": "Stair geometry",
    "CS-03": "Effective span", "CS-04": "Waist depth",
    "CS-05": "Loads on plan", "CS-06": "Bending moment",
    "CS-07": "Main steel — flight", "CS-08": "Distribution steel",
    "CS-09": "Shear", "CS-10": "Deflection", "CS-11": "Development length",
    "CS-12": "Landing slab", "CS-13": "Landing beam — flexure",
    "CS-14": "Landing beam — torsion", "CS-15": "Landing beam — shear",
    "CS-16": "Masonry bearing", "CS-17": "Column — axial and biaxial",
    "CS-18": "Padstone", "CS-19": "Check register",
}
