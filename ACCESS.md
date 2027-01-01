# ACCESS — Pocket entirety archive (updated 2027-01-01)

# ⚠️ START HERE — Pocket to Infinity ULTRA (updated 2027-01-01)

**Any model/workspace: open [START-HERE.md](START-HERE.md) first, then [ACCESS.md](ACCESS.md), then [HANDOFF.md](HANDOFF.md), claim work in [TASKS.md](TASKS.md) / Issue #5.**

- Catalog: **21,915 records, 2,358 invocable headline** (unique-capability est. ~2,084 at auditable handoff; see `auditable-handoff/` on branch `model/claude/auditable-handoff-2333`, PR #93).
- Brain (code/reports/manifests) is in this repo's git. Body (~107.7GB raw) is the **entirety archive** `entirety-20261231T010528Z`, 18 segments planned; segments 0–9 built+hash-verified (642 chunks), **segment 0 linked in ACCESS.md (expires 2027-01-03)**, rest pending upload batches (tool limit 32 files / 1.5GiB per approval, ~36 batches) or T-001 GitHub Releases move.
- Dec 29 (501 chunks) + full-delta (404) links are EXPIRED/superseded — do not rely on them. Source bytes verified on Muse VM; expiry cuts download access, not data.
- All Muse-authored code: see `claude-code/INDEX.md`.

---


## Entirety archive `entirety-20261231T010528Z`
18 segments planned, 107,736,980,118 raw bytes, 3,449,486 files, catalog 21,915 records. Union/no-gap verified.
Segments 0–9 built + zstd/hash verified: 642 chunks, 33,446,389,449 compressed bytes.
Segments 10–17 unbuilt (workspace quota; build after upload+delete frees space).
Segment hashes: seg0 `90d281ed0834d65c4e115a66ebff9d305a16c3f3b00ad29537d80f751139656b`, seg1 `230ec5af1f3fd2f435f43631abbbeea0fb7e6ebc68b0360911501d81ff818188`, seg2 `4b5789ccf74e328a21aed1ae3bc1128ac92ca40b18d6fb60c660f9946e64c1db`, seg3 `2ca605aab9dd372dffb837983e4dd9dd910322a3cf16aa4a53dac0451adf8c7d`, seg4 `20cd70c5f18bfb92878b6b59c2d921cdbf2ff648a41e3c5bcce82d09cca94a07`, seg5 `83b1873cd91a9c0bd874c4d12ec8ebb61a0c1fd794f6aa8af45d76ada25240ee`, seg6 `dddf4cd3b7a9aa4efb687bcbaeabe30ef99d34ed04d220b1a4e5cdaa2aa23488`, seg7 `5267e279b4b3984371721121c4014d5324af08b541a7ce8bc29294d04afe31c1`, seg8 `f0f7d90b4e5e17769bc49e6084c4a621f50a45f02dfe26786ddd872b3641d77a`, seg9 `73207aa2a3187956eaa74469b4c43982c0a179dfa89b7ccfa2f0a8d4af3a0c9d`.
Known gaps on Muse VM: seg2–4 missing 116 parts (deleted by another lane, no upload logs; rebuildable from retained source), seg10 partial 38 parts.
Upload limit: 32 files AND 1.5GiB per approval; ~57GB remaining = ~36 batches. Resume on Muse VM: `python3 ~/workspace/pocket-to-infinity/snapshots/entirety-20261231T010528Z/upload_lane2.py 0 9` one batch/tap.
T-001: workspace with `gh` + owner auth downloads linked segments and uploads to GitHub Releases for durable storage (Muse connector cannot create releases; repo public per owner 2026-12-30).

## Segment 0 linked files (59 chunks + meta, expire 2027-01-03)
- SHA256SUMS (expires 2027-01-03T01:29:42+00:00): https://muse.ai/files/1411454692051886/1015200664645130/vursdwdodzyx98au22hsusbd/SHA256SUMS
- SNAPSHOT.md (expires 2027-01-03T01:29:42+00:00): https://muse.ai/files/1411454692051886/1817452539369900/gcak884olquwx4liy4z3kj3i/SNAPSHOT.md
- result.json (expires 2027-01-03T01:29:42+00:00): https://muse.ai/files/1411454692051886/1303940389049668/tm4uigcw9ey5b3d2eqmdgbf9/result.json
- catalog-snapshot.sqlite (expires 2027-01-03T01:29:43+00:00): https://muse.ai/files/1411454692051886/4166971706944522/6q51qk6sw24xs6p9dvjq73zs/catalog-snapshot.sqlite
- pocket-entirety-seg0.tar.zst.part0000 (expires 2027-01-03T01:29:45+00:00): https://muse.ai/files/1411454692051886/2420399648773354/gekpcle53ztkir7ovf7kw6b5/pocket-entirety-seg0.tar.zst.part0000
- pocket-entirety-seg0.tar.zst.part0001 (expires 2027-01-03T01:29:47+00:00): https://muse.ai/files/1411454692051886/1162549603073318/ahmkfbuihav9e6odx7p5s59v/pocket-entirety-seg0.tar.zst.part0001
- pocket-entirety-seg0.tar.zst.part0002 (expires 2027-01-03T01:29:49+00:00): https://muse.ai/files/1411454692051886/1163684466264588/3lpij6uye1cnosehtkafdpnt/pocket-entirety-seg0.tar.zst.part0002
- pocket-entirety-seg0.tar.zst.part0003 (expires 2027-01-03T01:29:51+00:00): https://muse.ai/files/1411454692051886/1817215239390609/wp11wa0ggxjgzapv8540ft2i/pocket-entirety-seg0.tar.zst.part0003
- pocket-entirety-seg0.tar.zst.part0004 (expires 2027-01-03T01:29:53+00:00): https://muse.ai/files/1411454692051886/1379788044201535/kjdr1vwhbc07kxggdsuj3wk3/pocket-entirety-seg0.tar.zst.part0004
- pocket-entirety-seg0.tar.zst.part0005 (expires 2027-01-03T01:29:56+00:00): https://muse.ai/files/1411454692051886/925546523955129/sg91n39gflwm93wz9omwbijs/pocket-entirety-seg0.tar.zst.part0005
- pocket-entirety-seg0.tar.zst.part0006 (expires 2027-01-03T01:29:58+00:00): https://muse.ai/files/1411454692051886/29729421183333148/6i4dgq6h2ti99q12d4m7mjlp/pocket-entirety-seg0.tar.zst.part0006
- pocket-entirety-seg0.tar.zst.part0007 (expires 2027-01-03T01:30:00+00:00): https://muse.ai/files/1411454692051886/1810381560036965/ucs0nv4yfbycgt191ld5m99m/pocket-entirety-seg0.tar.zst.part0007
- pocket-entirety-seg0.tar.zst.part0008 (expires 2027-01-03T01:30:02+00:00): https://muse.ai/files/1411454692051886/1851179266207292/36vfup9wakzvpku6sjjgc6qp/pocket-entirety-seg0.tar.zst.part0008
- pocket-entirety-seg0.tar.zst.part0009 (expires 2027-01-03T01:30:05+00:00): https://muse.ai/files/1411454692051886/3013736595664469/h0z8piiiynoyh67nvufs29y5/pocket-entirety-seg0.tar.zst.part0009
- pocket-entirety-seg0.tar.zst.part0010 (expires 2027-01-03T01:30:07+00:00): https://muse.ai/files/1411454692051886/1664335582106746/v9yywszw34xam11wp4nfb74h/pocket-entirety-seg0.tar.zst.part0010
- pocket-entirety-seg0.tar.zst.part0011 (expires 2027-01-03T01:30:09+00:00): https://muse.ai/files/1411454692051886/1820594322385783/8v3qk88iqejodv5jrnplu1or/pocket-entirety-seg0.tar.zst.part0011
- pocket-entirety-seg0.tar.zst.part0012 (expires 2027-01-03T01:30:11+00:00): https://muse.ai/files/1411454692051886/1063067892710554/z10trxg6akc0x1usfb1m2bb6/pocket-entirety-seg0.tar.zst.part0012
- pocket-entirety-seg0.tar.zst.part0013 (expires 2027-01-03T01:30:14+00:00): https://muse.ai/files/1411454692051886/1519374802952513/427u2yja5fldtypas5o8h70c/pocket-entirety-seg0.tar.zst.part0013
- pocket-entirety-seg0.tar.zst.part0014 (expires 2027-01-03T01:30:16+00:00): https://muse.ai/files/1411454692051886/1448795317328541/dnm9iyeqn2wco33nviu2azhw/pocket-entirety-seg0.tar.zst.part0014
- pocket-entirety-seg0.tar.zst.part0015 (expires 2027-01-03T01:30:18+00:00): https://muse.ai/files/1411454692051886/1888676525494740/8h7a4196fyetrbhhh0m1xoha/pocket-entirety-seg0.tar.zst.part0015
- pocket-entirety-seg0.tar.zst.part0016 (expires 2027-01-03T01:30:20+00:00): https://muse.ai/files/1411454692051886/1713158530590060/ucb8mls6r84bc60o86f62ctc/pocket-entirety-seg0.tar.zst.part0016
- pocket-entirety-seg0.tar.zst.part0017 (expires 2027-01-03T01:30:23+00:00): https://muse.ai/files/1411454692051886/1549286097065163/62pc4ziuaqs34vugy09mt4ld/pocket-entirety-seg0.tar.zst.part0017
- pocket-entirety-seg0.tar.zst.part0018 (expires 2027-01-03T01:30:25+00:00): https://muse.ai/files/1411454692051886/1566691345272077/zkvqtx1xtr12dafrrzvfse5i/pocket-entirety-seg0.tar.zst.part0018
- pocket-entirety-seg0.tar.zst.part0019 (expires 2027-01-03T01:30:28+00:00): https://muse.ai/files/1411454692051886/1725145332403308/urew7rk8iogin0sjeh0j0qi1/pocket-entirety-seg0.tar.zst.part0019
- pocket-entirety-seg0.tar.zst.part0020 (expires 2027-01-03T01:30:30+00:00): https://muse.ai/files/1411454692051886/1169202079416316/mcxe5if76tjdlqqaovnto2g4/pocket-entirety-seg0.tar.zst.part0020
- pocket-entirety-seg0.tar.zst.part0021 (expires 2027-01-03T01:30:32+00:00): https://muse.ai/files/1411454692051886/2246784372717514/6iyqdhrtn4zgz07rgs2sjib2/pocket-entirety-seg0.tar.zst.part0021
- pocket-entirety-seg0.tar.zst.part0022 (expires 2027-01-03T01:30:34+00:00): https://muse.ai/files/1411454692051886/1515013140737921/cxm9qgtv3807hj1my6adgbnx/pocket-entirety-seg0.tar.zst.part0022
- pocket-entirety-seg0.tar.zst.part0023 (expires 2027-01-03T01:30:37+00:00): https://muse.ai/files/1411454692051886/1924804332271808/97owzyk25srmlizmxntns3vr/pocket-entirety-seg0.tar.zst.part0023
- pocket-entirety-seg0.tar.zst.part0024 (expires 2027-01-03T01:30:39+00:00): https://muse.ai/files/1411454692051886/1869442507533915/8kg5zwi57zax4jv6p1yy4ct9/pocket-entirety-seg0.tar.zst.part0024
- pocket-entirety-seg0.tar.zst.part0025 (expires 2027-01-03T01:30:42+00:00): https://muse.ai/files/1411454692051886/1152229987647458/2bc7swzrgxcqhs64njew06gs/pocket-entirety-seg0.tar.zst.part0025
- pocket-entirety-seg0.tar.zst.part0026 (expires 2027-01-03T01:30:44+00:00): https://muse.ai/files/1411454692051886/2297421340820348/pqickmofp8p0j8t3j4n6hx6w/pocket-entirety-seg0.tar.zst.part0026
- pocket-entirety-seg0.tar.zst.part0027 (expires 2027-01-03T01:30:46+00:00): https://muse.ai/files/1411454692051886/1541441721212191/afj68nlhvyzy44fy6ai6sy1v/pocket-entirety-seg0.tar.zst.part0027
- pocket-entirety-seg0.tar.zst.part0028 (expires 2027-01-03T03:32:12+00:00): https://muse.ai/files/1411454692051886/1543131077738916/c9nkr72thaqtvaq0ipdej489/pocket-entirety-seg0.tar.zst.part0028
- pocket-entirety-seg0.tar.zst.part0029 (expires 2027-01-03T03:32:15+00:00): https://muse.ai/files/1411454692051886/1200652642916290/vc4pk05w4g1gj1ojugmacgbl/pocket-entirety-seg0.tar.zst.part0029
- pocket-entirety-seg0.tar.zst.part0030 (expires 2027-01-03T03:32:19+00:00): https://muse.ai/files/1411454692051886/1732341231660689/mwwbn7tj6taefvnqrw7lb97l/pocket-entirety-seg0.tar.zst.part0030
- pocket-entirety-seg0.tar.zst.part0031 (expires 2027-01-03T03:32:22+00:00): https://muse.ai/files/1411454692051886/1836732314106442/w8knww25xfrqd50nalhdfrx4/pocket-entirety-seg0.tar.zst.part0031
- pocket-entirety-seg0.tar.zst.part0032 (expires 2027-01-03T03:32:26+00:00): https://muse.ai/files/1411454692051886/1045014098059919/2757bx171nmfalz1xw99gfoa/pocket-entirety-seg0.tar.zst.part0032
- pocket-entirety-seg0.tar.zst.part0033 (expires 2027-01-03T03:32:29+00:00): https://muse.ai/files/1411454692051886/1739275987553139/ya40zjr2a8hsoq5y475rlwso/pocket-entirety-seg0.tar.zst.part0033
- pocket-entirety-seg0.tar.zst.part0034 (expires 2027-01-03T03:32:33+00:00): https://muse.ai/files/1411454692051886/1197907432745872/uq2qgb5t4sv30467wy9umg1b/pocket-entirety-seg0.tar.zst.part0034
- pocket-entirety-seg0.tar.zst.part0035 (expires 2027-01-03T03:32:37+00:00): https://muse.ai/files/1411454692051886/1756381872732942/vqzy6veu6z8p91gkhuk5rr7k/pocket-entirety-seg0.tar.zst.part0035
- pocket-entirety-seg0.tar.zst.part0036 (expires 2027-01-03T03:32:40+00:00): https://muse.ai/files/1411454692051886/1486210613091885/64dqgvdskm8o88e9bgkpawq1/pocket-entirety-seg0.tar.zst.part0036
- pocket-entirety-seg0.tar.zst.part0037 (expires 2027-01-03T03:32:44+00:00): https://muse.ai/files/1411454692051886/1630336569121271/letzdi22qfk2e1wn3xma1mza/pocket-entirety-seg0.tar.zst.part0037
- pocket-entirety-seg0.tar.zst.part0038 (expires 2027-01-03T03:32:47+00:00): https://muse.ai/files/1411454692051886/1483014053437383/hnylyvzelt7xm195alenadl1/pocket-entirety-seg0.tar.zst.part0038
- pocket-entirety-seg0.tar.zst.part0039 (expires 2027-01-03T03:32:51+00:00): https://muse.ai/files/1411454692051886/1156225907249899/jd3vmfw1q9hnwq22eh07ytn8/pocket-entirety-seg0.tar.zst.part0039
- pocket-entirety-seg0.tar.zst.part0040 (expires 2027-01-03T03:32:54+00:00): https://muse.ai/files/1411454692051886/1752175793143886/0mrb9yoxuambpjpmyc5vrn9v/pocket-entirety-seg0.tar.zst.part0040
- pocket-entirety-seg0.tar.zst.part0041 (expires 2027-01-03T03:32:58+00:00): https://muse.ai/files/1411454692051886/926609543846249/drmtdfegmsj6ayud0uwx62qb/pocket-entirety-seg0.tar.zst.part0041
- pocket-entirety-seg0.tar.zst.part0042 (expires 2027-01-03T03:33:01+00:00): https://muse.ai/files/1411454692051886/2302045450357901/p3w8zo0tn45iu5bx734gzxfc/pocket-entirety-seg0.tar.zst.part0042
- pocket-entirety-seg0.tar.zst.part0043 (expires 2027-01-03T03:33:04+00:00): https://muse.ai/files/1411454692051886/3681565042011856/w1mxcv461k8zvns26oeoji3w/pocket-entirety-seg0.tar.zst.part0043
- pocket-entirety-seg0.tar.zst.part0044 (expires 2027-01-03T03:33:08+00:00): https://muse.ai/files/1411454692051886/4119845494830162/wgt8xzhq9ej6v34em3161gw3/pocket-entirety-seg0.tar.zst.part0044
- pocket-entirety-seg0.tar.zst.part0045 (expires 2027-01-03T03:33:12+00:00): https://muse.ai/files/1411454692051886/1535344155175346/v1375e5ztcnnbu2y8s2jyeus/pocket-entirety-seg0.tar.zst.part0045
- pocket-entirety-seg0.tar.zst.part0046 (expires 2027-01-03T03:33:15+00:00): https://muse.ai/files/1411454692051886/3268092593398433/yzanekhk0f4u2lqp1973t487/pocket-entirety-seg0.tar.zst.part0046
- pocket-entirety-seg0.tar.zst.part0047 (expires 2027-01-03T03:33:18+00:00): https://muse.ai/files/1411454692051886/1181692017784574/jnc3ipk6v5gwyezpjq2owlo1/pocket-entirety-seg0.tar.zst.part0047
- pocket-entirety-seg0.tar.zst.part0048 (expires 2027-01-03T03:33:21+00:00): https://muse.ai/files/1411454692051886/1138646189226502/39m62xdxhv3x0fn7srjr04yb/pocket-entirety-seg0.tar.zst.part0048
- pocket-entirety-seg0.tar.zst.part0049 (expires 2027-01-03T03:33:25+00:00): https://muse.ai/files/1411454692051886/2388326495292416/paz22k19cfzmx0v6n5w97x6i/pocket-entirety-seg0.tar.zst.part0049
- pocket-entirety-seg0.tar.zst.part0050 (expires 2027-01-03T03:33:28+00:00): https://muse.ai/files/1411454692051886/1412656404133973/p4e9mduylqygqrchwkc1moon/pocket-entirety-seg0.tar.zst.part0050
- pocket-entirety-seg0.tar.zst.part0051 (expires 2027-01-03T03:33:32+00:00): https://muse.ai/files/1411454692051886/1743087140752284/2ud42omm4zqx7brkdyrd3t6a/pocket-entirety-seg0.tar.zst.part0051
- pocket-entirety-seg0.tar.zst.part0052 (expires 2027-01-03T03:33:36+00:00): https://muse.ai/files/1411454692051886/1647612963837886/efn2kk1jtnn6a2ypnupzo1ei/pocket-entirety-seg0.tar.zst.part0052
- pocket-entirety-seg0.tar.zst.part0053 (expires 2027-01-03T03:33:39+00:00): https://muse.ai/files/1411454692051886/2861003021022085/xyaedf4ghwq4stb3tmyjm8xo/pocket-entirety-seg0.tar.zst.part0053
- pocket-entirety-seg0.tar.zst.part0054 (expires 2027-01-03T03:33:43+00:00): https://muse.ai/files/1411454692051886/1903430287346542/bja3l4umvc0cxl3628ckfymj/pocket-entirety-seg0.tar.zst.part0054
- pocket-entirety-seg0.tar.zst.part0055 (expires 2027-01-03T03:33:47+00:00): https://muse.ai/files/1411454692051886/1812961086437434/54jey5gsadlchvfeh6qbi3yo/pocket-entirety-seg0.tar.zst.part0055
- pocket-entirety-seg0.tar.zst.part0056 (expires 2027-01-03T03:33:50+00:00): https://muse.ai/files/1411454692051886/1193613320226763/hd56vxbuumh3bzst4aovdeol/pocket-entirety-seg0.tar.zst.part0056
- pocket-entirety-seg0.tar.zst.part0057 (expires 2027-01-03T03:33:54+00:00): https://muse.ai/files/1411454692051886/1012730294925977/c59a5q33r74r8bucyrkeb67y/pocket-entirety-seg0.tar.zst.part0057
- pocket-entirety-seg0.tar.zst.part0058 (expires 2027-01-03T03:33:56+00:00): https://muse.ai/files/1411454692051886/4658510207732684/xzkw0wd25vqz8s8ec6269wja/pocket-entirety-seg0.tar.zst.part0058

## Superseded archives (EXPIRED, do not rely)
Dec29 snapshot 501 chunks sha `8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7` expired 2027-01-01. Full-delta 404 chunks sha `2274cd4eda06954f4d223e0e66b5eada3f0db1b43baf7905c53188004dc44292` expiring 2027-01-01. Fresh-delta 60/317 linked, seg2 gap, superseded by entirety. Source retained on Muse VM.
