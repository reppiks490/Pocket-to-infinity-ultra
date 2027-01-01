# Excluded-files export stage — inventory

Generated 2027-01-01T16:04:42Z (local-only prep; no push/upload). Root: `~/workspace`. Definition: binary/media by extension (any size) OR >400 KiB, after prunes below. Copies under `files/` preserve workspace-relative paths.

## Totals

- Inventoried: **582 files, 1132.43 MB** (1.055 GiB), scanned 5821 files post-prune
- GitHub size-eligible (<100MiB each): **582**; >=100MiB archive-only by size: **0**
- Staged copies: **148 files, 174.68 MB** (unique-candidate total 174.68 MB, copy budget <200MB)
- Secret-pattern scan: **clean** over all staged copies + INVENTORY/venv manifests (private-key headers, GitHub/OpenAI-style/AWS/Slack/Google tokens, Bearer, assigned api_key/token/secret patterns; values never recorded). Initial loose `sk-` pattern flagged 7 files; match shapes were hyphenated slugs with no digits (strategy/catalog IDs), pattern tightened to real key shapes and re-scan clean.

## By category

| category | count | size | meaning |
|---|---:|---:|---|
| archive-only-history | 33 | 551.20 MB | catalog backups; entirety archive, not GitHub bulk |
| candidate | 148 | 174.68 MB | staged copy in files/ |
| duplicate-content | 76 | 28.94 MB | identical sha256 to a staged file |
| duplicate-stage-copy | 28 | 46.46 MB | stage/repo copy of already-exported source |
| privacy-hold | 8 | 2.74 MB | user photos/profile — NOT for public vault without Dà call |
| state-hold | 1 | 23.04 MB | service state DB — review before public push |
| system-asset | 14 | 12.74 MB | default/onboarding assets |
| third-party-media | 51 | 7.55 MB | feed 3p images |
| third-party-rebuildable | 211 | 268.32 MB | wheels/pip temp |
| third-party-scratch | 5 | 12.56 MB | scraped discovery scratch |
| third-party-tool-output | 7 | 4.19 MB | raw tool output |

## Exclusions (not inventoried, not copied)

- `pocket-to-infinity/references/` + `downloads/` — third-party Pocket body (entirety archive covers).
- `pocket-to-infinity/snapshots/` — entirety/delta archive chunks (parent lane).
- `pocket-to-infinity/activated/*/app|home|tmp` — third-party installed code + smoke artifacts; see venv-rebuild-manifest (rebuildable bytes stated there). Top-level activated files were scanned (none >400KiB/binary).
- Any `venv/.venv/env/site-packages/node_modules/__pycache__/.git/.cache` tree; `.hatch-browser/` (browser profile/cookies).
- Secret/credential-named paths — names only, never read or copied:
  - `pocket-js-port/repo/KEYS.md`
  - `pocket-js-port/repo/secrets/ (dir, not entered)`
  - `pocket-to-infinity/repo-brain/KEYS.md`
  - `pocket-to-infinity/repo-brain/secrets/ (dir, not entered)`
  - `voices/.voice_key_salt`
- Under activated app/home/tmp, 18 secret-named files (e.g. .env/key.txt) — names only in venv-rebuild-manifest.json, not read/copied.

## Holds needing a Dà/parent call before any public push

- `icarus-services/state/icarus_services.sqlite3` (23.04 MB, state-hold) — live service state DB; review before any public push
- `profile-images/user-profile-reference.jpg` (0.01 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/0BE42651-F74F-4827-82DB-3C6BE58200FF-photo-7CCC2AE2-F87C-4C5E-A6A5-637405719236.jpg` (0.29 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/4059B088-4EBE-475E-8E6E-8362D35CD488-photo-A0DF0FE0-CDF3-43BD-A75C-1E202E1411C3.jpg` (0.32 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/6074E8F8-3D26-4955-83D0-84C3BA705D32-photo-E5A19FFF-A6FF-483E-9B8D-FB9B58F571F6.jpg` (0.64 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/96E9B178-DF4A-446A-8153-F6B8F2235FC1-photo-B5702254-B740-4357-A43E-671863825A54.jpg` (0.46 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/A6BBEA64-CA08-4FE7-920A-F69DCB320978-photo-5962B986-25AC-49BD-BFB6-871B9A983F59.jpg` (0.43 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/CF8A2964-B23E-4784-B554-0A1419CFF0DD-photo-60E92DC9-26E7-455A-81E4-8C282D69EF75.jpg` (0.37 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call
- `user/files/a1aa9cb1-1218-4b29-935b-0f4bc6efb7cc/Photo.jpg` (0.23 MB, privacy-hold) — user photo/profile image; do NOT push to public vault without Dà call

## Largest inventoried

- 54.76 MB `pocket-to-infinity/ultra/discovery-mcp-awesome-manifest.json` [candidate]
- 35.34 MB `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/scipy-1.18.1-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` [third-party-rebuildable]
- 29.27 MB `pocket-to-infinity/index/catalog.sqlite` [candidate]
- 26.68 MB `pocket-to-infinity/ultra/catalog-pre-biomcp-flip-backup.sqlite` [archive-only-history]
- 26.68 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave9-backup.sqlite` [archive-only-history]
- 25.14 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave8-backup.sqlite` [archive-only-history]
- 25.09 MB `pocket-to-infinity/ultra/catalog-pre-mcp-smoke-wave8-backup.sqlite` [archive-only-history]
- 24.31 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave7-backup.sqlite` [archive-only-history]
- 24.28 MB `pocket-to-infinity/ultra/catalog-pre-mcp-smoke-wave5-backup.sqlite` [archive-only-history]
- 23.66 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave6-backup.sqlite` [archive-only-history]
- 23.04 MB `icarus-services/state/icarus_services.sqlite3` [state-hold]
- 22.86 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave5-backup.sqlite` [archive-only-history]
- 21.82 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave4-backup.sqlite` [archive-only-history]
- 20.78 MB `pocket-to-infinity/ultra/catalog-pre-mcp-enrichment-wave3-backup.sqlite` [archive-only-history]
- 20.77 MB `pocket-to-infinity/ultra/catalog-pre-infisical-retry-backup.sqlite` [archive-only-history]
- 20.74 MB `pocket-to-infinity/ultra/catalog-pre-u5-flip-backup.sqlite` [archive-only-history]
- 19.53 MB `pocket-to-infinity/ultra/catalog-pre-hf-wave2-backup.sqlite` [archive-only-history]
- 18.70 MB `pocket-to-infinity/ultra/catalog-pre-mcp-wave2-backup.sqlite` [archive-only-history]
- 18.66 MB `pocket-to-infinity/ultra/catalog-pre-u4-flip-backup.sqlite` [archive-only-history]
- 17.72 MB `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/botocore-1.45.11-py3-none-any.whl` [third-party-rebuildable]
- 16.40 MB `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/numpy-2.6.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` [third-party-rebuildable]
- 16.40 MB `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/numpy-2.6.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` [third-party-rebuildable]
- 15.46 MB `pocket-to-infinity/ultra/catalog-pre-broadening-20261230-backup.sqlite` [archive-only-history]
- 15.35 MB `pocket-to-infinity/ultra/catalog-pre-deferred-downloads-backup.sqlite` [archive-only-history]
- 13.75 MB `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/curl_cffi-0.18.0-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` [third-party-rebuildable]

## Full inventory

| path | size | type | size class | category | staged | sha256 |
|---|---:|---|---|---|---|---|
| `agents/11d957fd-a4a9-4110-8ab5-cab8e744ab22/tool-output/browser-search-finance-call_01a2c30206d4727fb974d6621088b6eb.json` | 673975 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `a75e2dba8e1a807e…` |
| `agents/490e5ffc-1b27-416b-98fc-6ba09a8dfabe/tool-output/browser-search-finance-call_01a2ca4dc83d739794fdd6da8b28f39e.json` | 445460 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `5d736fc5320c8ed6…` |
| `agents/5950f459-1095-49e7-91dc-3cef3093306c/tool-output/browser-search-finance-call_01a2bf256d6775ea8cf49a6de78339e1.json` | 1231050 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `8850cc0cc8bbd2c4…` |
| `agents/5950f459-1095-49e7-91dc-3cef3093306c/tool-output/browser-search-finance-call_01a2bf2572eb75faa7d360995e695475.json` | 446096 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `ef1b4f1ef1f220bb…` |
| `agents/c4c0c362-e85c-4863-9a4d-81e3db953499/tool-output/browser-search-finance-call_01a2b9fed36675a49e3394707672909b.json` | 431022 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `96269282fbf77e67…` |
| `agents/cc89d696-96ed-4c47-8844-a7f12c4401d6/tool-output/browser-search-finance-call_01a2bddc2a4372b8a23c1466c41029dd.json` | 513795 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `7b3d9cd4396654c8…` |
| `agents/dc5d4f48-3d1e-4c91-be4e-9d27a0c47a61/tool-output/browser-search-finance-call_01a2c9e0055d765a9c7be05050e8498c.json` | 446432 | large-text/data | <100MiB github-eligible | third-party-tool-output | no | `99c2920d96e68004…` |
| `avatars/default_dances/jb_optimized_v1/.thumbnails/JB_babydoll_916.jpg` | 79958 | image | <100MiB github-eligible | system-asset | no | `5fc08354bf3685b0…` |
| `avatars/default_dances/jb_optimized_v1/.thumbnails/JB_cupid_916.jpg` | 67811 | image | <100MiB github-eligible | system-asset | no | `55c27dc2f09b746a…` |
| `avatars/default_dances/jb_optimized_v1/.thumbnails/JB_mi_chico_916.jpg` | 66519 | image | <100MiB github-eligible | system-asset | no | `7b1b85fdef68ee35…` |
| `avatars/default_dances/jb_optimized_v1/.thumbnails/JB_million_dollar_baby_916.jpg` | 64991 | image | <100MiB github-eligible | system-asset | no | `9389fdcea174be07…` |
| `avatars/default_dances/jb_optimized_v1/.thumbnails/JB_training_916.jpg` | 74792 | image | <100MiB github-eligible | system-asset | no | `1ac6073258c86525…` |
| `avatars/default_dances/jb_optimized_v1/JB_babydoll_916.mp4` | 2635635 | video | <100MiB github-eligible | system-asset | no | `886a03afe5eb2cae…` |
| `avatars/default_dances/jb_optimized_v1/JB_cupid_916.mp4` | 1852281 | video | <100MiB github-eligible | system-asset | no | `2bb56d8a11d4dbb4…` |
| `avatars/default_dances/jb_optimized_v1/JB_mi_chico_916.mp4` | 1478897 | video | <100MiB github-eligible | system-asset | no | `b4fcdf418e1091d2…` |
| `avatars/default_dances/jb_optimized_v1/JB_million_dollar_baby_916.mp4` | 1651856 | video | <100MiB github-eligible | system-asset | no | `998a881e4f84988b…` |
| `avatars/default_dances/jb_optimized_v1/JB_training_916.mp4` | 1821327 | video | <100MiB github-eligible | system-asset | no | `51d8f56c4743720e…` |
| `feed/media/3p/0c5dd59e447bfd59d3fb473af5ffa0d2472eb7b491ed2047565d3bdc8d6a2840/hero.png` | 58008 | image | <100MiB github-eligible | third-party-media | no | `cbb855a0ed27d97e…` |
| `feed/media/3p/0fc9dd89def48d4077e359a6dedf336f10fc3ccaa8e192a6c6745583214b6a36/hero.jpg` | 154005 | image | <100MiB github-eligible | third-party-media | no | `40b96f42ec1c7d50…` |
| `feed/media/3p/10983639d6e230bf3ae6d1e1acd87f8e44659055b126329ae4919794928f1563/hero.jpg` | 212880 | image | <100MiB github-eligible | third-party-media | no | `8de21319c89f2b10…` |
| `feed/media/3p/1a2ecebf68c1b96a98915c1d0aaba3e2069ab90b2dc9f086802006cda91c3e8a/hero.jpg` | 274191 | image | <100MiB github-eligible | third-party-media | no | `80fa7fddf53f755b…` |
| `feed/media/3p/207bdb7bb81f62c4a5f3f1e1d6259b923fc79b66c7d528b5c62e967f7ff9708b/hero.jpg` | 75447 | image | <100MiB github-eligible | third-party-media | no | `7766f4eedd8d095f…` |
| `feed/media/3p/218ffaec5b230c87b4fa95b7781dbc4711d28b7bcfcc5c280f2a1fd6aed693a5/hero.webp` | 14372 | image | <100MiB github-eligible | third-party-media | no | `19213dbfd4dbaa85…` |
| `feed/media/3p/21ef2ee0526c37d0b09a13773d5eb272f2ea3c6d21b3eb50b7768b12d9e3c633/hero.png` | 75896 | image | <100MiB github-eligible | third-party-media | no | `f94c20c928d7f920…` |
| `feed/media/3p/28257efe0062dcd1c5466ff1188ad905a04fcbbd29af987f0ac3371c92701f3f/hero.jpg` | 70604 | image | <100MiB github-eligible | third-party-media | no | `50274fd7a386f2af…` |
| `feed/media/3p/2bdf01c4711fa677b51997a16b8a3b1a9bba83040deb98bf141cced162a6d602/hero.png` | 48481 | image | <100MiB github-eligible | third-party-media | no | `e662b977288246e5…` |
| `feed/media/3p/2bfa5d8d3760488631f29ac9757e9dbfc3f7c1641e2118cfbe1fabfe07a9ec0c/hero.png` | 87834 | image | <100MiB github-eligible | third-party-media | no | `30426faee2c110df…` |
| `feed/media/3p/2ce48cb014ce8cd0c228f2bbc128de016e82f6ae56f2d2150eb59e6f7d68ff40/hero.png` | 138374 | image | <100MiB github-eligible | third-party-media | no | `9ed636b8954ac340…` |
| `feed/media/3p/3099601b92bd8679cc824b6def180e7cf0e044b39a5e78e0b98aea8bb365a12c/hero.jpg` | 294325 | image | <100MiB github-eligible | third-party-media | no | `eb2913f11441529f…` |
| `feed/media/3p/3afd9a17021e1c77379dcd7d8026155c3f47bb1b8d0833b6fc4722dfe3a4d858/hero.jpg` | 48873 | image | <100MiB github-eligible | third-party-media | no | `f859c3c733794e74…` |
| `feed/media/3p/3d88a8ca7d5ac07504694e090d216506600a074e57cb78f5c28726f4bf42b165/hero.webp` | 101678 | image | <100MiB github-eligible | third-party-media | no | `43696e925bff6e92…` |
| `feed/media/3p/3e0124d811fa206195dd7ac91f73069c4f76d7e1a0335db59fdd1b586f4906af/hero.jpg` | 156069 | image | <100MiB github-eligible | third-party-media | no | `85ac16b5e042250b…` |
| `feed/media/3p/3e805d6bed71ec963ad3590f026f2522c503949d1d224605ba1a53adcd873146/hero.jpg` | 225778 | image | <100MiB github-eligible | third-party-media | no | `acc6bb607850b945…` |
| `feed/media/3p/4646d756a4af814cb480b0c24b194a8b703384e071fa652ef9cb1f3156555119/hero.webp` | 700896 | image | <100MiB github-eligible | third-party-media | no | `d4e076221e3810c5…` |
| `feed/media/3p/4e951074105fcdd579a7f8c3dafed68143d1a7edeb4c73d60f8380f4658e328b/hero.jpg` | 154799 | image | <100MiB github-eligible | third-party-media | no | `7aa3329ec3967aa3…` |
| `feed/media/3p/526a2a759ac5925a78fe3c65e0820716f772ecc9d28b0802db1b726dcdbdedc9/hero.jpg` | 44810 | image | <100MiB github-eligible | third-party-media | no | `55b562c52ed11fa4…` |
| `feed/media/3p/53900fb9c434315f8f3e237f56c953d337a658a2379ca670679f8418dedfd3d5/hero.jpg` | 146574 | image | <100MiB github-eligible | third-party-media | no | `daefc141df47539b…` |
| `feed/media/3p/5a0e21e3b23f18a115d8cb77a7cccb9eb1013c9ba7859761eddb068fa7c6a8fb/hero.jpg` | 310349 | image | <100MiB github-eligible | third-party-media | no | `57ce4999cbad6337…` |
| `feed/media/3p/5d925db75585f4f6e98cb1531b35c9ddca78e95de128ff7e16c951b674cee4cc/hero.png` | 127798 | image | <100MiB github-eligible | third-party-media | no | `7ecfae9b419eba4f…` |
| `feed/media/3p/69145e77a0ad0c561937458cb43ce456ba0cd87dc707f643d7fb4b442d2000ae/hero.jpg` | 580410 | image | <100MiB github-eligible | third-party-media | no | `e4b4d334632a2b4c…` |
| `feed/media/3p/6b834fee105a24b16ba79f3d901f671891f478e566574fd9730d6b3ddf4e46a6/hero.webp` | 81772 | image | <100MiB github-eligible | third-party-media | no | `0c02f3091abae88b…` |
| `feed/media/3p/6cc1fbe8e002b1be2e37e5605e6d37b308ade839cdec02a7af3ba2eea23271ff/hero.webp` | 89436 | image | <100MiB github-eligible | third-party-media | no | `a2e4e90649bc8d08…` |
| `feed/media/3p/6e908039ce8420c35204312bda58958e8fe3792b5947353299be8a52f1825efb/hero.png` | 63644 | image | <100MiB github-eligible | third-party-media | no | `ee942ad3a2817a8f…` |
| `feed/media/3p/712237cbe682da38a33c9a98b276d0ed9268fd396b3144a739163e64ef174776/hero.jpg` | 269461 | image | <100MiB github-eligible | third-party-media | no | `11d63fc3b15c2397…` |
| `feed/media/3p/7874909ef01681c47f5d37f911a8e6f6cfb6c4a7d0ce6acbdde098cdb4743453/hero.png` | 60091 | image | <100MiB github-eligible | third-party-media | no | `d2f24392df485623…` |
| `feed/media/3p/7a23729d37dadb7bbb56468e7c1e4a05d2fd6982857522df1f018e53e0bc55d4/hero.jpg` | 143694 | image | <100MiB github-eligible | third-party-media | no | `405be0c01225aa24…` |
| `feed/media/3p/7c11e40812c8f344a939219cba3673b81547fd68c2dd5a9ed4c8f521269ba6ee/hero.webp` | 50454 | image | <100MiB github-eligible | third-party-media | no | `95b124fa23ed1fa4…` |
| `feed/media/3p/7dfcb6d1ae555d73e4d44ffc917f90dffbc923ab9414b4a09d0a84d5594d5cb8/hero.jpg` | 142129 | image | <100MiB github-eligible | third-party-media | no | `f9d228f09ba3a80e…` |
| `feed/media/3p/8270de326a47bc90de82494e944040448dda00c92b00f54aa658326f9d79299b/hero.png` | 71057 | image | <100MiB github-eligible | third-party-media | no | `8c0b978ce4e9f97a…` |
| `feed/media/3p/837be9995b61e725be86444ca0e26d361b560fe90abc3d119885ceaa13802327/hero.png` | 67731 | image | <100MiB github-eligible | third-party-media | no | `e2e8dcbf15377176…` |
| `feed/media/3p/854ba33add8aae9cd2e87c9385b8a0911e38d958254ce7ee96b6eba6da37ac35/hero.webp` | 303666 | image | <100MiB github-eligible | third-party-media | no | `c50369d0ca862655…` |
| `feed/media/3p/897ee0d03b2488702561740cbb3b1b96ca086a35250b13445050714973a36e9e/hero.jpg` | 131582 | image | <100MiB github-eligible | third-party-media | no | `8d7baa2fee014929…` |
| `feed/media/3p/98140aa47f7a0dfdddf878dac4f7394a65ca2fe434661d221d398ce2a9ce6197/hero.webp` | 49222 | image | <100MiB github-eligible | third-party-media | no | `f0319fd301190515…` |
| `feed/media/3p/983a1b70703e7d4b548f579110f74b7d888ced2fb50d722fc21a30d649bf7f73/hero.png` | 76132 | image | <100MiB github-eligible | third-party-media | no | `653002d813653e0f…` |
| `feed/media/3p/9dc4359a1a65e6832e4354ba2a12ddc9043bb537c0cb647909f9241962a757c3/hero.webp` | 143958 | image | <100MiB github-eligible | third-party-media | no | `50cdbee398636718…` |
| `feed/media/3p/9f574c4bf2d77c0e127c80c1ff9475e87f8fbaaed5706e5783d92cafebbafa83/hero.webp` | 49040 | image | <100MiB github-eligible | third-party-media | no | `e85ff0a6a121e44a…` |
| `feed/media/3p/aa7833aae24af258789b0a143cccde35c601c0ff4e3f3af98d7346abef08b2c2/hero.jpg` | 323030 | image | <100MiB github-eligible | third-party-media | no | `9018283819d10944…` |
| `feed/media/3p/b8b78b3107bb2d46373027c9ce8524bf68e8d079a3bf1f215fc42236ad14efd8/hero.jpg` | 131424 | image | <100MiB github-eligible | third-party-media | no | `941b033b3aea2361…` |
| `feed/media/3p/bce7cf79701bb8e9f02c0fa44d0ee3acd4670ed8d41b80a950c67aef69bdaa8c/hero.webp` | 71428 | image | <100MiB github-eligible | third-party-media | no | `140cd43a712f0024…` |
| `feed/media/3p/bf91bda3c0d8ef27b63ac885463a3cd7635d3e8bf646f32c48c39d9feb5a0062/hero.jpg` | 545003 | image | <100MiB github-eligible | third-party-media | no | `5ef638f8ea5bd04b…` |
| `feed/media/3p/c1930a430fd51f00b5b0e0d296085b95b8a7639f0559a232efa81fdea01d8c78/hero.png` | 75241 | image | <100MiB github-eligible | third-party-media | no | `ad41744a433de3e6…` |
| `feed/media/3p/c6aea0b422166325ee26b820b006853d22d1875b1ca6a43bf3dc2ce161d06f42/hero.png` | 20057 | image | <100MiB github-eligible | third-party-media | no | `a71be6596a84b5ba…` |
| `feed/media/3p/d0c77fdb461ae6d0494718cba128cd979e98bd9323bea58b414b33cf48f24978/hero.png` | 120187 | image | <100MiB github-eligible | third-party-media | no | `6ba7ca5a6411f14c…` |
| `feed/media/3p/d0eb5e9d089e2a423bb33945baed2f20e54622261f5d75124c3bd302af86b842/hero.png` | 99829 | image | <100MiB github-eligible | third-party-media | no | `f4b78f2d814056b0…` |
| `feed/media/3p/e3eb7f59345fc3b4defb993c8468b45f00bf80c25ee9bfea06b0ddf25c607ecc/hero.png` | 45777 | image | <100MiB github-eligible | third-party-media | no | `4cd05b6c8f0c50e2…` |
| `feed/media/3p/f5c949a98a76cb72d3a3516e7964adea4a51a4212842e4dfd1bb3f92c57e71d2/hero.webp` | 65656 | image | <100MiB github-eligible | third-party-media | no | `7d50cb5823da6f41…` |
| `feed/media/3p/f9192e3cfb546e211f12a48d5d56aefb7606a0bc7349c9d2909d693e7ec81a1e/hero.webp` | 78964 | image | <100MiB github-eligible | third-party-media | no | `9322414dff1e7900…` |
| `feed/media/3p/ff1ada313ee2394bab81a9572f93b7137367ce70efd562f42e4cf5fadf30e66e/hero.png` | 78632 | image | <100MiB github-eligible | third-party-media | no | `b90f794ad1baf755…` |
| `goals/1500-strategy-ascendancy-intake/hidden_files/batches/momentum-001-v2-final/push-paths.bin` | 103 | binary | <100MiB github-eligible | candidate | yes | `4e2359bf1d0b863d…` |
| `goals/1500-strategy-ascendancy-intake/hidden_files/condense/condensed-registry.json` | 1284021 | large-text/data | <100MiB github-eligible | candidate | yes | `81b0d8ae7a4ddcc7…` |
| `goals/1500-strategy-ascendancy-intake/hidden_files/condense/tiers.json` | 538144 | large-text/data | <100MiB github-eligible | candidate | yes | `dc117faaa7c81ae2…` |
| `goals/1500-strategy-ascendancy-intake/hidden_files/ledger-v2-backfill-proposed.jsonl` | 546596 | large-text/data | <100MiB github-eligible | candidate | yes | `0f44eecdb3d2ab7c…` |
| `goals/1500-strategy-ascendancy-intake/hidden_files/ledger.jsonl` | 711337 | large-text/data | <100MiB github-eligible | candidate | yes | `ef57c5b64baf7750…` |
| `icarus-services/state/icarus_services.sqlite3` | 23044096 | database | <100MiB github-eligible | state-hold | no | `dc8a58c41d4f6834…` |
| `imagine_media/media-generation-kawaii-moe-anime-illustration-0-9dee35d1-d97a-4d44-98a7-8118c98bd1a2.webp` | 449054 | image | <100MiB github-eligible | candidate | yes | `e02ae5b70287bf98…` |
| `imagine_media/media-generation-stylized-3d-cg-children-s-anim-0-1d6b187c-c2a5-493a-9584-8e775b820935.webp` | 689264 | image | <100MiB github-eligible | candidate | yes | `9c44efc3ad0281bd…` |
| `imagine_media/media-generation-the-boys-skin-needs-to-be-slig-0-483d6519-8c0e-4661-a063-6d2b1aeff600.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `onboarding_tour/artifact.png` | 461569 | image | <100MiB github-eligible | system-asset | no | `c27f2a4d68de89ce…` |
| `onboarding_tour/avatars.png` | 1815196 | image | <100MiB github-eligible | system-asset | no | `acc052f2874e89c1…` |
| `onboarding_tour/crons.png` | 345826 | image | <100MiB github-eligible | system-asset | no | `f2304e0fe995e350…` |
| `onboarding_tour/goals.png` | 323645 | image | <100MiB github-eligible | system-asset | no | `235a4ebb30c6383b…` |
| `pocket-js-port/paths.bin` | 326 | binary | <100MiB github-eligible | candidate | yes | `fabca8f76193895a…` |
| `pocket-js-port/repo/ultra/skills-bundle-vet-results.json` | 946490 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `05cd07acbba9b95c…` |
| `pocket-to-infinity/app/Pocket-Galaxy.html` | 4098327 | large-text/data | <100MiB github-eligible | candidate | yes | `d7c03657a2e70b11…` |
| `pocket-to-infinity/app/ROUTE-INVENTORY.json` | 796896 | large-text/data | <100MiB github-eligible | candidate | yes | `7a4b327c28a9c47f…` |
| `pocket-to-infinity/app/source/remote-registry.json.gz` | 94 | archive/package | <100MiB github-eligible | candidate | yes | `565e3944fe602204…` |
| `pocket-to-infinity/auditable-handoff-2333/invocable-receipts.jsonl` | 2087754 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `a09176755d1e855b…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-00.jsonl` | 1828836 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `acb0d0d8962c6ee7…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-01.jsonl` | 1830091 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `af6231115994d347…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-02.jsonl` | 1826963 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `4a9b18015954baa3…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-03.jsonl` | 1827912 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `59f0aab24e32ed1e…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-04.jsonl` | 1829277 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `d82003be603c633d…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-05.jsonl` | 1828647 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `8cfcd5934d0a6343…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-06.jsonl` | 1828197 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `af417e13594f8ff3…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-07.jsonl` | 1828683 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `a1ce92979b02457f…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-08.jsonl` | 1827989 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `1f3241c6d04707fe…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-09.jsonl` | 1828007 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `8ee367e1b4392543…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-10.jsonl` | 1828607 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `4016163462291c93…` |
| `pocket-to-infinity/auditable-handoff-2333/registry-parts/registry-11.jsonl` | 1828144 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `c7fc82ae7d887e38…` |
| `pocket-to-infinity/auditable-handoff-2333/source/ROUTE-INVENTORY.json` | 796896 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `7a4b327c28a9c47f…` |
| `pocket-to-infinity/index/catalog.sqlite` | 29270016 | database | <100MiB github-eligible | candidate | yes | `bcf153539760b414…` |
| `pocket-to-infinity/pushall-stage/ultra/invocable-registry-20261231.jsonl` | 688115 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `24d4a98d7456dc13…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part00` | 1500000 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `fac21e2b4312df3d…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part01` | 1500000 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `f2deb306824afbb4…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part02` | 1500000 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `deb60a9f63e6d0f1…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part03` | 1500000 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `901c4c5a8cd9ba3b…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part04` | 1500000 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `944f64b21a7a98c3…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enriched.json.part05` | 1363648 | large-file | <100MiB github-eligible | duplicate-stage-copy | no | `bcca90ca4409ffaa…` |
| `pocket-to-infinity/pushall-stage/ultra/mcp-wave9-enrichment.json` | 1197078 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `bc7feb816eebc848…` |
| `pocket-to-infinity/repo-brain/ultra/skills-bundle-vet-results.json` | 946490 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `05cd07acbba9b95c…` |
| `pocket-to-infinity/site-fix/Pocket-Galaxy.html` | 4098327 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `d7c03657a2e70b11…` |
| `pocket-to-infinity/staging/pocket/Pocket-Galaxy.html` | 4098327 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `d7c03657a2e70b11…` |
| `pocket-to-infinity/staging/pocket/ROUTE-INVENTORY.json` | 796896 | large-text/data | <100MiB github-eligible | duplicate-stage-copy | no | `7a4b327c28a9c47f…` |
| `pocket-to-infinity/staging/pocket/source/remote-registry.json.gz` | 94 | archive/package | <100MiB github-eligible | duplicate-stage-copy | no | `565e3944fe602204…` |
| `pocket-to-infinity/ultra/catalog-pre-biomcp-flip-backup.sqlite` | 26681344 | database | <100MiB github-eligible | archive-only-history | no | `6ead21b08f344589…` |
| `pocket-to-infinity/ultra/catalog-pre-broadening-20261230-backup.sqlite` | 15462400 | database | <100MiB github-eligible | archive-only-history | no | `7548938db4a881b4…` |
| `pocket-to-infinity/ultra/catalog-pre-connector-unlock-20261230-backup.sqlite` | 12828672 | database | <100MiB github-eligible | archive-only-history | no | `a340e2651db4878a…` |
| `pocket-to-infinity/ultra/catalog-pre-deferred-downloads-backup.sqlite` | 15351808 | database | <100MiB github-eligible | archive-only-history | no | `4cdda5571ec8f1cb…` |
| `pocket-to-infinity/ultra/catalog-pre-discovery-20261230-backup.sqlite` | 12836864 | database | <100MiB github-eligible | archive-only-history | no | `8fefe701717fddbf…` |
| `pocket-to-infinity/ultra/catalog-pre-expansion-20261230-backup.sqlite` | 11849728 | database | <100MiB github-eligible | archive-only-history | no | `817cdaea7e9166b5…` |
| `pocket-to-infinity/ultra/catalog-pre-frontier-wave2-backup.sqlite` | 10985472 | database | <100MiB github-eligible | archive-only-history | no | `4597b868ee3d29c3…` |
| `pocket-to-infinity/ultra/catalog-pre-frontier-wave3-backup.sqlite` | 11685888 | database | <100MiB github-eligible | archive-only-history | no | `f257fab01b2517f8…` |
| `pocket-to-infinity/ultra/catalog-pre-hf-wave2-backup.sqlite` | 19529728 | database | <100MiB github-eligible | archive-only-history | no | `203830cd51edfb5d…` |
| `pocket-to-infinity/ultra/catalog-pre-infisical-retry-backup.sqlite` | 20774912 | database | <100MiB github-eligible | archive-only-history | no | `a2a04f778fe6aae7…` |
| `pocket-to-infinity/ultra/catalog-pre-invoke-exec-backup.sqlite` | 10117120 | database | <100MiB github-eligible | archive-only-history | no | `0bb311ea73beec9f…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-enrichment-wave3-backup.sqlite` | 20779008 | database | <100MiB github-eligible | archive-only-history | no | `a4621348a4eb9fc4…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-smoke-wave5-backup.sqlite` | 24276992 | database | <100MiB github-eligible | archive-only-history | no | `2b3996d57455f29c…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-smoke-wave8-backup.sqlite` | 25088000 | database | <100MiB github-eligible | archive-only-history | no | `3178d2bbb8e17043…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave2-backup.sqlite` | 18702336 | database | <100MiB github-eligible | archive-only-history | no | `4b6d38564c82dda7…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave4-backup.sqlite` | 21819392 | database | <100MiB github-eligible | archive-only-history | no | `fd46a5a4fe2f7bc3…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave5-backup.sqlite` | 22859776 | database | <100MiB github-eligible | archive-only-history | no | `2af76b9a9fce0586…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave6-backup.sqlite` | 23662592 | database | <100MiB github-eligible | archive-only-history | no | `45d781207dd40264…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave7-backup.sqlite` | 24309760 | database | <100MiB github-eligible | archive-only-history | no | `d8ca44bc7d2e4578…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave8-backup.sqlite` | 25141248 | database | <100MiB github-eligible | archive-only-history | no | `eea237a40ab14be5…` |
| `pocket-to-infinity/ultra/catalog-pre-mcp-wave9-backup.sqlite` | 26681344 | database | <100MiB github-eligible | archive-only-history | no | `8d997b14ca732761…` |
| `pocket-to-infinity/ultra/catalog-pre-new-horizons-wave1-backup.sqlite` | 11751424 | database | <100MiB github-eligible | archive-only-history | no | `ec46bc4cabf3f80d…` |
| `pocket-to-infinity/ultra/catalog-pre-phase3-backup.sqlite` | 9916416 | database | <100MiB github-eligible | archive-only-history | no | `d231454c04929393…` |
| `pocket-to-infinity/ultra/catalog-pre-skills-vet-backup.sqlite` | 10117120 | database | <100MiB github-eligible | archive-only-history | no | `a20b3042640ca9c8…` |
| `pocket-to-infinity/ultra/catalog-pre-skills-vet-continuation-backup.sqlite` | 11165696 | database | <100MiB github-eligible | archive-only-history | no | `1e857f0fb7a0b350…` |
| `pocket-to-infinity/ultra/catalog-pre-skills-vet-sampled-backup.sqlite` | 11948032 | database | <100MiB github-eligible | archive-only-history | no | `fd60c85a72dfcd8e…` |
| `pocket-to-infinity/ultra/catalog-pre-u1-backup.sqlite` | 9895936 | database | <100MiB github-eligible | archive-only-history | no | `5de7bc2c16afcb1b…` |
| `pocket-to-infinity/ultra/catalog-pre-u2-backup.sqlite` | 11059200 | database | <100MiB github-eligible | archive-only-history | no | `68760fa4a7ad0a5b…` |
| `pocket-to-infinity/ultra/catalog-pre-u3-backup.sqlite` | 11788288 | database | <100MiB github-eligible | archive-only-history | no | `7c463947b0d73853…` |
| `pocket-to-infinity/ultra/catalog-pre-u4-backup.sqlite` | 12836864 | database | <100MiB github-eligible | archive-only-history | no | `b12d11ab407c7c4c…` |
| `pocket-to-infinity/ultra/catalog-pre-u4-flip-backup.sqlite` | 18661376 | database | <100MiB github-eligible | archive-only-history | no | `a575f724fc78b6e5…` |
| `pocket-to-infinity/ultra/catalog-pre-u5-flip-backup.sqlite` | 20742144 | database | <100MiB github-eligible | archive-only-history | no | `533bb9628c2ec4ba…` |
| `pocket-to-infinity/ultra/catalog.sqlite.bak-pre-phase2` | 9895936 | large-file | <100MiB github-eligible | archive-only-history | no | `5de7bc2c16afcb1b…` |
| `pocket-to-infinity/ultra/composio-scratch/framework-sitemap.xml` | 2425396 | large-text/data | <100MiB github-eligible | third-party-scratch | no | `552f8592378e39b2…` |
| `pocket-to-infinity/ultra/composio-scratch/initial-toolkits.json` | 2721953 | large-text/data | <100MiB github-eligible | third-party-scratch | no | `1dd97b56a1dda48b…` |
| `pocket-to-infinity/ultra/composio-scratch/llms-full.txt` | 1059378 | large-text/data | <100MiB github-eligible | third-party-scratch | no | `2745ed978f3d0ae8…` |
| `pocket-to-infinity/ultra/composio-scratch/toolkits-instant.html` | 3178107 | large-text/data | <100MiB github-eligible | third-party-scratch | no | `f21a299384913a75…` |
| `pocket-to-infinity/ultra/composio-scratch/toolkits.html` | 3178107 | large-text/data | <100MiB github-eligible | third-party-scratch | no | `f21a299384913a75…` |
| `pocket-to-infinity/ultra/composio-toolkits-manifest.json` | 1659856 | large-text/data | <100MiB github-eligible | candidate | yes | `e5d8d898e61c1952…` |
| `pocket-to-infinity/ultra/discovery-mcp-awesome-manifest.json` | 54757455 | large-text/data | <100MiB github-eligible | candidate | yes | `8fd0d013ba76f3a0…` |
| `pocket-to-infinity/ultra/discovery-packages-manifest.json` | 444769 | large-text/data | <100MiB github-eligible | candidate | yes | `00061d367c649461…` |
| `pocket-to-infinity/ultra/hf-wave2-manifest.json` | 842148 | large-text/data | <100MiB github-eligible | candidate | yes | `b28ea5b8323fd196…` |
| `pocket-to-infinity/ultra/mcp-enrichment-wave3-enriched.json` | 1699701 | large-text/data | <100MiB github-eligible | candidate | yes | `d98c552b452e3ecb…` |
| `pocket-to-infinity/ultra/mcp-wave4-laneA-enriched.json` | 1920791 | large-text/data | <100MiB github-eligible | candidate | yes | `779371c59ce2c1d8…` |
| `pocket-to-infinity/ultra/mcp-wave5-enriched.json` | 2052319 | large-text/data | <100MiB github-eligible | candidate | yes | `93b47ca2e57cdeea…` |
| `pocket-to-infinity/ultra/mcp-wave6-enriched.json` | 1700729 | large-text/data | <100MiB github-eligible | candidate | yes | `b2ea29d6e034d1d6…` |
| `pocket-to-infinity/ultra/mcp-wave7-enriched.json` | 2487726 | large-text/data | <100MiB github-eligible | candidate | yes | `44b22b104daaa8ea…` |
| `pocket-to-infinity/ultra/mcp-wave8-enriched.json` | 4636965 | large-text/data | <100MiB github-eligible | candidate | yes | `54019170c8e1daf8…` |
| `pocket-to-infinity/ultra/mcp-wave8-enrichment.json` | 692450 | large-text/data | <100MiB github-eligible | candidate | yes | `23d51a3a86bb1e71…` |
| `pocket-to-infinity/ultra/mcp-wave9-enriched.json` | 8863648 | large-text/data | <100MiB github-eligible | candidate | yes | `64bc0931c08ae504…` |
| `pocket-to-infinity/ultra/mcp-wave9-enrichment.json` | 1197078 | large-text/data | <100MiB github-eligible | candidate | yes | `bc7feb816eebc848…` |
| `pocket-to-infinity/ultra/skills-bundle-vet-results.json` | 946490 | large-text/data | <100MiB github-eligible | candidate | yes | `05cd07acbba9b95c…` |
| `pocket-to-infinity/ultra/tmp/discovery-hf-pwc-scout.json` | 1076124 | large-text/data | <100MiB github-eligible | candidate | yes | `c7fe873eee6e0761…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/alembic-1.20.1-py3-none-any.whl` | 270355 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9970712cfb81ea26…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/bcolz_zipline-1.13.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | 5518540 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0e0c05fb73e4726f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/beautifulsoup4-4.15.0-py3-none-any.whl` | 109924 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d6f88de62e1d4e38…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/blosc2-4.18.0-cp311-abi3-manylinux_2_28_x86_64.whl` | 6748463 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `17ab99179081db80…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/bottleneck-1.6.1-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 394603 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `80efa32021fe3d79…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/certifi-2026.11.20-py3-none-any.whl` | 127913 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7422df25243767b9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/cffi-2.1.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 221822 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c1453022f490d245…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/charset_normalizer-3.5.3-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 257134 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e5e4785d8a0adead…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/click-8.5.1-py3-none-any.whl` | 126163 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `8bb5376d20069503…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/curl_cffi-0.18.0-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 13752662 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `bda5a6b4c6f78a87…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/empyrical_reloaded-0.5.9-py3-none-any.whl` | 32403 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d1ffd695f2f4685c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/exchange_calendars-4.13.4-py3-none-any.whl` | 214621 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `81527406b14087b1…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/formulaic-1.2.2-py3-none-any.whl` | 118939 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0f84ff49e3fc9dc0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/h5py-3.16.0-cp312-cp312-manylinux_2_28_x86_64.whl` | 5405250 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `dfc21898ff025f1e…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/idna-3.22-py3-none-any.whl` | 70668 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `31a31af1332d7100…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/interface_meta-2.0.1-py3-none-any.whl` | 15330 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f38016bef9a4429b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/intervaltree-3.2.1-py2.py3-none-any.whl` | 25929 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a8a8381bbd35d48c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/iso3166-3.0.0-py3-none-any.whl` | 8949 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `990b1e6a433ffd89…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/iso4217-1.16.20260101-py2.py3-none-any.whl` | 11991 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `69c591b93c7d783e…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/korean_lunar_calendar-0.4.0-py3-none-any.whl` | 11323 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c042e20de0bb702a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/lru_dict-1.4.1-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 31960 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `40927a6a4284d437…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/lxml-6.2.1-cp312-cp312-manylinux_2_26_x86_64.manylinux_2_28_x86_64.whl` | 5274593 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0871dd64bfd2e230…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/mako-1.4.3-py3-none-any.whl` | 80164 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `723296007c870bfd…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/markupsafe-3.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 22985 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `8e124f974786f831…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/msgpack-1.2.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 475652 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c4d5bbdbea8f5669…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/multipledispatch-1.0.0-py3-none-any.whl` | 12818 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0c53cd8b077546da…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/narwhals-2.31.0-py3-none-any.whl` | 510583 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0c24d825592f8dee…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/ndindex-1.10.1-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl` | 546875 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `03cf1e6cdac876bd…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/networkx-3.7-py3-none-any.whl` | 2142205 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e3fd2c13a7814cee…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/numexpr-2.14.2-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | 445187 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d6a5d8fc7016bf6f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/numpy-2.6.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | 16399483 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9c1737987e8ec612…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/packaging-26.4-py3-none-any.whl` | 140049 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `81383611a09c1bc0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/pandas-2.3.3-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl` | 12362693 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `b3d11d2fda7eb164…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/pandas_datareader-0.11.1-py3-none-any.whl` | 65904 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `adec218aa38c0f20…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/patsy-1.0.3-py2.py3-none-any.whl` | 233318 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d3dbebe8fd5f46e2…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/peewee-4.5.5-py3-none-any.whl` | 202812 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d6afbc403a1eef32…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/platformdirs-4.16.0-py3-none-any.whl` | 95660 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `b1e850499b77dd0c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/protobuf-7.37.1-cp310-abi3-manylinux2014_x86_64.whl` | 360691 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `bd78ca54d30a0569…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/py_cpuinfo-9.0.0-py3-none-any.whl` | 22335 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `859625bc251f64e2…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/pycparser-3.12-py3-none-any.whl` | 62600 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a076f3f489b39b43…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/pyluach-2.3.0-py3-none-any.whl` | 25914 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4497b731aef59508…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/python_dateutil-4.0.0-py3-none-any.whl` | 92853 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a5e246f79eb80475…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/pytz-2026.6-py2.py3-none-any.whl` | 506321 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7fed3fee8fd6bd4a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/requests-2.34.2-py3-none-any.whl` | 73075 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2a0d60c172f83ac6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/scipy-1.18.1-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | 35344199 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f55fa87b6c612ecd…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/setuptools-84.2.1-py3-none-any.whl` | 876263 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `ca140b45d5325a94…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/six-1.17.0-py2.py3-none-any.whl` | 11050 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4721f391ed90541f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/sortedcontainers-2.4.0-py2.py3-none-any.whl` | 29575 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a163dcaede0f1c02…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/soupsieve-4.1.6-py3-none-any.whl` | 66010 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `85558f511c7d71e6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/sqlalchemy-2.1.10-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 4753797 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e2a8b2602a100a9c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/statsmodels-0.15.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | 12042643 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c6f2bd48915cc9b3…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/tables-3.12.0-cp311-abi3-manylinux_2_28_x86_64.whl` | 7903490 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d9fd58dcb0690b1a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/threadpoolctl-3.8.0-py3-none-any.whl` | 32091 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f1b49c82704d50f1…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/toolz-1.2.0-py3-none-any.whl` | 60789 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `890f820b1cb81527…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/typing_extensions-4.16.0-py3-none-any.whl` | 45571 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `481caa481374e813…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/tzdata-2026.6-py2.py3-none-any.whl` | 348210 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0a10eec6e13ef16b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/urllib3-2.8.1-py3-none-any.whl` | 137362 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `12e17a1ecf5a4b92…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/websockets-17.4-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 226321 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9ae1429ee9e52b13…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/wrapt-2.5.2-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 250614 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `092472b7b1494dee…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/yfinance-1.9.0-py3-none-any.whl` | 165048 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2b1e5a18dc5184e1…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-9xhp1hi2/zipline_reloaded-3.2.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 12454805 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `05a35e42c004ffc7…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/annotated_doc-0.0.7-py3-none-any.whl` | 5286 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `6bc31bbbec6dfaae…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/annotated_types-0.9.0-py3-none-any.whl` | 13501 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `aaec44242fa1ca64…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/anthropic-2.25.0-py3-none-any.whl` | 3326000 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `59470fb899e8312f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/anyio-4.17.0-py3-none-any.whl` | 134670 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `211f4001d0faeb9c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/boto3-1.45.11-py3-none-any.whl` | 140999 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `288727074da59b19…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/botocore-1.45.11-py3-none-any.whl` | 17721564 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `43607ae241b05d5e…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/certifi-2026.11.20-py3-none-any.whl` | 127913 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7422df25243767b9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/cffi-2.1.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 221822 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c1453022f490d245…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/charset_normalizer-3.5.3-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 257134 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e5e4785d8a0adead…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/click-8.5.1-py3-none-any.whl` | 126163 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `8bb5376d20069503…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/cryptography-51.0.1-cp311-abi3-manylinux_2_34_x86_64.whl` | 4922676 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `17805e0fa1d90997…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/distro-1.9.0-py3-none-any.whl` | 20277 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7bffd925d65168f8…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/docstring_parser-0.18.0-py3-none-any.whl` | 22484 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `b3fcbed555c47d84…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/google_auth-2.63.7-py3-none-any.whl` | 283441 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f16b9bebc3ce358c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/h11-0.16.0-py3-none-any.whl` | 37515 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `63cf8bbe7522de3b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/httpcore-1.0.9-py3-none-any.whl` | 78784 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2d400746a40668fc…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/httpcore2-2.18.4-py3-none-any.whl` | 88157 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e9f94085143ae194…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/httpx-0.29.0-py3-none-any.whl` | 73532 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `6734dcf742ced6e8…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/httpx2-2.18.4-py3-none-any.whl` | 100778 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4927c24567c854a0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/idna-3.22-py3-none-any.whl` | 70668 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `31a31af1332d7100…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/jiter-0.21.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 456712 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `3fcc29e0ed1e2988…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/jmespath-1.1.0-py3-none-any.whl` | 20419 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a5663118de4908c9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/jsonpatch-1.49-py3-none-any.whl` | 27388 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2d8558b2e1cb9a5a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/jsonpointer-3.13-py3-none-any.whl` | 10686 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `692647a7b826f64d…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langchain_anthropic-1.9.3-py3-none-any.whl` | 76785 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `6e3d2b18407917ea…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langchain_aws-1.10.6-py3-none-any.whl` | 280943 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `ee9f3419169d5f79…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langchain_core-1.9.8-py3-none-any.whl` | 598170 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `3185da87973748b3…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langchain_openai-1.8.11-py3-none-any.whl` | 162407 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0c526ad2803b02a0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langchain_protocol-0.0.22-py3-none-any.whl` | 7579 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d264998a507b7353…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langgraph-1.3.6-py3-none-any.whl` | 280583 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `08916aa216b6da82…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langgraph_checkpoint-4.4.2-py3-none-any.whl` | 62459 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `fa1db23d1c475487…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langgraph_prebuilt-1.2.0-py3-none-any.whl` | 42730 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a79f2561fe4731c7…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langgraph_sdk-0.4.17-py3-none-any.whl` | 172662 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e73b9e9bc5724fd7…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/langsmith-0.18.4-py3-none-any.whl` | 1267107 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d4cb24d7eaccd1f0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/markdown_it_py-4.4.0-py3-none-any.whl` | 100181 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `54aabf22be5c222f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/mdurl-0.1.2-py3-none-any.whl` | 9979 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `84008a41e51615a4…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/meteorjson-3.13.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 132019 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2cebda4463266ab9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/numpy-2.6.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | 16399483 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9c1737987e8ec612…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/openai-3.77.0-py3-none-any.whl` | 2842708 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c3681a5d0a06f008…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/opentelemetry_api-1.46.2-py3-none-any.whl` | 66146 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `fabde235081afc2c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/ormsgpack-1.13.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 273922 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f817950f3c268af0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/packaging-26.4-py3-none-any.whl` | 140049 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `81383611a09c1bc0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pyasn1-0.6.5-py3-none-any.whl` | 84807 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4017b0fce125096b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pyasn1_modules-0.4.2-py3-none-any.whl` | 181259 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `29253a9207ce32b6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pycparser-3.12-py3-none-any.whl` | 62600 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a076f3f489b39b43…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pydantic-2.14.4-py3-none-any.whl` | 494865 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `653a2ad9f6d88585…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pydantic_core-2.50.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 2264846 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `470bbc2495367f60…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pygments-2.21.1-py3-none-any.whl` | 1256096 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `25abec17e464ad42…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/python_dateutil-4.0.0-py3-none-any.whl` | 92853 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a5e246f79eb80475…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pywhatwgurl-0.1.1-py3-none-any.whl` | 26605 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d67072d3f702f899…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/pyyaml-6.0.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 848765 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `16aa9de7f6e3f719…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/regex-2026.5.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 801239 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `dd2810d22146b6d8…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/requests-2.34.2-py3-none-any.whl` | 73075 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2a0d60c172f83ac6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/requests_toolbelt-1.0.0-py2.py3-none-any.whl` | 54481 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `cccfdd665f0a24fc…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/rich-15.0.0-py3-none-any.whl` | 310654 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `33bd4ef74232fb73…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/s3transfer-0.19.5-py3-none-any.whl` | 97181 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0b4f8516a5dda809…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/semver-3.2.2-py3-none-any.whl` | 20355 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7ae23e812c4c274d…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/shellingham-1.5.4-py2.py3-none-any.whl` | 9755 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7ecfff8f2fd72616…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/skillspector-2.14.0-py3-none-any.whl` | 1405274 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c3e5b68d10945626…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/sniffio-1.3.1-py3-none-any.whl` | 10235 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2f6da418d1f1e0fd…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tenacity-9.2.1-py3-none-any.whl` | 32310 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9e56f17539296baa…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tiktoken-0.14.0-cp312-cp312-manylinux_2_28_x86_64.whl` | 1204197 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7896eea257fe497a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tree_sitter-0.25.2-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 635418 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `b43a9e4c89d4d083…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tree_sitter_bash-0.25.1-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 231981 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `3f484c4bb8796cde…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tree_sitter_javascript-0.25.0-cp310-abi3-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 99728 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9dc04ba91fc85833…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tree_sitter_typescript-0.23.2-cp39-abi3-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | 344960 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e96d36b85bcacdeb…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/truststore-0.10.5-py3-none-any.whl` | 19017 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9aaaedaefaf06d8b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/typer-0.23.2-py3-none-any.whl` | 56834 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e9c8dc380f82450b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/typing_extensions-4.16.0-py3-none-any.whl` | 45571 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `481caa481374e813…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/typing_inspection-0.4.5-py3-none-any.whl` | 14874 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `bc210535442b39e1…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/tzdata-2026.6-py2.py3-none-any.whl` | 348210 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0a10eec6e13ef16b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/urllib3-2.8.1-py3-none-any.whl` | 137362 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `12e17a1ecf5a4b92…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/uuid_utils-1.3.0-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 331414 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7f389179c05939d6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/websockets-17.4-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 226321 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9ae1429ee9e52b13…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/xxhash-4.1.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 472238 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `34b86625dc36b544…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/yara_python-4.5.4-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | 2332343 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e5eae935b05a9f8d…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-rteo99wf/zstandard-0.26.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 5567724 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9ee8f2c780ebbb80…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/agentdojo-0.1.35-py3-none-any.whl` | 192363 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `364bea4219716b71…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/annotated_types-0.9.0-py3-none-any.whl` | 13501 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `aaec44242fa1ca64…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/anthropic-2.25.0-py3-none-any.whl` | 3326000 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `59470fb899e8312f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/anyio-4.17.0-py3-none-any.whl` | 134670 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `211f4001d0faeb9c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/certifi-2026.11.20-py3-none-any.whl` | 127913 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7422df25243767b9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/cffi-2.1.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 221822 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `c1453022f490d245…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/charset_normalizer-3.5.3-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 257134 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e5e4785d8a0adead…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/click-8.5.1-py3-none-any.whl` | 126163 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `8bb5376d20069503…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/cohere-7.4.0-py3-none-any.whl` | 390689 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `10b47d787c5bec8e…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/cryptography-51.0.1-cp311-abi3-manylinux_2_34_x86_64.whl` | 4922676 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `17805e0fa1d90997…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/deepdiff-9.3.0-py3-none-any.whl` | 200736 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `076ad16c55adeb15…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/distro-1.9.0-py3-none-any.whl` | 20277 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7bffd925d65168f8…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/dnspython-2.9.2-py3-none-any.whl` | 360455 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `af15f7d385a6ae2f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/docstring_parser-0.18.0-py3-none-any.whl` | 22484 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `b3fcbed555c47d84…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/email_validator-2.4.0-py3-none-any.whl` | 36810 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4454e41c4e1c6b6c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/fastavro-1.15.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 3921653 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `0c0627ee5fcfee06…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/filelock-4.7.0-py3-none-any.whl` | 250968 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4683ff145006a0a5…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/fsspec-2026.9.0-py3-none-any.whl` | 221738 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `8dd6e646e99ea382…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/google_auth-2.63.7-py3-none-any.whl` | 283441 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f16b9bebc3ce358c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/google_genai-3.12.0-py3-none-any.whl` | 1581887 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `5e4568139b268292…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/h11-0.16.0-py3-none-any.whl` | 37515 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `63cf8bbe7522de3b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/hf_xet-1.8.2-cp38-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 4416444 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `37ca99065226ae17…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/httpcore-1.0.9-py3-none-any.whl` | 78784 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2d400746a40668fc…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/httpcore2-2.18.4-py3-none-any.whl` | 88157 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e9f94085143ae194…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/httpx-0.29.0-py3-none-any.whl` | 73532 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `6734dcf742ced6e8…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/httpx2-2.18.4-py3-none-any.whl` | 100778 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4927c24567c854a0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/huggingface_hub-2.8.0-py3-none-any.whl` | 874943 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e70940e7dda7b2c4…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/idna-3.22-py3-none-any.whl` | 70668 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `31a31af1332d7100…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/jiter-0.21.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 456712 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `3fcc29e0ed1e2988…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/jsonpatch-1.49-py3-none-any.whl` | 27388 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2d8558b2e1cb9a5a…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/jsonpointer-3.13-py3-none-any.whl` | 10686 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `692647a7b826f64d…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langchain-1.7.1-py3-none-any.whl` | 193896 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `23d3d32b8e8b1eb0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langchain_core-1.9.8-py3-none-any.whl` | 598170 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `3185da87973748b3…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langchain_protocol-0.0.22-py3-none-any.whl` | 7579 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d264998a507b7353…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langgraph-1.3.6-py3-none-any.whl` | 280583 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `08916aa216b6da82…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langgraph_checkpoint-4.4.2-py3-none-any.whl` | 62459 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `fa1db23d1c475487…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langgraph_prebuilt-1.2.0-py3-none-any.whl` | 42730 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a79f2561fe4731c7…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langgraph_sdk-0.4.17-py3-none-any.whl` | 172662 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e73b9e9bc5724fd7…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/langsmith-0.18.4-py3-none-any.whl` | 1267107 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `d4cb24d7eaccd1f0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/markdown_it_py-4.4.0-py3-none-any.whl` | 100181 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `54aabf22be5c222f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/mdurl-0.1.2-py3-none-any.whl` | 9979 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `84008a41e51615a4…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/meteorjson-3.13.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 132019 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2cebda4463266ab9…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/openai-3.76.1-py3-none-any.whl` | 2812457 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7f19d5b371e35f9b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/opentelemetry_api-1.46.2-py3-none-any.whl` | 66146 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `fabde235081afc2c…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/orderly_set-5.5.0-py3-none-any.whl` | 13068 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `46f0b801948e98f4…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/ormsgpack-1.13.1-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 273922 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `f817950f3c268af0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/packaging-26.4-py3-none-any.whl` | 140049 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `81383611a09c1bc0…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pyasn1-0.6.5-py3-none-any.whl` | 84807 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `4017b0fce125096b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pyasn1_modules-0.4.2-py3-none-any.whl` | 181259 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `29253a9207ce32b6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pycparser-3.12-py3-none-any.whl` | 62600 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `a076f3f489b39b43…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pydantic-2.14.4-py3-none-any.whl` | 494865 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `653a2ad9f6d88585…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pydantic_core-2.50.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 2264846 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `470bbc2495367f60…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pygments-2.21.1-py3-none-any.whl` | 1256096 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `25abec17e464ad42…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/python_dotenv-1.2.5-py3-none-any.whl` | 25450 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `073c49d7fb901a48…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/pyyaml-6.0.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 848765 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `16aa9de7f6e3f719…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/requests-2.34.2-py3-none-any.whl` | 73075 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2a0d60c172f83ac6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/requests_toolbelt-1.0.0-py2.py3-none-any.whl` | 54481 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `cccfdd665f0a24fc…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/rich-15.0.0-py3-none-any.whl` | 310654 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `33bd4ef74232fb73…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/sniffio-1.3.1-py3-none-any.whl` | 10235 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `2f6da418d1f1e0fd…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/tenacity-9.1.4-py3-none-any.whl` | 28926 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `6095a360c919085f…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/tokenizers-0.23.3-cp310-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | 3396193 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `376851d22bcf9d65…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/tqdm-4.70.2-py3-none-any.whl` | 80326 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `5420da0446299e28…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/truststore-0.10.5-py3-none-any.whl` | 19017 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9aaaedaefaf06d8b…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/types_requests-2.33.0.20261030-py3-none-any.whl` | 21450 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `06cfc2e92399bf46…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/typing_extensions-4.16.0-py3-none-any.whl` | 45571 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `481caa481374e813…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/typing_inspection-0.4.5-py3-none-any.whl` | 14874 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `bc210535442b39e1…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/urllib3-2.8.1-py3-none-any.whl` | 137362 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `12e17a1ecf5a4b92…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/uuid_utils-1.3.0-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 331414 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `7f389179c05939d6…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/websockets-17.4-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | 226321 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9ae1429ee9e52b13…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/xxhash-4.1.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | 472238 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `34b86625dc36b544…` |
| `pocket-to-infinity/ultra/tmp/pip-unpack-xbt1s48n/zstandard-0.26.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | 5567724 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `9ee8f2c780ebbb80…` |
| `pocket-to-infinity/ultra/tmp/tmpc9sx4avv/pip-24.0-py3-none-any.whl` | 1756974 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e995a37590643450…` |
| `pocket-to-infinity/ultra/tmp/tmpdaiunk1c/pip-24.0-py3-none-any.whl` | 1756974 | archive/package | <100MiB github-eligible | third-party-rebuildable | no | `e995a37590643450…` |
| `pocket-to-infinity/ultra/tools/access-paths.bin` | 10 | binary | <100MiB github-eligible | candidate | yes | `585ac735967b6ebf…` |
| `podcasts/covers/cover-h3j1c4wj/media-generation-series-0ae7e70e-48d3-4c1c-8e60-0-0bb09c65-5208-4731-8533-19e158ddc40e.webp` | 84870 | image | <100MiB github-eligible | candidate | yes | `6fa2ec12dde38417…` |
| `podcasts/covers/cover-ta0a6hmj/media-generation-series-0ae7e70e-48d3-4c1c-8e60-0-63367425-bc63-44c8-a0c1-211a54e3923b.webp` | 71978 | image | <100MiB github-eligible | candidate | yes | `e9f206355e5f4f80…` |
| `podcasts/your-futures-week-jobs-week-payrolls-eve-2026-12-04/your-futures-week-jobs-week-payrolls-eve-2026-12-04.mp3` | 6662910 | audio | <100MiB github-eligible | candidate | yes | `b0b4d00a973c84cf…` |
| `podcasts/your-futures-week-payrolls-recap-2026-12-04/your-futures-week-payrolls-recap-2026-12-04.mp3` | 6328830 | audio | <100MiB github-eligible | candidate | yes | `23366af013c38e81…` |
| `podcasts/your-futures-week-rebound-give-back-recovery-2026-11-26/cover-_b59fp16/media-generation-your-futures-week-rebound-give-0-511a7f64-2e25-453f-8e22-cd2c33844b14.webp` | 209994 | image | <100MiB github-eligible | candidate | yes | `515183ac47539bd5…` |
| `podcasts/your-futures-week-rebound-give-back-recovery-2026-11-26/your-futures-week-rebound-give-back-recovery-2026-11-26.mp3` | 2233470 | audio | <100MiB github-eligible | candidate | yes | `e2c856b76bb180d3…` |
| `proactivity/1795544052327-652b6c6b3c5b383bc7f238631e55255c/media-generation-add-subtle-thanksgiving-touche-0-c1b7df09-8398-40d3-b500-c60daeb02c4d.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `proactivity/1796177989995-winter/media-generation-add-subtle-winter-touches-soft-0-33b5fac9-237b-41b8-8e33-7a5a43e4ccdf.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `profile-images/user-profile-reference.jpg` | 9449 | image | <100MiB github-eligible | privacy-hold | no | `5e77962b52509286…` |
| `space-versions/fed-week-tracker/v1/preview.png` | 57435 | image | <100MiB github-eligible | candidate | yes | `a37e5aef99c05971…` |
| `space-versions/fed-week-tracker/v1/tree/.space-build-cvm/index.html` | 421916 | large-text/data | <100MiB github-eligible | duplicate-content | no | `f42efbb3a4504f95…` |
| `space-versions/jobs-week-quiz/v1/preview.png` | 115041 | image | <100MiB github-eligible | candidate | yes | `b9021a79e7cfeba2…` |
| `space-versions/jobs-week-tracker/v1/preview.png` | 63553 | image | <100MiB github-eligible | candidate | yes | `68de272361622c44…` |
| `space-versions/jobs-week-tracker/v1/tree/.space-build-cvm/index.html` | 415962 | large-text/data | <100MiB github-eligible | candidate | yes | `b37fbb23a7732ea8…` |
| `space-versions/jobs-week-tracker/v2/preview.png` | 86891 | image | <100MiB github-eligible | candidate | yes | `11e55136788f780b…` |
| `space-versions/jobs-week-tracker/v2/tree/.space-build-cvm/index.html` | 415988 | large-text/data | <100MiB github-eligible | candidate | yes | `fb77a5e24be5237d…` |
| `space-versions/jobs-week-tracker/v3/preview.png` | 86933 | image | <100MiB github-eligible | candidate | yes | `e07d1dab47ccb9c6…` |
| `space-versions/jobs-week-tracker/v3/tree/.space-build-cvm/index.html` | 415988 | large-text/data | <100MiB github-eligible | duplicate-content | no | `fb77a5e24be5237d…` |
| `space-versions/jobs-week-tracker/v4/preview.png` | 86840 | image | <100MiB github-eligible | candidate | yes | `6a5097029f6b66a8…` |
| `space-versions/jobs-week-tracker/v4/tree/.space-build-cvm/index.html` | 418528 | large-text/data | <100MiB github-eligible | candidate | yes | `934edb1398658813…` |
| `space-versions/jobs-week-tracker/v5/preview.png` | 86821 | image | <100MiB github-eligible | candidate | yes | `79dc5deb2c038e97…` |
| `space-versions/jobs-week-tracker/v5/tree/.space-build-cvm/index.html` | 418907 | large-text/data | <100MiB github-eligible | duplicate-content | no | `cc5b17e14b000305…` |
| `space-versions/thanksgiving-card/v1/preview.png` | 979316 | image | <100MiB github-eligible | candidate | yes | `f2a2ce5d80d036dd…` |
| `space-versions/thanksgiving-card/v1/tree/.space-build-cloudflare/deploy-manifest.json` | 1601107 | large-text/data | <100MiB github-eligible | candidate | yes | `37a2edf4e64fec2c…` |
| `space-versions/thanksgiving-card/v1/tree/.space-build-cvm/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v1/tree/.space-build-cvm/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/thanksgiving-card/v1/tree/.space-build/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v1/tree/.space-build/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/thanksgiving-card/v1/tree/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v1/tree/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/thanksgiving-card/v2/preview.png` | 979850 | image | <100MiB github-eligible | candidate | yes | `3b748f1736b6979b…` |
| `space-versions/thanksgiving-card/v2/tree/.space-build-cloudflare/deploy-manifest.json` | 1601119 | large-text/data | <100MiB github-eligible | duplicate-content | no | `c9e2fc7ae71b291f…` |
| `space-versions/thanksgiving-card/v2/tree/.space-build-cvm/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v2/tree/.space-build-cvm/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/thanksgiving-card/v2/tree/.space-build/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v2/tree/.space-build/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/thanksgiving-card/v2/tree/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/thanksgiving-card/v2/tree/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `space-versions/winter-card/v1/preview.png` | 394390 | image | <100MiB github-eligible | candidate | yes | `df4902f07fbd875d…` |
| `space-versions/winter-card/v1/tree/.space-build-cloudflare/deploy-manifest.json` | 1478878 | large-text/data | <100MiB github-eligible | duplicate-content | no | `53961b48df909760…` |
| `space-versions/winter-card/v1/tree/.space-build-cvm/assets/original.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/winter-card/v1/tree/.space-build-cvm/assets/winter.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `space-versions/winter-card/v1/tree/.space-build/assets/original.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/winter-card/v1/tree/.space-build/assets/winter.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `space-versions/winter-card/v1/tree/assets/original.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `space-versions/winter-card/v1/tree/assets/winter.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `space_data/fed-week-tracker/.previews/1796491201228-07b35fc75a244c94b8a5065fa279cfe5/space-preview-card-og_1200x630.jpg` | 55470 | image | <100MiB github-eligible | candidate | yes | `5a0fc6cf8570955c…` |
| `space_data/fed-week-tracker/.previews/1796491201228-07b35fc75a244c94b8a5065fa279cfe5/space-preview-card_640x400.webp` | 6962 | image | <100MiB github-eligible | candidate | yes | `1121554c71cfd374…` |
| `space_data/fed-week-tracker/.previews/1796491201228-07b35fc75a244c94b8a5065fa279cfe5/space-source.png` | 57435 | image | <100MiB github-eligible | duplicate-content | no | `a37e5aef99c05971…` |
| `space_data/fed-week-tracker/.previews/1796491201228-07b35fc75a244c94b8a5065fa279cfe5/space-thumbnail_360x360.webp` | 5504 | image | <100MiB github-eligible | candidate | yes | `ce3c468854523cac…` |
| `space_data/jobs-week-quiz/.previews/1796520047964-92b06f4496e34966af20533dd90b8620/space-preview-card-og_1200x630.jpg` | 43367 | image | <100MiB github-eligible | candidate | yes | `2a266391d4262307…` |
| `space_data/jobs-week-quiz/.previews/1796520047964-92b06f4496e34966af20533dd90b8620/space-preview-card_640x400.webp` | 5874 | image | <100MiB github-eligible | candidate | yes | `9448084600d1b71c…` |
| `space_data/jobs-week-quiz/.previews/1796520047964-92b06f4496e34966af20533dd90b8620/space-source.png` | 115041 | image | <100MiB github-eligible | duplicate-content | no | `b9021a79e7cfeba2…` |
| `space_data/jobs-week-quiz/.previews/1796520047964-92b06f4496e34966af20533dd90b8620/space-thumbnail_360x360.webp` | 4538 | image | <100MiB github-eligible | candidate | yes | `25e3ce0b66866e15…` |
| `space_data/jobs-week-tracker/.previews/1796062858311-154f9bfe16ce4d70bc37c28d6f41d49f/screenshot-full.png` | 63553 | image | <100MiB github-eligible | duplicate-content | no | `68de272361622c44…` |
| `space_data/jobs-week-tracker/.previews/1796062858311-154f9bfe16ce4d70bc37c28d6f41d49f/space-preview-card-og_1200x630.jpg` | 64984 | image | <100MiB github-eligible | candidate | yes | `0ff4e42adc4ae90a…` |
| `space_data/jobs-week-tracker/.previews/1796062858311-154f9bfe16ce4d70bc37c28d6f41d49f/space-preview-card_640x400.webp` | 8308 | image | <100MiB github-eligible | candidate | yes | `d8d25824493fc049…` |
| `space_data/jobs-week-tracker/.previews/1796062858311-154f9bfe16ce4d70bc37c28d6f41d49f/space-source.png` | 63553 | image | <100MiB github-eligible | duplicate-content | no | `68de272361622c44…` |
| `space_data/jobs-week-tracker/.previews/1796062858311-154f9bfe16ce4d70bc37c28d6f41d49f/space-thumbnail_360x360.webp` | 6996 | image | <100MiB github-eligible | candidate | yes | `aeaf7f225a3c4b16…` |
| `space_data/jobs-week-tracker/.previews/1796149108096-725ad27d9f16413d9cac27fc09fa3461/screenshot-full.png` | 86891 | image | <100MiB github-eligible | duplicate-content | no | `11e55136788f780b…` |
| `space_data/jobs-week-tracker/.previews/1796149108096-725ad27d9f16413d9cac27fc09fa3461/space-preview-card-og_1200x630.jpg` | 86479 | image | <100MiB github-eligible | candidate | yes | `14c1a34d7e934eb5…` |
| `space_data/jobs-week-tracker/.previews/1796149108096-725ad27d9f16413d9cac27fc09fa3461/space-preview-card_640x400.webp` | 11286 | image | <100MiB github-eligible | candidate | yes | `4a6df7f635d524fa…` |
| `space_data/jobs-week-tracker/.previews/1796149108096-725ad27d9f16413d9cac27fc09fa3461/space-source.png` | 86891 | image | <100MiB github-eligible | duplicate-content | no | `11e55136788f780b…` |
| `space_data/jobs-week-tracker/.previews/1796149108096-725ad27d9f16413d9cac27fc09fa3461/space-thumbnail_360x360.webp` | 9660 | image | <100MiB github-eligible | candidate | yes | `203234de23ada7ac…` |
| `space_data/jobs-week-tracker/.previews/1796235366701-762433b123e94835b5cef1d3f55b5a49/screenshot-full.png` | 86933 | image | <100MiB github-eligible | duplicate-content | no | `e07d1dab47ccb9c6…` |
| `space_data/jobs-week-tracker/.previews/1796235366701-762433b123e94835b5cef1d3f55b5a49/space-preview-card-og_1200x630.jpg` | 86871 | image | <100MiB github-eligible | candidate | yes | `49f40f617e6ec713…` |
| `space_data/jobs-week-tracker/.previews/1796235366701-762433b123e94835b5cef1d3f55b5a49/space-preview-card_640x400.webp` | 11278 | image | <100MiB github-eligible | candidate | yes | `8dac360f11e8f57a…` |
| `space_data/jobs-week-tracker/.previews/1796235366701-762433b123e94835b5cef1d3f55b5a49/space-source.png` | 86933 | image | <100MiB github-eligible | duplicate-content | no | `e07d1dab47ccb9c6…` |
| `space_data/jobs-week-tracker/.previews/1796235366701-762433b123e94835b5cef1d3f55b5a49/space-thumbnail_360x360.webp` | 9742 | image | <100MiB github-eligible | candidate | yes | `3418b36799893054…` |
| `space_data/jobs-week-tracker/.previews/1796318185789-a2c2eec4d0fb40bf982d200abbc54763/screenshot-full.png` | 86840 | image | <100MiB github-eligible | duplicate-content | no | `6a5097029f6b66a8…` |
| `space_data/jobs-week-tracker/.previews/1796318185789-a2c2eec4d0fb40bf982d200abbc54763/space-preview-card-og_1200x630.jpg` | 87302 | image | <100MiB github-eligible | candidate | yes | `ea19a6a18c845a2c…` |
| `space_data/jobs-week-tracker/.previews/1796318185789-a2c2eec4d0fb40bf982d200abbc54763/space-preview-card_640x400.webp` | 11294 | image | <100MiB github-eligible | candidate | yes | `057831438a179e6c…` |
| `space_data/jobs-week-tracker/.previews/1796318185789-a2c2eec4d0fb40bf982d200abbc54763/space-source.png` | 86840 | image | <100MiB github-eligible | duplicate-content | no | `6a5097029f6b66a8…` |
| `space_data/jobs-week-tracker/.previews/1796318185789-a2c2eec4d0fb40bf982d200abbc54763/space-thumbnail_360x360.webp` | 9742 | image | <100MiB github-eligible | candidate | yes | `705d272a3106f71a…` |
| `space_data/jobs-week-tracker/.previews/1796394987431-04b213e72b4b44ed82828813d5014fa7/screenshot-full.png` | 86821 | image | <100MiB github-eligible | duplicate-content | no | `79dc5deb2c038e97…` |
| `space_data/jobs-week-tracker/.previews/1796394987431-04b213e72b4b44ed82828813d5014fa7/space-preview-card-og_1200x630.jpg` | 87576 | image | <100MiB github-eligible | candidate | yes | `743f5bee2de76bc5…` |
| `space_data/jobs-week-tracker/.previews/1796394987431-04b213e72b4b44ed82828813d5014fa7/space-preview-card_640x400.webp` | 11300 | image | <100MiB github-eligible | candidate | yes | `d9782ac822f6d38b…` |
| `space_data/jobs-week-tracker/.previews/1796394987431-04b213e72b4b44ed82828813d5014fa7/space-source.png` | 86821 | image | <100MiB github-eligible | duplicate-content | no | `79dc5deb2c038e97…` |
| `space_data/jobs-week-tracker/.previews/1796394987431-04b213e72b4b44ed82828813d5014fa7/space-thumbnail_360x360.webp` | 9694 | image | <100MiB github-eligible | candidate | yes | `d555b0ae6ce29a58…` |
| `space_data/thanksgiving-card/.previews/1795630820609-86ca31395272411c973f9c26b008cb3c/space-preview-card-og_1200x630.jpg` | 183446 | image | <100MiB github-eligible | candidate | yes | `97f7889c68305f4e…` |
| `space_data/thanksgiving-card/.previews/1795630820609-86ca31395272411c973f9c26b008cb3c/space-preview-card_640x400.webp` | 42936 | image | <100MiB github-eligible | candidate | yes | `60f08f600ca93e5c…` |
| `space_data/thanksgiving-card/.previews/1795630820609-86ca31395272411c973f9c26b008cb3c/space-source.png` | 979316 | image | <100MiB github-eligible | duplicate-content | no | `f2a2ce5d80d036dd…` |
| `space_data/thanksgiving-card/.previews/1795630820609-86ca31395272411c973f9c26b008cb3c/space-thumbnail_360x360.webp` | 33466 | image | <100MiB github-eligible | candidate | yes | `fa481ccc11feb41d…` |
| `space_data/thanksgiving-card/.previews/1795630913269-76016daa049d4d418482e91bd567a628/space-preview-card-og_1200x630.jpg` | 183526 | image | <100MiB github-eligible | candidate | yes | `d0d9d3ae9bb7f1a2…` |
| `space_data/thanksgiving-card/.previews/1795630913269-76016daa049d4d418482e91bd567a628/space-preview-card_640x400.webp` | 42958 | image | <100MiB github-eligible | candidate | yes | `0288dd58d5c62a64…` |
| `space_data/thanksgiving-card/.previews/1795630913269-76016daa049d4d418482e91bd567a628/space-source.png` | 979850 | image | <100MiB github-eligible | duplicate-content | no | `3b748f1736b6979b…` |
| `space_data/thanksgiving-card/.previews/1795630913269-76016daa049d4d418482e91bd567a628/space-thumbnail_360x360.webp` | 33474 | image | <100MiB github-eligible | candidate | yes | `da20fb70c82b364f…` |
| `space_data/winter-card/.previews/1796566803099-33b160f06930421a80bd23d3fe100648/space-preview-card-og_1200x630.jpg` | 131371 | image | <100MiB github-eligible | candidate | yes | `9f5c94a96da9be11…` |
| `space_data/winter-card/.previews/1796566803099-33b160f06930421a80bd23d3fe100648/space-preview-card_640x400.webp` | 22900 | image | <100MiB github-eligible | candidate | yes | `94817afc41387151…` |
| `space_data/winter-card/.previews/1796566803099-33b160f06930421a80bd23d3fe100648/space-source.png` | 394390 | image | <100MiB github-eligible | duplicate-content | no | `df4902f07fbd875d…` |
| `space_data/winter-card/.previews/1796566803099-33b160f06930421a80bd23d3fe100648/space-thumbnail_360x360.webp` | 18050 | image | <100MiB github-eligible | candidate | yes | `15e5b5b2bbf3e919…` |
| `ts-spaces/fed-week-tracker/.space-build-cvm/index.html` | 421916 | large-text/data | <100MiB github-eligible | duplicate-content | no | `f42efbb3a4504f95…` |
| `ts-spaces/fed-week-tracker/app.db` | 4096 | database | <100MiB github-eligible | candidate | yes | `e3ba06536f7dbba3…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/act-001.png` | 45078 | image | <100MiB github-eligible | candidate | yes | `bdd77f9cefeb065f…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/act-002.png` | 47854 | image | <100MiB github-eligible | candidate | yes | `79d03166c9ef886c…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/act-003.png` | 49201 | image | <100MiB github-eligible | candidate | yes | `cbc6f8d72b6082dc…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/observe-001.png` | 45078 | image | <100MiB github-eligible | duplicate-content | no | `bdd77f9cefeb065f…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/observe-002.png` | 47854 | image | <100MiB github-eligible | duplicate-content | no | `79d03166c9ef886c…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/observe-003.png` | 49201 | image | <100MiB github-eligible | duplicate-content | no | `cbc6f8d72b6082dc…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/observe-004.png` | 48425 | image | <100MiB github-eligible | candidate | yes | `2c78dee5a07766a1…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/screenshot-full.png` | 57435 | image | <100MiB github-eligible | duplicate-content | no | `a37e5aef99c05971…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/screenshot-mobile.png` | 167639 | image | <100MiB github-eligible | candidate | yes | `80d1bdad377e3762…` |
| `ts-spaces/fed-week-tracker/audits/2026-12-05T17-18-48Z-116535874/screenshot.png` | 57435 | image | <100MiB github-eligible | duplicate-content | no | `a37e5aef99c05971…` |
| `ts-spaces/fed-week-tracker/client/dist-cvm/index.html` | 421916 | large-text/data | <100MiB github-eligible | candidate | yes | `f42efbb3a4504f95…` |
| `ts-spaces/fed-week-tracker/icon.webp` | 36796 | image | <100MiB github-eligible | candidate | yes | `fb9c14f6eae6814a…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-001.png` | 80841 | image | <100MiB github-eligible | candidate | yes | `081babddd5bdf7a0…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-002.png` | 71772 | image | <100MiB github-eligible | candidate | yes | `1773630c27612290…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-003.png` | 87860 | image | <100MiB github-eligible | candidate | yes | `6312220128013714…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-004.png` | 70397 | image | <100MiB github-eligible | candidate | yes | `3c8a67cd6193c3a8…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-005.png` | 83235 | image | <100MiB github-eligible | candidate | yes | `119c513f2bffc09c…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-006.png` | 67407 | image | <100MiB github-eligible | candidate | yes | `3541d46946142fe5…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-007.png` | 83728 | image | <100MiB github-eligible | candidate | yes | `30c658428e607eb4…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-008.png` | 68250 | image | <100MiB github-eligible | candidate | yes | `01952f64e942f4ea…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-009.png` | 84325 | image | <100MiB github-eligible | candidate | yes | `7a3542a720cbc80b…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-010.png` | 94020 | image | <100MiB github-eligible | candidate | yes | `92e27a117ebc4fb4…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/act-011.png` | 67464 | image | <100MiB github-eligible | candidate | yes | `b95d111ad41bbe81…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/observe-001.png` | 81307 | image | <100MiB github-eligible | candidate | yes | `f1c751b34fbfed7e…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/observe-002.png` | 98125 | image | <100MiB github-eligible | candidate | yes | `2c473a245fa76fe9…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/observe-003.png` | 67464 | image | <100MiB github-eligible | duplicate-content | no | `b95d111ad41bbe81…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/screenshot-full.png` | 115041 | image | <100MiB github-eligible | duplicate-content | no | `b9021a79e7cfeba2…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/screenshot-mobile.png` | 294680 | image | <100MiB github-eligible | candidate | yes | `7f5f327018b1ccd3…` |
| `ts-spaces/jobs-week-quiz/audits/2026-12-06T01-20-02Z-619167291/screenshot.png` | 115041 | image | <100MiB github-eligible | duplicate-content | no | `b9021a79e7cfeba2…` |
| `ts-spaces/jobs-week-quiz/icon.webp` | 27926 | image | <100MiB github-eligible | candidate | yes | `08ac9e5a9b30f998…` |
| `ts-spaces/jobs-week-tracker/.space-build-cvm/index.html` | 418907 | large-text/data | <100MiB github-eligible | duplicate-content | no | `cc5b17e14b000305…` |
| `ts-spaces/jobs-week-tracker/app.db` | 24576 | database | <100MiB github-eligible | candidate | yes | `883ea73462b102bf…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/act-001.png` | 50436 | image | <100MiB github-eligible | candidate | yes | `cd84454561037ccf…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/act-002.png` | 53085 | image | <100MiB github-eligible | candidate | yes | `92f943cbd860a346…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/act-003.png` | 52399 | image | <100MiB github-eligible | candidate | yes | `aaa625266829e6b2…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/observe-001.png` | 50428 | image | <100MiB github-eligible | candidate | yes | `a61b072e49a69db5…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/observe-002.png` | 50428 | image | <100MiB github-eligible | duplicate-content | no | `a61b072e49a69db5…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/observe-003.png` | 53085 | image | <100MiB github-eligible | duplicate-content | no | `92f943cbd860a346…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/observe-004.png` | 52399 | image | <100MiB github-eligible | duplicate-content | no | `aaa625266829e6b2…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/screenshot-full.png` | 63553 | image | <100MiB github-eligible | duplicate-content | no | `68de272361622c44…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/screenshot-mobile.png` | 187809 | image | <100MiB github-eligible | candidate | yes | `acef5f571d20dec6…` |
| `ts-spaces/jobs-week-tracker/audits/2026-11-30T18-19-51Z-308702622/screenshot.png` | 63553 | image | <100MiB github-eligible | duplicate-content | no | `68de272361622c44…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-01T18-18-09Z-541532256/screenshot-full.png` | 86891 | image | <100MiB github-eligible | duplicate-content | no | `11e55136788f780b…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-01T18-18-09Z-541532256/screenshot-mobile.png` | 252338 | image | <100MiB github-eligible | candidate | yes | `f54ab4ebdca5136c…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-01T18-18-09Z-541532256/screenshot.png` | 86891 | image | <100MiB github-eligible | duplicate-content | no | `11e55136788f780b…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-02T18-15-54Z-524909799/screenshot-full.png` | 86933 | image | <100MiB github-eligible | duplicate-content | no | `e07d1dab47ccb9c6…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-02T18-15-54Z-524909799/screenshot-mobile.png` | 252608 | image | <100MiB github-eligible | candidate | yes | `68720f88f196e3ab…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-02T18-15-54Z-524909799/screenshot.png` | 86933 | image | <100MiB github-eligible | duplicate-content | no | `e07d1dab47ccb9c6…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-03T17-16-01Z-622071015/screenshot-full.png` | 86840 | image | <100MiB github-eligible | duplicate-content | no | `6a5097029f6b66a8…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-03T17-16-01Z-622071015/screenshot-mobile.png` | 252274 | image | <100MiB github-eligible | candidate | yes | `a32002e65272d0e6…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-03T17-16-01Z-622071015/screenshot.png` | 86840 | image | <100MiB github-eligible | duplicate-content | no | `6a5097029f6b66a8…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-04T14-36-09Z-338978139/screenshot-full.png` | 86821 | image | <100MiB github-eligible | duplicate-content | no | `79dc5deb2c038e97…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-04T14-36-09Z-338978139/screenshot-mobile.png` | 251554 | image | <100MiB github-eligible | candidate | yes | `0fcfc9885f0431cf…` |
| `ts-spaces/jobs-week-tracker/audits/2026-12-04T14-36-09Z-338978139/screenshot.png` | 86821 | image | <100MiB github-eligible | duplicate-content | no | `79dc5deb2c038e97…` |
| `ts-spaces/jobs-week-tracker/client/dist-cvm/index.html` | 418907 | large-text/data | <100MiB github-eligible | candidate | yes | `cc5b17e14b000305…` |
| `ts-spaces/jobs-week-tracker/icon.webp` | 31088 | image | <100MiB github-eligible | candidate | yes | `0fd1db13de818ab4…` |
| `ts-spaces/thanksgiving-card/.space-build-cloudflare/deploy-manifest.json` | 1601119 | large-text/data | <100MiB github-eligible | candidate | yes | `c9e2fc7ae71b291f…` |
| `ts-spaces/thanksgiving-card/.space-build-cvm/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `ts-spaces/thanksgiving-card/.space-build-cvm/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `ts-spaces/thanksgiving-card/.space-build/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `ts-spaces/thanksgiving-card/.space-build/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | duplicate-content | no | `83d9450655b0978c…` |
| `ts-spaces/thanksgiving-card/assets/family-kawaii.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `ts-spaces/thanksgiving-card/assets/family-thanksgiving.webp` | 635604 | image | <100MiB github-eligible | candidate | yes | `83d9450655b0978c…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-17-59Z-569891948/screenshot-full.png` | 1099092 | image | <100MiB github-eligible | candidate | yes | `53c4aab3cfab2476…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-17-59Z-569891948/screenshot-mobile.png` | 2246602 | image | <100MiB github-eligible | candidate | yes | `5119227331a2e042…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-17-59Z-569891948/screenshot.png` | 978317 | image | <100MiB github-eligible | candidate | yes | `d2c176feefa2fe74…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/act-001.png` | 83795 | image | <100MiB github-eligible | candidate | yes | `70e96fe9b12b090c…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/act-002.png` | 952200 | image | <100MiB github-eligible | candidate | yes | `51d777b1ee925e35…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/act-003.png` | 953614 | image | <100MiB github-eligible | candidate | yes | `c2d3e6f6ea1d5dc3…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/act-004.png` | 264311 | image | <100MiB github-eligible | candidate | yes | `bb2a8e29453cdba3…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/act-005.png` | 265881 | image | <100MiB github-eligible | candidate | yes | `d8c0a2143a59ae14…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/observe-001.png` | 346835 | image | <100MiB github-eligible | candidate | yes | `fffb9042fc3a4212…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/observe-002.png` | 976883 | image | <100MiB github-eligible | candidate | yes | `b78c045aaf337790…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/observe-003.png` | 952463 | image | <100MiB github-eligible | candidate | yes | `ec9375351dd373fb…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/observe-004.png` | 952917 | image | <100MiB github-eligible | candidate | yes | `2ce2f3ae6ac7dcf8…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/observe-005.png` | 265796 | image | <100MiB github-eligible | candidate | yes | `7bdb45d315bd360e…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/screenshot-full.png` | 1100285 | image | <100MiB github-eligible | candidate | yes | `760ac52c81d96a63…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/screenshot-mobile.png` | 2240056 | image | <100MiB github-eligible | candidate | yes | `17b0269a04d8349b…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-18-49Z-314528886/screenshot.png` | 979316 | image | <100MiB github-eligible | duplicate-content | no | `f2a2ce5d80d036dd…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-21-39Z-725814321/screenshot-full.png` | 1097278 | image | <100MiB github-eligible | candidate | yes | `9ceca20fa413c8fd…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-21-39Z-725814321/screenshot-mobile.png` | 2228688 | image | <100MiB github-eligible | candidate | yes | `f6cbe2502b871d1c…` |
| `ts-spaces/thanksgiving-card/audits/2026-11-25T18-21-39Z-725814321/screenshot.png` | 979850 | image | <100MiB github-eligible | duplicate-content | no | `3b748f1736b6979b…` |
| `ts-spaces/thanksgiving-card/icon.webp` | 41620 | image | <100MiB github-eligible | candidate | yes | `af912355a9043349…` |
| `ts-spaces/winter-card/.space-build-cloudflare/deploy-manifest.json` | 1478878 | large-text/data | <100MiB github-eligible | candidate | yes | `53961b48df909760…` |
| `ts-spaces/winter-card/.space-build-cvm/assets/original.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `ts-spaces/winter-card/.space-build-cvm/assets/winter.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `ts-spaces/winter-card/.space-build/assets/original.webp` | 497744 | image | <100MiB github-eligible | duplicate-content | no | `37e8512dea87edc8…` |
| `ts-spaces/winter-card/.space-build/assets/winter.webp` | 556518 | image | <100MiB github-eligible | duplicate-content | no | `d67162c5fd558de3…` |
| `ts-spaces/winter-card/assets/original.webp` | 497744 | image | <100MiB github-eligible | candidate | yes | `37e8512dea87edc8…` |
| `ts-spaces/winter-card/assets/winter.webp` | 556518 | image | <100MiB github-eligible | candidate | yes | `d67162c5fd558de3…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-001.png` | 237383 | image | <100MiB github-eligible | candidate | yes | `144644fd54e4ef9b…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-002.png` | 84243 | image | <100MiB github-eligible | candidate | yes | `9ed1466dfcbc5ab0…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-003.png` | 79221 | image | <100MiB github-eligible | candidate | yes | `f81d2ffecd75ba02…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-004.png` | 78876 | image | <100MiB github-eligible | candidate | yes | `bba6dce227326b91…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-005.png` | 55931 | image | <100MiB github-eligible | candidate | yes | `501ff11685434b34…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/act-006.png` | 51758 | image | <100MiB github-eligible | candidate | yes | `6a50cb27a612caf9…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/observe-001.png` | 78998 | image | <100MiB github-eligible | candidate | yes | `7d89ed2f9d5b9b2b…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/observe-002.png` | 56025 | image | <100MiB github-eligible | candidate | yes | `eb1cff8b173d3773…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/observe-003.png` | 54634 | image | <100MiB github-eligible | candidate | yes | `5c66a084bf2c4a1a…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/screenshot-full.png` | 394016 | image | <100MiB github-eligible | candidate | yes | `611e9129a3e4206d…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/screenshot-mobile.png` | 1529447 | image | <100MiB github-eligible | candidate | yes | `4357a5f71cd2c75e…` |
| `ts-spaces/winter-card/audits/2026-12-06T14-19-15Z-016894392/screenshot.png` | 394390 | image | <100MiB github-eligible | duplicate-content | no | `df4902f07fbd875d…` |
| `ts-spaces/winter-card/icon.webp` | 29500 | image | <100MiB github-eligible | candidate | yes | `8ac50ee99d9af551…` |
| `user/files/0BE42651-F74F-4827-82DB-3C6BE58200FF-photo-7CCC2AE2-F87C-4C5E-A6A5-637405719236.jpg` | 292779 | image | <100MiB github-eligible | privacy-hold | no | `e807283b2aeecf41…` |
| `user/files/4059B088-4EBE-475E-8E6E-8362D35CD488-photo-A0DF0FE0-CDF3-43BD-A75C-1E202E1411C3.jpg` | 323419 | image | <100MiB github-eligible | privacy-hold | no | `777a1d5960ea5991…` |
| `user/files/6074E8F8-3D26-4955-83D0-84C3BA705D32-photo-E5A19FFF-A6FF-483E-9B8D-FB9B58F571F6.jpg` | 636558 | image | <100MiB github-eligible | privacy-hold | no | `57dd1c718b22a7ee…` |
| `user/files/96E9B178-DF4A-446A-8153-F6B8F2235FC1-photo-B5702254-B740-4357-A43E-671863825A54.jpg` | 458779 | image | <100MiB github-eligible | privacy-hold | no | `5cc5a4cad68bfd78…` |
| `user/files/A6BBEA64-CA08-4FE7-920A-F69DCB320978-photo-5962B986-25AC-49BD-BFB6-871B9A983F59.jpg` | 427947 | image | <100MiB github-eligible | privacy-hold | no | `b9096647bc406a87…` |
| `user/files/CF8A2964-B23E-4784-B554-0A1419CFF0DD-photo-60E92DC9-26E7-455A-81E4-8C282D69EF75.jpg` | 366346 | image | <100MiB github-eligible | privacy-hold | no | `bc271b7e7b4b3c18…` |
| `user/files/a1aa9cb1-1218-4b29-935b-0f4bc6efb7cc/Photo.jpg` | 229162 | image | <100MiB github-eligible | privacy-hold | no | `90604fd4d1d061dc…` |

Full sha256 + mime + reason per file: `INVENTORY.json`. Venv rebuild: `venv-rebuild-manifest.md/json`.
