import importlib.metadata as md, io
from Bio.Seq import Seq
from Bio import SeqIO
prot = str(Seq("ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG").translate())
rec = next(SeqIO.parse(io.StringIO(">smoke\nACGTACGT\n"), "fasta"))
assert prot.startswith("MAIVMGR") and str(rec.seq) == "ACGTACGT", (prot, rec.seq)
print("PASS biopython", md.version("biopython"), "translation", prot, "fasta", rec.id, str(rec.seq))
print("QUALIFICATION: full offline Seq translation + FASTA parse on synthetic sequence")
