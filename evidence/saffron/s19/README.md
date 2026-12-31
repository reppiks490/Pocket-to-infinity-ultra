# Saffron S19 — merged precision fix independently verified

Target main 76c23a96991d2fc15d270f525f07d394c73cea4b, PR144; safe source JS blob577f60fc562d8173820c25de46220bb2a5056e3d SHA ca16e3575b12b9278d8a0bb7cd3632a768b73e0d6b1a439347ace75df65b66c8; Python blob04766841d83b11ab301b8f628cc49052230cc4e1 SHA d4ab5b5ae684c9170afa697f0d5afdd2ef26c080c4b64d66f4483ec3679c07a6. Original PR74 measured four tiny nonzero expected results rounded to zero; PR143 showed both languages shared this result. Exact merged source checked from clean ZIP with SHA-256 manifest, independently reran the nine original positive perturbations at strict relative 1e-12 absolute 0: 9/9 Python, 9/9 JavaScript, all four formerly zero values now correct nonzero values. No runtime deployment, provider or hardware claim. GitHub transport: Saffron-S19-precision-replay.zip.b64 is standard base64 of the complete ZIP. Decode with `base64 -d Saffron-S19-precision-replay.zip.b64 > Saffron-S19-precision-replay.zip` (or any standard base64 decoder), then verify checksum. Direct Git object commit was blocked; this uses a normal isolated branch and text contents API instead. ZIP 11491 bytes SHA125136e0185fce583c8ea9804af36e4f34a8abd05f9a3172e6e5619c376dc413. Source-only, original synthetic receipt included. Verify ZIP checksum, extract to empty directory, sha256sum -c SHA256SUMS, python3 -B replay.py, node replay.mjs. Python3.12.16, Node24.24.0. Exact result receipts SHA d18d3d2c9f4bac4b815926876da986acdf430544df4dd3f0a7f2f4ddbf92fe08 and 4d06d3c61006b38dcf8e64aa79526d6321034e64310c48c0db7ec75d31423928. Next shared integration lead decide release/host verification; no release authorization.

Results (separate JSON objects):
```
{
  "target": "76c23a96991d2fc15d270f525f07d394c73cea4b",
  "python": "3.12.16",
  "cases": [
    {
      "id": "S01-dynamic-range--10",
      "old": 1.3486991523486091e-06,
      "expected": 1.348699152348609e-06,
      "fixed": 1.348699152348609e-06,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--16",
      "old": 2.1073424255447017e-08,
      "expected": 2.1073424255447014e-08,
      "fixed": 2.1073424255447014e-08,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--20",
      "old": 1.3170890159654386e-09,
      "expected": 1.3170890159654384e-09,
      "fixed": 1.3170890159654384e-09,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--22",
      "old": 3.2927225399135965e-10,
      "expected": 3.292722539913596e-10,
      "fixed": 3.292722539913596e-10,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--23",
      "old": 1.6463612699567982e-10,
      "expected": 1.646361269956798e-10,
      "fixed": 1.646361269956798e-10,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--24",
      "old": 0,
      "expected": 8.23180634978399e-11,
      "fixed": 8.23180634978399e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--25",
      "old": 0,
      "expected": 4.115903174891995e-11,
      "fixed": 4.115903174891995e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--26",
      "old": 0,
      "expected": 2.0579515874459975e-11,
      "fixed": 2.0579515874459975e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--28",
      "old": 0,
      "expected": 5.144878968614994e-12,
      "fixed": 5.144878968614994e-12,
      "strictMatch": true
    }
  ],
  "passCount": 9,
  "failCount": 0
}
{
  "target": "76c23a96991d2fc15d270f525f07d394c73cea4b",
  "node": "v24.24.0",
  "cases": [
    {
      "id": "S01-dynamic-range--10",
      "old": 0.0000013486991523486091,
      "expected": 0.000001348699152348609,
      "fixed": 0.000001348699152348609,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--16",
      "old": 2.1073424255447017e-8,
      "expected": 2.1073424255447014e-8,
      "fixed": 2.1073424255447014e-8,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--20",
      "old": 1.3170890159654386e-9,
      "expected": 1.3170890159654384e-9,
      "fixed": 1.3170890159654384e-9,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--22",
      "old": 3.2927225399135965e-10,
      "expected": 3.292722539913596e-10,
      "fixed": 3.292722539913596e-10,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--23",
      "old": 1.6463612699567982e-10,
      "expected": 1.646361269956798e-10,
      "fixed": 1.646361269956798e-10,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--24",
      "old": 0,
      "expected": 8.23180634978399e-11,
      "fixed": 8.23180634978399e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--25",
      "old": 0,
      "expected": 4.115903174891995e-11,
      "fixed": 4.115903174891995e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--26",
      "old": 0,
      "expected": 2.0579515874459975e-11,
      "fixed": 2.0579515874459975e-11,
      "strictMatch": true
    },
    {
      "id": "S01-dynamic-range--28",
      "old": 0,
      "expected": 5.144878968614994e-12,
      "fixed": 5.144878968614994e-12,
      "strictMatch": true
    }
  ],
  "passCount": 9,
  "failCount": 0
}
```
