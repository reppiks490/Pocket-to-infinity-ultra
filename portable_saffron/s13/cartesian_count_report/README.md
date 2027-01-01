# Exact count report
Saffron S13 original passive HTML using exact S08 ledger (#807) and S14 ordinal preview (#811). Python 3 standard library. Run python3 -B count_report.py < example.json > example.html; python3 -B -m unittest -v. Complete and sparse examples. All table fields exactly compared using HTMLParser, max 1110 x14 ledger; first 64 of 1024 bars clearly identified, no claim of numeric spacing. Three test methods, oversize refusal, markup escaped, no external assets or scripts. Readable full table with literal typed counts; actual browser and accessibility not tested. No inferred missing observations or prediction. Integration review only.
2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c  count_composition.py
556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9  count_coverage.py
f150b1e630529b9689193f8d4c81c0f0138e32731fe154ae9a96ce6445ef5b23  count_csv.py
6e73e46623150581029f3bcdb92f57f5e32ea4f5888973f4fb536d9a13abeb81  count_report.py
09a5dad7fcac3af95606dd56807db7956230084fecb4d26d2663afc3182bd5e8  geometry.py
75f8c51feb9fbd7700671e4cb7e07a388e4437a0ab5c2c866492d5e5b0b54c82  test_report.py
ba50db9efda4eeebb07f96cffbf862c51bd8625bebc17d93b7b3fc513690605f  complete.json
98989eb0ba6b66d211aa986c5b06dfa7a34a6c0f184058ec2bf6fb0124df2672  example.json
16bf48cc91c11020d30b153b79e3ab25d17e01a593c9faae59ce41d8d674ecd4  complete.html
74d1d15ee7111bc1505df0b5ff19e1588ed3ddd82360c0352391a53b9ddfb09d  example.html
