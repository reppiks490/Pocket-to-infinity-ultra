import importlib.metadata as md
from rdkit import Chem
from rdkit.Chem import Descriptors
m = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")
assert m is not None
mw = Descriptors.MolWt(m)
assert 179 < mw < 181, mw
print("PASS rdkit", md.version("rdkit"), "aspirin atoms", m.GetNumAtoms(), "MolWt", round(mw, 2))
print("QUALIFICATION: full offline SMILES parse + descriptor computation on synthetic molecule")
