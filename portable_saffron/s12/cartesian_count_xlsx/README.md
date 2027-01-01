# Cartesian count literal workbook
Original Saffron S12 adapter to #807 exact typed ledger and previously reviewed literal writer. Standard library only. Run: python3 -B count_xlsx.py < example.json > example-workbooks.zip; python3 -B -m unittest -v.
Nine parts at maximum 1110 data rows, 127 data rows per workbook except final 94. Each part repeats the 14-column header, all data and type cells literal inline strings; no formulas. Exact XML comparison against CSV, checksums and deterministic archive, 3 methods passed, 3 expected refusals, red missing module. Scope complete vs known subset preserved. No Office/browser/actual host invocation. Input bound 500000 bytes; underlying writer refuses unsupported XML/string sequences and overlong cells rather than changing them. No real-world prediction or assurance. S19 clean package and integration review next.
2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c  count_composition.py
556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9  count_coverage.py
f150b1e630529b9689193f8d4c81c0f0138e32731fe154ae9a96ce6445ef5b23  count_csv.py
08959705418051a936635e0a5bde8896ff8908eb4677ec7385a42be88e4dfb74  count_xlsx.py
c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0  literal_allocation_xlsx.py
6ce2196ce428da21134230275d888a7898c22c75e0d3174559152164a4933d27  test_xlsx.py
315037949410705a34e9e6cc6406700fb18b1a412d5bfd37604445ac32ad78e7  example-workbooks.zip
98989eb0ba6b66d211aa986c5b06dfa7a34a6c0f184058ec2bf6fb0124df2672  example.json
d262b08de8ae265e7b604ecc53bd1bd1b36a5a83c1a58084b7cd83984e4f2dc9  example.manifest.json
