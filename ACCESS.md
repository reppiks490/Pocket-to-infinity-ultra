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

## Update 2027-01-01 ~16:58 UTC — segment 1 complete, segment 5 partial, upload 429 pause
Segment 1 COMPLETE linked (37/37 chunks + meta, local chunks deleted, 1,923,603,477 B freed, links expire 2027-01-03). Segment 5: 60/79 chunks linked. Next batch hit HTTP 429 rate-limit; upload lane paused per 429 hard-stop, resume later: `python3 snapshots/entirety-20261231T010528Z/upload_lane2.py 5 9` repeated. Segments 2-4 missing 116 parts locally, rebuild from retained source (`build_segment.py 2`, `3`, `4`) before upload. Segments 7-9 built complete on disk, 10 partial (38 parts), 11-17 unbuilt.
Excluded-files inventory + venv rebuild manifests: `excluded-export/INVENTORY.md`, `excluded-export/venv-rebuild-manifest.md`. Binaries/media/>400KB (582 files, 1.055 GiB inventoried; 148 unique staged 174.68 MB) cannot go via GitHub push_files (UTF-8/16MiB limit) — they ride entirety archive links. Privacy-hold user photos (8) + icarus state DB inventoried only, not pushed public. Venvs: 135/135 deleted, 0 remaining; rebuild manifests exported, 4.20GB remaining activated app/home/tmp rebuildable bytes not exported as venvs.

### Segment 1 links
- SHA256SUMS https://muse.ai/files/1411454692051886/1900283324331784/oongfzocevc4nw7ypr3mf3u9/SHA256SUMS expires 2027-01-03T03:33:58+00:00
- SNAPSHOT.md https://muse.ai/files/1411454692051886/1757290295814962/tn56k4jd2toda5g7zvxiom32/SNAPSHOT.md expires 2027-01-03T16:19:25+00:00
- pocket-entirety-seg1.tar.zst.part0000 https://muse.ai/files/1411454692051886/1791611462306475/75fz3ncb4nq962l2tm8wjnxh/pocket-entirety-seg1.tar.zst.part0000 expires 2027-01-03T16:19:27+00:00
- pocket-entirety-seg1.tar.zst.part0001 https://muse.ai/files/1411454692051886/1901633141253506/ope68a6hfe5u1q52pbymfic7/pocket-entirety-seg1.tar.zst.part0001 expires 2027-01-03T16:19:30+00:00
- pocket-entirety-seg1.tar.zst.part0002 https://muse.ai/files/1411454692051886/1698490828396846/nldst976wpom12of9mpxu71h/pocket-entirety-seg1.tar.zst.part0002 expires 2027-01-03T16:19:33+00:00
- pocket-entirety-seg1.tar.zst.part0003 https://muse.ai/files/1411454692051886/1510804344511160/rxx01nghm5nv2wttx0sco94x/pocket-entirety-seg1.tar.zst.part0003 expires 2027-01-03T16:19:36+00:00
- pocket-entirety-seg1.tar.zst.part0004 https://muse.ai/files/1411454692051886/1960389255321241/zukh6hcm19aiwktum7qw5w8g/pocket-entirety-seg1.tar.zst.part0004 expires 2027-01-03T16:19:38+00:00
- pocket-entirety-seg1.tar.zst.part0005 https://muse.ai/files/1411454692051886/1923973118783080/gvqzvol0asngz04san7pk6f8/pocket-entirety-seg1.tar.zst.part0005 expires 2027-01-03T16:19:41+00:00
- pocket-entirety-seg1.tar.zst.part0006 https://muse.ai/files/1411454692051886/2216787102284774/qxyoszndlmbzcao4j371n3pk/pocket-entirety-seg1.tar.zst.part0006 expires 2027-01-03T16:19:44+00:00
- pocket-entirety-seg1.tar.zst.part0007 https://muse.ai/files/1411454692051886/1772088554624166/3l9gubt15ee86nw3esg3n78a/pocket-entirety-seg1.tar.zst.part0007 expires 2027-01-03T16:19:46+00:00
- pocket-entirety-seg1.tar.zst.part0008 https://muse.ai/files/1411454692051886/2802947676774856/ymltzl3g6yz31coej5h6gdf7/pocket-entirety-seg1.tar.zst.part0008 expires 2027-01-03T16:19:49+00:00
- pocket-entirety-seg1.tar.zst.part0009 https://muse.ai/files/1411454692051886/1208716671603613/yo15yog59e7w9de8xw1cfr24/pocket-entirety-seg1.tar.zst.part0009 expires 2027-01-03T16:19:52+00:00
- pocket-entirety-seg1.tar.zst.part0010 https://muse.ai/files/1411454692051886/30158371247180138/we8vnvogz06iq6f76bz88xxj/pocket-entirety-seg1.tar.zst.part0010 expires 2027-01-03T16:19:55+00:00
- pocket-entirety-seg1.tar.zst.part0011 https://muse.ai/files/1411454692051886/2103802960278680/2tbath7aualvgqhuziriqsw0/pocket-entirety-seg1.tar.zst.part0011 expires 2027-01-03T16:19:57+00:00
- pocket-entirety-seg1.tar.zst.part0012 https://muse.ai/files/1411454692051886/1568793898432149/awd3ozz6dqoznd2ypij24i06/pocket-entirety-seg1.tar.zst.part0012 expires 2027-01-03T16:20:00+00:00
- pocket-entirety-seg1.tar.zst.part0013 https://muse.ai/files/1411454692051886/2246393062950620/sjflxa7fy9aqo3n5rzu1r2nx/pocket-entirety-seg1.tar.zst.part0013 expires 2027-01-03T16:20:03+00:00
- pocket-entirety-seg1.tar.zst.part0014 https://muse.ai/files/1411454692051886/1510767927870259/9wxj0xz355f8yn9za6n9fx7y/pocket-entirety-seg1.tar.zst.part0014 expires 2027-01-03T16:20:06+00:00
- pocket-entirety-seg1.tar.zst.part0015 https://muse.ai/files/1411454692051886/29585102684517710/i1agjhwf0wvi3uicyuacmb79/pocket-entirety-seg1.tar.zst.part0015 expires 2027-01-03T16:20:09+00:00
- pocket-entirety-seg1.tar.zst.part0016 https://muse.ai/files/1411454692051886/1519566343612089/ks1rssjpezm6ib7jz4memay4/pocket-entirety-seg1.tar.zst.part0016 expires 2027-01-03T16:20:11+00:00
- pocket-entirety-seg1.tar.zst.part0017 https://muse.ai/files/1411454692051886/2235419113717047/3rz8myaxbsd34oeushznyrpp/pocket-entirety-seg1.tar.zst.part0017 expires 2027-01-03T16:20:15+00:00
- pocket-entirety-seg1.tar.zst.part0018 https://muse.ai/files/1411454692051886/2469639387221350/plhkas51xlglkesemfracwno/pocket-entirety-seg1.tar.zst.part0018 expires 2027-01-03T16:20:17+00:00
- pocket-entirety-seg1.tar.zst.part0019 https://muse.ai/files/1411454692051886/1497374481833382/mp4yjmy8llwiu4bt9lzomgob/pocket-entirety-seg1.tar.zst.part0019 expires 2027-01-03T16:20:20+00:00
- pocket-entirety-seg1.tar.zst.part0020 https://muse.ai/files/1411454692051886/1062495796906754/d0b7zy9yr492zqrfy7uk1aq7/pocket-entirety-seg1.tar.zst.part0020 expires 2027-01-03T16:20:23+00:00
- pocket-entirety-seg1.tar.zst.part0021 https://muse.ai/files/1411454692051886/1994237074886039/dx2ie5g6vhb2ikgl2l5yc1zg/pocket-entirety-seg1.tar.zst.part0021 expires 2027-01-03T16:20:25+00:00
- pocket-entirety-seg1.tar.zst.part0022 https://muse.ai/files/1411454692051886/2180140012709516/03fa9nkktfokg1ncu0awns8u/pocket-entirety-seg1.tar.zst.part0022 expires 2027-01-03T16:20:28+00:00
- pocket-entirety-seg1.tar.zst.part0023 https://muse.ai/files/1411454692051886/1524738039607135/0kk5b1de3rkiefln4u100mth/pocket-entirety-seg1.tar.zst.part0023 expires 2027-01-03T16:20:31+00:00
- pocket-entirety-seg1.tar.zst.part0024 https://muse.ai/files/1411454692051886/1503096898681476/6chgyscffn5xmljic3x9q9t3/pocket-entirety-seg1.tar.zst.part0024 expires 2027-01-03T16:20:34+00:00
- pocket-entirety-seg1.tar.zst.part0025 https://muse.ai/files/1411454692051886/1740478917593940/sgwqljz1w0et9x4s7p8fcz95/pocket-entirety-seg1.tar.zst.part0025 expires 2027-01-03T16:20:37+00:00
- pocket-entirety-seg1.tar.zst.part0026 https://muse.ai/files/1411454692051886/2224571338139626/40cft94yby4wjeib9bf72k9o/pocket-entirety-seg1.tar.zst.part0026 expires 2027-01-03T16:20:40+00:00
- pocket-entirety-seg1.tar.zst.part0027 https://muse.ai/files/1411454692051886/1560676502566915/gvsm8soq012uvm99x9snbhy9/pocket-entirety-seg1.tar.zst.part0027 expires 2027-01-03T16:20:43+00:00
- pocket-entirety-seg1.tar.zst.part0028 https://muse.ai/files/1411454692051886/1219108257355348/il15lbxjm26hawhn8z7q4n1g/pocket-entirety-seg1.tar.zst.part0028 expires 2027-01-03T16:20:45+00:00
- pocket-entirety-seg1.tar.zst.part0029 https://muse.ai/files/1411454692051886/1157123680660615/sxlyfdp920qqyqjbob3y1tmo/pocket-entirety-seg1.tar.zst.part0029 expires 2027-01-03T16:20:48+00:00
- pocket-entirety-seg1.tar.zst.part0030 https://muse.ai/files/1411454692051886/1557824929577678/06wrnfwszumwv733ahvaserl/pocket-entirety-seg1.tar.zst.part0030 expires 2027-01-03T16:49:20+00:00
- pocket-entirety-seg1.tar.zst.part0031 https://muse.ai/files/1411454692051886/1219209060795628/0cf85j9y0gfhw914ed3gph4k/pocket-entirety-seg1.tar.zst.part0031 expires 2027-01-03T16:49:23+00:00
- pocket-entirety-seg1.tar.zst.part0032 https://muse.ai/files/1411454692051886/2047853179215763/gc0j3swpjs4kynnizb7w37zj/pocket-entirety-seg1.tar.zst.part0032 expires 2027-01-03T16:49:26+00:00
- pocket-entirety-seg1.tar.zst.part0033 https://muse.ai/files/1411454692051886/3042931586068908/y4h0t0tu3no7vorfakx01b8i/pocket-entirety-seg1.tar.zst.part0033 expires 2027-01-03T16:49:29+00:00
- pocket-entirety-seg1.tar.zst.part0034 https://muse.ai/files/1411454692051886/2543020019525256/uaaeqhpmuasf3e3owxmbxbu9/pocket-entirety-seg1.tar.zst.part0034 expires 2027-01-03T16:49:31+00:00
- pocket-entirety-seg1.tar.zst.part0035 https://muse.ai/files/1411454692051886/1180636384550812/uti84t6k7v18mk5g9uibjbi2/pocket-entirety-seg1.tar.zst.part0035 expires 2027-01-03T16:49:34+00:00
- pocket-entirety-seg1.tar.zst.part0036 https://muse.ai/files/1411454692051886/1910026956676100/5dkaknf0tkieh4gk50j8qb57/pocket-entirety-seg1.tar.zst.part0036 expires 2027-01-03T16:49:37+00:00
- result.json https://muse.ai/files/1411454692051886/1040917231841550/lom24xeh150fbvbvposruoxn/result.json expires 2027-01-03T16:19:26+00:00

### Segment 5 links
- SHA256SUMS https://muse.ai/files/1411454692051886/1763135362050229/vru01dot7cnk8hs35m29vc1e/SHA256SUMS expires 2027-01-03T16:49:38+00:00
- SNAPSHOT.md https://muse.ai/files/1411454692051886/1209242018238126/2uwmq9cy3ze0ktt3y69xx90r/SNAPSHOT.md expires 2027-01-03T16:49:39+00:00
- pocket-entirety-seg5.tar.zst.part0000 https://muse.ai/files/1411454692051886/1522429516519378/yet76e36gobj757l3jcbwn5r/pocket-entirety-seg5.tar.zst.part0000 expires 2027-01-03T16:49:40+00:00
- pocket-entirety-seg5.tar.zst.part0001 https://muse.ai/files/1411454692051886/2104719273572803/nis4wkxdi4h1ykf5vrhokdyo/pocket-entirety-seg5.tar.zst.part0001 expires 2027-01-03T16:49:43+00:00
- pocket-entirety-seg5.tar.zst.part0002 https://muse.ai/files/1411454692051886/1574808754705351/34o6snh9bao213uhzw8pok5f/pocket-entirety-seg5.tar.zst.part0002 expires 2027-01-03T16:49:46+00:00
- pocket-entirety-seg5.tar.zst.part0003 https://muse.ai/files/1411454692051886/1214625097588063/gop2610jz4fxsle9dhslmqi2/pocket-entirety-seg5.tar.zst.part0003 expires 2027-01-03T16:49:49+00:00
- pocket-entirety-seg5.tar.zst.part0004 https://muse.ai/files/1411454692051886/1727980292202167/9gayvbgedmk4dvm29jklvkuw/pocket-entirety-seg5.tar.zst.part0004 expires 2027-01-03T16:49:52+00:00
- pocket-entirety-seg5.tar.zst.part0005 https://muse.ai/files/1411454692051886/1188673480799910/nwytkndlpzle9kdf8q82nq11/pocket-entirety-seg5.tar.zst.part0005 expires 2027-01-03T16:49:54+00:00
- pocket-entirety-seg5.tar.zst.part0006 https://muse.ai/files/1411454692051886/1668443144485908/7dijb7k1t7393qdsd6k3wzlz/pocket-entirety-seg5.tar.zst.part0006 expires 2027-01-03T16:49:57+00:00
- pocket-entirety-seg5.tar.zst.part0007 https://muse.ai/files/1411454692051886/1148393118248488/9bltm4znv8pcc5v3iaw1ag0z/pocket-entirety-seg5.tar.zst.part0007 expires 2027-01-03T16:50:00+00:00
- pocket-entirety-seg5.tar.zst.part0008 https://muse.ai/files/1411454692051886/2398537347567966/g08eg2i1ahhextjbgmi27jlu/pocket-entirety-seg5.tar.zst.part0008 expires 2027-01-03T16:50:02+00:00
- pocket-entirety-seg5.tar.zst.part0009 https://muse.ai/files/1411454692051886/1536211995110808/qhgwu6q8l9wmukzcz3ftjemg/pocket-entirety-seg5.tar.zst.part0009 expires 2027-01-03T16:50:05+00:00
- pocket-entirety-seg5.tar.zst.part0010 https://muse.ai/files/1411454692051886/1209287671615747/ar39szlx37tts6270ktjv0eh/pocket-entirety-seg5.tar.zst.part0010 expires 2027-01-03T16:50:08+00:00
- pocket-entirety-seg5.tar.zst.part0011 https://muse.ai/files/1411454692051886/1962038961664703/zopa6zaatmeaiwwm3njx2wvy/pocket-entirety-seg5.tar.zst.part0011 expires 2027-01-03T16:50:11+00:00
- pocket-entirety-seg5.tar.zst.part0012 https://muse.ai/files/1411454692051886/4678191522447849/j4tnw81bschv0jcxg1irtu55/pocket-entirety-seg5.tar.zst.part0012 expires 2027-01-03T16:50:14+00:00
- pocket-entirety-seg5.tar.zst.part0013 https://muse.ai/files/1411454692051886/1184489214312460/rru7215av9wdbrgps0sgs3u5/pocket-entirety-seg5.tar.zst.part0013 expires 2027-01-03T16:50:16+00:00
- pocket-entirety-seg5.tar.zst.part0014 https://muse.ai/files/1411454692051886/1876907633520921/qob10b9kdv9xlwjsj3trfbcp/pocket-entirety-seg5.tar.zst.part0014 expires 2027-01-03T16:50:19+00:00
- pocket-entirety-seg5.tar.zst.part0015 https://muse.ai/files/1411454692051886/30551714737850269/pcrhuox07o6mn8v5hie6b9x1/pocket-entirety-seg5.tar.zst.part0015 expires 2027-01-03T16:50:23+00:00
- pocket-entirety-seg5.tar.zst.part0016 https://muse.ai/files/1411454692051886/1877858063494936/8iw71c0r6bf6qddu2zrfpckq/pocket-entirety-seg5.tar.zst.part0016 expires 2027-01-03T16:50:25+00:00
- pocket-entirety-seg5.tar.zst.part0017 https://muse.ai/files/1411454692051886/1175138765371721/xx35no4iy6a876cph7xi0tee/pocket-entirety-seg5.tar.zst.part0017 expires 2027-01-03T16:50:28+00:00
- pocket-entirety-seg5.tar.zst.part0018 https://muse.ai/files/1411454692051886/1602662355222855/m9vaax4jdd9lwkhj8ze2hf5x/pocket-entirety-seg5.tar.zst.part0018 expires 2027-01-03T16:50:31+00:00
- pocket-entirety-seg5.tar.zst.part0019 https://muse.ai/files/1411454692051886/2644792659352727/5k05tvkxqiubo5p3biqo8o1w/pocket-entirety-seg5.tar.zst.part0019 expires 2027-01-03T16:50:33+00:00
- pocket-entirety-seg5.tar.zst.part0020 https://muse.ai/files/1411454692051886/3123124901364662/r721i7c2ewp5xyrhmm8hhvy4/pocket-entirety-seg5.tar.zst.part0020 expires 2027-01-03T16:50:36+00:00
- pocket-entirety-seg5.tar.zst.part0021 https://muse.ai/files/1411454692051886/2727255494394352/u735zsalvrzp8h9an9deolfl/pocket-entirety-seg5.tar.zst.part0021 expires 2027-01-03T16:50:38+00:00
- pocket-entirety-seg5.tar.zst.part0022 https://muse.ai/files/1411454692051886/1923762988782759/w6vmgjx98rxta27rjqep0mtc/pocket-entirety-seg5.tar.zst.part0022 expires 2027-01-03T16:54:10+00:00
- pocket-entirety-seg5.tar.zst.part0023 https://muse.ai/files/1411454692051886/1123097197418705/htalf09j5liboc5zjwwsomns/pocket-entirety-seg5.tar.zst.part0023 expires 2027-01-03T16:54:13+00:00
- pocket-entirety-seg5.tar.zst.part0024 https://muse.ai/files/1411454692051886/1880180049887491/284py4l0scvk3ocdco7hixhh/pocket-entirety-seg5.tar.zst.part0024 expires 2027-01-03T16:54:16+00:00
- pocket-entirety-seg5.tar.zst.part0025 https://muse.ai/files/1411454692051886/3546970332148043/4dg4eds1cwo198f5fb2tjlp3/pocket-entirety-seg5.tar.zst.part0025 expires 2027-01-03T16:54:18+00:00
- pocket-entirety-seg5.tar.zst.part0026 https://muse.ai/files/1411454692051886/4716552762002612/6jdiwhh6kafwq7bfyzobi0aq/pocket-entirety-seg5.tar.zst.part0026 expires 2027-01-03T16:54:21+00:00
- pocket-entirety-seg5.tar.zst.part0027 https://muse.ai/files/1411454692051886/1508904814791470/jzqkwg18av2nsqihkz3wr0g1/pocket-entirety-seg5.tar.zst.part0027 expires 2027-01-03T16:54:24+00:00
- pocket-entirety-seg5.tar.zst.part0028 https://muse.ai/files/1411454692051886/1718241503029864/1ie49fnrdggubw1wkqi1cs3x/pocket-entirety-seg5.tar.zst.part0028 expires 2027-01-03T16:54:26+00:00
- pocket-entirety-seg5.tar.zst.part0029 https://muse.ai/files/1411454692051886/1985033776279152/6qhxav6yr1jikewy5yfyqt6c/pocket-entirety-seg5.tar.zst.part0029 expires 2027-01-03T16:54:29+00:00
- pocket-entirety-seg5.tar.zst.part0030 https://muse.ai/files/1411454692051886/1496772819234138/qs3g0s0izscgt5zdi2pkt2wl/pocket-entirety-seg5.tar.zst.part0030 expires 2027-01-03T16:54:32+00:00
- pocket-entirety-seg5.tar.zst.part0031 https://muse.ai/files/1411454692051886/1761259741997077/g7s4crvt2dijcpwv7oqw31gm/pocket-entirety-seg5.tar.zst.part0031 expires 2027-01-03T16:54:35+00:00
- pocket-entirety-seg5.tar.zst.part0032 https://muse.ai/files/1411454692051886/1724393622787270/b1xzgyky4h5cf32prxj18e81/pocket-entirety-seg5.tar.zst.part0032 expires 2027-01-03T16:54:38+00:00
- pocket-entirety-seg5.tar.zst.part0033 https://muse.ai/files/1411454692051886/1736379334537513/tyziae3ip9fj52asa7gyn138/pocket-entirety-seg5.tar.zst.part0033 expires 2027-01-03T16:54:41+00:00
- pocket-entirety-seg5.tar.zst.part0034 https://muse.ai/files/1411454692051886/1481446296988010/eg6nfyi1jc7dvu0cw8lp1t94/pocket-entirety-seg5.tar.zst.part0034 expires 2027-01-03T16:54:44+00:00
- pocket-entirety-seg5.tar.zst.part0035 https://muse.ai/files/1411454692051886/1820365919040271/2pwkf3zhkm8zxm3x0c5a69nd/pocket-entirety-seg5.tar.zst.part0035 expires 2027-01-03T16:54:46+00:00
- pocket-entirety-seg5.tar.zst.part0036 https://muse.ai/files/1411454692051886/1752434349632373/larug2f6gnl9yop611vvu246/pocket-entirety-seg5.tar.zst.part0036 expires 2027-01-03T16:54:49+00:00
- pocket-entirety-seg5.tar.zst.part0037 https://muse.ai/files/1411454692051886/1701372438353592/o5xtjy2v631b43bznoy5b82f/pocket-entirety-seg5.tar.zst.part0037 expires 2027-01-03T16:54:52+00:00
- pocket-entirety-seg5.tar.zst.part0038 https://muse.ai/files/1411454692051886/2119211315254204/t00be4hhdch0c9ydnqaki9gz/pocket-entirety-seg5.tar.zst.part0038 expires 2027-01-03T16:54:54+00:00
- pocket-entirety-seg5.tar.zst.part0039 https://muse.ai/files/1411454692051886/1008203685423517/6xo9drbqd5uqlfh4phldiodc/pocket-entirety-seg5.tar.zst.part0039 expires 2027-01-03T16:54:57+00:00
- pocket-entirety-seg5.tar.zst.part0040 https://muse.ai/files/1411454692051886/1711362817334923/kuh3ue0681q23mws2vn9ta1k/pocket-entirety-seg5.tar.zst.part0040 expires 2027-01-03T16:55:00+00:00
- pocket-entirety-seg5.tar.zst.part0041 https://muse.ai/files/1411454692051886/1187338367506852/3veq3tq1yeev4oc03wtrelou/pocket-entirety-seg5.tar.zst.part0041 expires 2027-01-03T16:55:02+00:00
- pocket-entirety-seg5.tar.zst.part0042 https://muse.ai/files/1411454692051886/1678236737385250/9a5obw6155tf2b7lzpeol42h/pocket-entirety-seg5.tar.zst.part0042 expires 2027-01-03T16:55:05+00:00
- pocket-entirety-seg5.tar.zst.part0043 https://muse.ai/files/1411454692051886/5044612759125219/44tpqqqo5c9np7eo2nv01rhw/pocket-entirety-seg5.tar.zst.part0043 expires 2027-01-03T16:55:08+00:00
- pocket-entirety-seg5.tar.zst.part0044 https://muse.ai/files/1411454692051886/1205771501801869/29maswwpopsndkv3vq67ho2u/pocket-entirety-seg5.tar.zst.part0044 expires 2027-01-03T16:55:11+00:00
- pocket-entirety-seg5.tar.zst.part0045 https://muse.ai/files/1411454692051886/1116352231420371/l13afe026whupw7bdwmfmmes/pocket-entirety-seg5.tar.zst.part0045 expires 2027-01-03T16:55:13+00:00
- pocket-entirety-seg5.tar.zst.part0046 https://muse.ai/files/1411454692051886/2144811119518811/69e8voj3e1oio9mdj6slxig3/pocket-entirety-seg5.tar.zst.part0046 expires 2027-01-03T16:55:16+00:00
- pocket-entirety-seg5.tar.zst.part0047 https://muse.ai/files/1411454692051886/3017387928623586/9xtsv3dj22bjk5jfc2mx7ggv/pocket-entirety-seg5.tar.zst.part0047 expires 2027-01-03T16:55:19+00:00
- pocket-entirety-seg5.tar.zst.part0048 https://muse.ai/files/1411454692051886/1780718326959808/6mmat9jx0qelpzkxts3lo21r/pocket-entirety-seg5.tar.zst.part0048 expires 2027-01-03T16:55:22+00:00
- pocket-entirety-seg5.tar.zst.part0049 https://muse.ai/files/1411454692051886/3143607219308339/mptttegmwe3sha65jm2x1eop/pocket-entirety-seg5.tar.zst.part0049 expires 2027-01-03T16:55:25+00:00
- pocket-entirety-seg5.tar.zst.part0050 https://muse.ai/files/1411454692051886/1697374202181279/li227own4vzd87rexv5hpdhr/pocket-entirety-seg5.tar.zst.part0050 expires 2027-01-03T16:55:27+00:00
- pocket-entirety-seg5.tar.zst.part0051 https://muse.ai/files/1411454692051886/1806123510475186/veobj3s9b2lremkhujqw0nwo/pocket-entirety-seg5.tar.zst.part0051 expires 2027-01-03T16:55:30+00:00
- pocket-entirety-seg5.tar.zst.part0052 https://muse.ai/files/1411454692051886/1205884871783915/d0wyqyxh1d80ox4na72o6r8k/pocket-entirety-seg5.tar.zst.part0052 expires 2027-01-03T16:57:53+00:00
- pocket-entirety-seg5.tar.zst.part0053 https://muse.ai/files/1411454692051886/1691065342718042/uoex5p5l5fekc5099z0hcc0f/pocket-entirety-seg5.tar.zst.part0053 expires 2027-01-03T16:57:57+00:00
- pocket-entirety-seg5.tar.zst.part0054 https://muse.ai/files/1411454692051886/1195478093004605/34ij355xmd0qgtroe3gf7zi3/pocket-entirety-seg5.tar.zst.part0054 expires 2027-01-03T16:58:00+00:00
- pocket-entirety-seg5.tar.zst.part0055 https://muse.ai/files/1411454692051886/2183215568944925/vo9t1txtorqp5uv3870x4qvp/pocket-entirety-seg5.tar.zst.part0055 expires 2027-01-03T16:58:03+00:00
- pocket-entirety-seg5.tar.zst.part0056 https://muse.ai/files/1411454692051886/1199704125787100/q23nz21mmojy4hrifo2elxpm/pocket-entirety-seg5.tar.zst.part0056 expires 2027-01-03T16:58:06+00:00
- pocket-entirety-seg5.tar.zst.part0057 https://muse.ai/files/1411454692051886/2624978667970384/w6yx1t77pmqa9x3sak1g9lfj/pocket-entirety-seg5.tar.zst.part0057 expires 2027-01-03T16:58:09+00:00
- pocket-entirety-seg5.tar.zst.part0058 https://muse.ai/files/1411454692051886/1196838919480464/ajd1lsnlmejxh9yqzzud1j0f/pocket-entirety-seg5.tar.zst.part0058 expires 2027-01-03T16:58:13+00:00
- pocket-entirety-seg5.tar.zst.part0059 https://muse.ai/files/1411454692051886/1506684031632081/p8ecfb2vwc7zsmjgvd2fli0y/pocket-entirety-seg5.tar.zst.part0059 expires 2027-01-03T16:58:16+00:00
- result.json https://muse.ai/files/1411454692051886/1742176373910367/17g5ax1qzugdp0yqtohaecsn/result.json expires 2027-01-03T16:49:39+00:00

Segments 2-4 REBUILT 2027-01-01 from retained source, zstd OK: seg2 71 chunks sha256 9cb3bf19304902bdc21001e975a43b906f40e0373ea02f3780ff22d4e433d5c3; seg3 50 chunks sha256 284bee4d703131b7480ab8524ea6375937183ff819de1ef7aa97a80028158ab1; seg4 59 chunks sha256 23c1a75b5f6e6636f97c2a24a068284cc8478e7efbc2204ead62bcaf24576890. Hashes differ from original build (source mtimes/content drift); chunk counts identical. Upload resume after 429 cooldown: upload_lane2.py 2 9 repeated, then build+upload 10-17.
