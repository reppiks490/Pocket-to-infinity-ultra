# T-001 archive verification · snapshot-20261230T021838Z

Completed 2026-12-30 after the 501 ACCESS.md links appeared.

## Evidence

- ACCESS.md listed all 501 contiguous 50 MiB chunk links, part0000 through part0500.
- Downloaded and streamed all 501 chunks in order. The contiguous 26,227,178,829-byte body was not stored on the workspace disk.
- Reassembled the byte stream logically into the 14 original SHA256SUMS groups. Each group matched the published legacy per-part digest.
- The authenticated whole-archive SHA-256 from SHA256SUMS, `8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7`, matches ACCESS.md.
- Generated `SHA256SUMS.snapshot-20261230T021838Z` with all 501 new chunk digests plus the verified whole-archive digest. It is committed on main in commit `155fb4f1fd676b0f81b82a75ccf7d37594ce2d70`.
- No parts were unpacked or executed. No credentials, orders, or live trading were used.

## Original group verification

| Group | 50 MiB parts | Bytes | Verified SHA-256 |
|---:|:---|---:|:---|
| 1 | 0000–0037 | 1992294400 | 0989ade796a86ec43dd792e1ee2d4352c162347391af153259a3efedfaedd415 |
| 2 | 0038–0075 | 1992294400 | 68d2c39a7e80d09274b15994a4136f0a1bf5b393304cf2a990bea42ffec76be9 |
| 3 | 0076–0113 | 1992294400 | 3ba20f88e68dc44338c376767c7d5bf140889fe2b9c806e5a3b5fb1bcd0895a3 |
| 4 | 0114–0151 | 1992294400 | 72899bd5c54ab3b55ad12c935268477d971871af80f68f4688388505d35b882c |
| 5 | 0152–0189 | 1992294400 | 9f54c98ade99cac0ca66e303f5a86a87bdf7225f50598af394646c9e95895e68 |
| 6 | 0190–0227 | 1992294400 | 5b8127f54d42b259f979034280a3524a604361bcee3223d24616436e8c3d8986 |
| 7 | 0228–0265 | 1992294400 | 56ac5a8b8d96567146ca90efb513da86e280ed0121c6755b2f3f87022cbb0a73 |
| 8 | 0266–0303 | 1992294400 | 3711c8700f9ba69063a86667d15ef99e36d19920cc55fc8873bea72bd1b13db5 |
| 9 | 0304–0341 | 1992294400 | a2ee120231664390607d6548df1c4970912369bbe7f9b9ab8dc7f5febce08497 |
| 10 | 0342–0379 | 1992294400 | 5d546e2f98b15ebb0220a6aaac2cab503bf3933a40a5f51f187bf5e72f159adb |
| 11 | 0380–0417 | 1992294400 | 766360a95cb015137568c7861d3e3a2427ed81f3748786599b479f509a4abcf1 |
| 12 | 0418–0455 | 1992294400 | 3477f9f0233a9ffef034902779504699cdeef5dc2754fb0e46d126bc64dee258 |
| 13 | 0456–0493 | 1992294400 | ee5cf719582a0d664a4cedc5c8feaed463906a5b8cadb8f03b82ac69008e1db7 |
| 14 | 0494–0500 | 327351629 | 65ed7807badf7df082069426a6581e65bf084242f1d0408c3fafd648f098a93e |

## Release upload status

The draft release tag `snapshot-2026-12-29` exists. `gh release upload` failed with HTTP 401 from uploads.github.com using the current GitHub CLI credential. The draft has zero assets and remains unpublished. A GitHub identity with release-asset upload authorization is required to finish T-001.