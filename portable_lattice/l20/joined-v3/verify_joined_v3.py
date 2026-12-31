"""Fixed joined-v3 replay from reviewed L20, L20-B and 19 third-cycle archives."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

L20_SHA="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
L20_B_SHA="619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c"
MAIN_READBACK_SHA="6b84b2b6eef606f51477be8908e29e6e8dcd23e20118b8428d479f9d579768a6"
MAIN_PIN="a95d82db1019157b0c17f49c13caba6b03be8b21"
PR150_HEAD="a1bb517f02ef7766727a8298de5f7a2359766dc6"
MAX_ZIP=2*1024*1024
MAX_MEMBER=1024*1024
MAX_EXPANDED=4*1024*1024
MAX_MEMBERS=400

PACKS = {'E02': {'bytes': 30114,
         'file': 'archives/Pocket-Lattice-E02-source.zip',
         'head': '43f945535dd97e478bd4f4fbadc0cf170d3c1d1a',
         'pr': 162,
         'sha256': '8bb62715d75ef2327ab2d6149545036e426fac139d4a2765a96cf6a5e873006f'},
 'E03': {'bytes': 22092,
         'file': 'archives/Pocket-Lattice-E03-source.zip',
         'head': 'b4dd1f062a4e57436f85ee564382e6db9fef75e1',
         'pr': 167,
         'sha256': '009260b5b3bc06aa3375edf675f69fa7da97f88d7660ccce891b92ab1fc7896a'},
 'E04': {'bytes': 43612,
         'file': 'archives/Pocket-Lattice-E04-source.zip',
         'head': 'd2c876c5f19bb18c39bbe95386833780bca481a8',
         'pr': 168,
         'sha256': '15c35e98138ef5f42c8cf2f3011f974e0e25cda3e8e46c6f1b76ee7e59e9283e'},
 'E05': {'bytes': 60218,
         'file': 'archives/Pocket-Lattice-E05-source.zip',
         'head': 'd1fb3f82bcbd8554fff9dd264c873ae92e3f2860',
         'pr': 175,
         'sha256': '9434ff17627d147445f5641fcda49ac01eb76ef753d943e37607c5e0620fc062'},
 'E06': {'bytes': 19400,
         'file': 'archives/Pocket-Lattice-E06-source.zip',
         'head': '4c52ab479d9c1048838ad2e3d3ce79b80e29aa59',
         'pr': 181,
         'sha256': 'f7a3865e9fc71b4b0346362d46c8727c55e8954735fd76b35d9d78ab3a8a49d0'},
 'L15-B': {'bytes': 50897,
           'file': 'archives/Pocket-Lattice-L15-B-parity-source.zip',
           'head': '467df46168762d2f7ef99bdb37aae0bcafea928a',
           'pr': 147,
           'sha256': '54bb1c567ea1f241d5b9755b532cbcb297596ed814fea7f363c13b6caf3b0040'}}

THIRD_PINS = {'L01-B': {'bytes': 37283,
           'cli': 2,
           'file': 'Pocket-Lattice-L01-B-source.zip',
           'head': '3ef5a8c02434e301408dc170a199c031151f17fc',
           'methods': 6,
           'pr': 72,
           'sha256': '800b875678e558428b19a8bc2a151dd295e9cec50b51546cfaab568fa15e1404'},
 'L02-B': {'bytes': 11677,
           'cli': 1,
           'file': 'Pocket-Lattice-L02-B-source.zip',
           'head': 'ace6e820288b0a6e919a92d52d0d713704f94647',
           'methods': 11,
           'pr': 85,
           'sha256': 'd2d3591286c5720f743449510ed7a81e5c58d08d0fb08323f1e692e41c6144b0'},
 'L03-B': {'bytes': 24557,
           'cli': 1,
           'file': 'Pocket-Lattice-L03-B-source.zip',
           'head': '8aaba8c53e03369b4e5adbf7739ea93ba9c89b2a',
           'methods': 9,
           'pr': 109,
           'sha256': '23f798d9d4c75348374682d6f3a038dde12ffbe8c0d32bdd5ac64bace92a5caa'},
 'L04-B': {'bytes': 16979,
           'cli': 1,
           'file': 'Pocket-Lattice-L04-B-timeline-source.zip',
           'head': '6c6670cc1190436268aa44fca58f18f94ac32cf5',
           'methods': 16,
           'pr': 84,
           'sha256': '5cfa794822ba95282636ccf2f0b832837ce2ab56996ddd130accb12d23f87111'},
 'L05-B': {'bytes': 12050,
           'cli': 1,
           'file': 'Pocket-Lattice-L05-B-source.zip',
           'head': '14ba6a6cac3421f73f86ae65a057fd580df69b1a',
           'methods': 11,
           'pr': 111,
           'sha256': '4e03653601c2ffc96c9617340534f9d95292b013e2ff162136c319289345540e'},
 'L06-B': {'bytes': 33737,
           'cli': 1,
           'file': 'Pocket-Lattice-L06-B-source.zip',
           'head': '2d5e546be6de9085213754c487b837429de55f76',
           'methods': 6,
           'pr': 124,
           'sha256': '52178d3859496c2b73000e54953ae996f5ca7b20bfdab962f167a5ac4143fd08'},
 'L07-B': {'bytes': 23422,
           'cli': 1,
           'file': 'Pocket-Lattice-L07-B-source.zip',
           'head': 'fb95d31feb5728915485d4c110a335bae2a2c64e',
           'methods': 10,
           'pr': 123,
           'sha256': 'ded7cd2963c32e4d8c6e2c13a9b8a68831ff764fd96bb0e56573ffccb319463c'},
 'L08-B': {'bytes': 16633,
           'cli': 1,
           'file': 'Pocket-Lattice-L08-B-compose-source.zip',
           'head': '7696e96502d74af044141b00bf8b0e1b5f140a71',
           'methods': 15,
           'pr': 122,
           'sha256': '33e246a389b767fccae23117078b7457119cfcde2f63786bf193a33b5a9fe7c1'},
 'L09-B': {'bytes': 11800,
           'cli': 1,
           'file': 'Pocket-Lattice-L09-B-source.zip',
           'head': '9824a025126794fa109e490899413d8432088bf9',
           'methods': 11,
           'pr': 125,
           'sha256': 'a8d575da1f8449d69ce5058d356ef1dc17929af3cfb8f996abb89d5985468763'},
 'L10-B': {'bytes': 33584,
           'cli': 1,
           'file': 'Pocket-Lattice-L10-B-source.zip',
           'head': '8348d73d48c897b737c5a202ac2cb0ea97ba2cd7',
           'methods': 5,
           'pr': 138,
           'sha256': '82925a0adf569ea80460c4447758191b821d3709a14f102f18a8685f0c15dd43'},
 'L11-B': {'bytes': 29753,
           'cli': 1,
           'file': 'Pocket-Lattice-L11-B-source.zip',
           'head': '6c22ff23d63590588cd814f65f933d15a226498f',
           'methods': 9,
           'pr': 137,
           'sha256': '6495a34a32b1977756a420a435c12c1bf50a33b0849df0a3d69cabcedf4b8127'},
 'L12-B': {'bytes': 16583,
           'cli': 1,
           'file': 'Pocket-Lattice-L12-B-balanced-source.zip',
           'head': '9b149743f23c4f3b5a78b646783e7e6950af853c',
           'methods': 16,
           'pr': 139,
           'sha256': '4cc5554a30f85fa0959f0e0f3e570ff7a22892635e223fd2aff8ba26424aa20e'},
 'L13-B': {'bytes': 40968,
           'cli': 1,
           'file': 'Pocket-Lattice-L13-B-source.zip',
           'head': 'bb7d2d7b208b0ecdc0d40858b077682f2e902456',
           'methods': 6,
           'pr': 136,
           'sha256': '0dbac2b6d5c6604b3efd85c03db03b2b33eb90b7231285332d0b64e90aecaaca'},
 'L14-B': {'bytes': 13157,
           'cli': 2,
           'file': 'Pocket-Lattice-L14-B-source.zip',
           'head': 'e5588e07c2838c4b045576570edfe668764bc54b',
           'methods': 12,
           'pr': 141,
           'sha256': '716368a53990583f673f36ec09559d227eb21a9c42b3acf1c8b22e8bbe2c4e58'},
 'L15-C': {'bytes': 17095,
           'cli': 1,
           'file': 'Pocket-Lattice-L15-C-wildcard-source.zip',
           'head': 'ccdb5406ccb59adf057a08ba66aa5d405e586bcd',
           'methods': 16,
           'pr': 147,
           'sha256': '93b3e09ee5b729de0710ab086d92699c14edbbb52eb536bbbf54d4059da67a79'},
 'L16-B': {'bytes': 26394,
           'cli': 2,
           'file': 'Pocket-Lattice-L16-B-source.zip',
           'head': '2a03a5022dfba3959ee613695c8603dc44f912aa',
           'methods': 9,
           'pr': 83,
           'sha256': '641ed491d31c9732aba2be189658993a7fe0ea6de4c99e7df61059b4543dd648'},
 'L17-B': {'bytes': 36325,
           'cli': 1,
           'file': 'Pocket-Lattice-L17-B-source.zip',
           'head': '378fc74e173993bc54c6d17351f5d4e5d4f8d065',
           'methods': 6,
           'pr': 146,
           'sha256': 'ca1cb31aebce0d9f640db42515d86f45067857990f5a98e60a24225b0b7c8218'},
 'L18-B': {'bytes': 12083,
           'cli': 1,
           'file': 'Pocket-Lattice-L18-B-source.zip',
           'head': '275c992cd6a5068fb48bbdfd4b46c2693712e07e',
           'methods': 12,
           'pr': 148,
           'sha256': '2469bc3c1e9847bd3b803e6fe32f8edb317cb98b6168e899de456b10bd81691d'},
 'L19-B': {'bytes': 78541,
           'cli': 1,
           'file': 'Pocket-Lattice-L19-B-source.zip',
           'head': 'e130e65125ef5354dd0a926957f8e89e8e8628b4',
           'methods': 7,
           'pr': 145,
           'sha256': 'f9715c05a8c93e7af5f0ad92446873260334f30de66872bf5e0b1e109bb15c75'}}

FOURTH_PINS = {'E07': {'bytes': 57618,
         'cli': 2,
         'file': 'Pocket-Lattice-E07-source.zip',
         'head': '733a45a05a885d1222b99a6842fd43c714a25e53',
         'methods': 6,
         'pr': 85,
         'sha256': '501bea577d5f328d9508d84b57405f45f0786749cca52f9678786af790b6e4e9'},
 'E08': {'bytes': 59446,
         'cli': 1,
         'file': 'Pocket-Lattice-E08-source.zip',
         'head': 'c1c487785a592263f8f808b504c08f6081664365',
         'methods': 10,
         'pr': 111,
         'sha256': '7838033ebd83d405f6ce3db2a26b42d01b14b4841c916e15560d862935e765e9'},
 'E09': {'bytes': 26814,
         'cli': 1,
         'file': 'Pocket-Lattice-E09-crosswalk-impact-source.zip',
         'head': '9772e958b3ffd1fcd74f476e71319e767278e552',
         'methods': 16,
         'pr': 123,
         'sha256': '8fa3beb9d3e612f17e8e4de40c6711943f1d865f1694324d33cbc3b0db713c5c'},
 'E10': {'bytes': 15866,
         'cli': 1,
         'file': 'Pocket-Lattice-E10-source.zip',
         'head': '06ec40059c7604fe6ce23578f4e0aaab60c571c1',
         'methods': 9,
         'pr': 138,
         'sha256': 'd6f172af80bce871b50086f118b5b9c2ed5706b54b48fe6f74c0db6dee869525'},
 'E11': {'bytes': 29963,
         'cli': 1,
         'file': 'Pocket-Lattice-E11-chunk-dictionary-source.zip',
         'head': '7697c08e5ad2ca818a3c3fb17d5b9c606f2ccb50',
         'methods': 17,
         'pr': 136,
         'sha256': 'd30fb0f4dff623090e3b9eafcf60c97f61142f7ebcef9da0d52c18192efb3217'},
 'E12': {'bytes': 65939,
         'cli': 1,
         'file': 'Pocket-Lattice-E12-source.zip',
         'head': 'd21ec280db9dab04da048b34666b583756343eb6',
         'methods': 5,
         'pr': 145,
         'sha256': '9c2cc4629f1cb6f7242ae35656f383789da950968324baa74dae46d805ae6e71'},
 'L03-C': {'bytes': 33114,
           'cli': 1,
           'file': 'Pocket-Lattice-L03-C-source.zip',
           'head': 'f1d2ecd402756de938c3914cee85b8e93fc385f4',
           'methods': 6,
           'pr': 109,
           'sha256': '93876a8c7c6c2c2313a936f25c8feb0f9fae0269abe048dd8c33d424729c770b'},
 'L04-C': {'bytes': 18946,
           'cli': 1,
           'file': 'Pocket-Lattice-L04-C-source.zip',
           'head': 'f807a490f98d886a92443f8d79a1b87e99813807',
           'methods': 7,
           'pr': 84,
           'sha256': 'a5d522696305db14751240d66ba0cdaba0e9f577031b8a310de11942b77f36e8'},
 'L06-C': {'bytes': 47878,
           'cli': 1,
           'file': 'Pocket-Lattice-L06-C-js-source.zip',
           'head': 'a4024b5a22f3b408e86e6ea65b172b8ba6fadd74',
           'methods': 5,
           'pr': 124,
           'sha256': '5e04d3e9a74e56be1f10183fef2a6a974a7d9548f3f4b0b4b94d33726026e652'},
 'L08-C': {'bytes': 17990,
           'cli': 1,
           'file': 'Pocket-Lattice-L08-C-source.zip',
           'head': 'd57e57cf2c7f3763b183722e22e37771c1d55ae1',
           'methods': 7,
           'pr': 122,
           'sha256': '8e1fa5fec4f03b5a0c7858ae1f3828a56f03c3f40af47bde3f55ed6681da4d2d'},
 'L09-C': {'bytes': 15574,
           'cli': 1,
           'file': 'Pocket-Lattice-L09-C-source.zip',
           'head': 'becc715d3ab182d3a4edf007f5b0f0e3e7d0092d',
           'methods': 6,
           'pr': 125,
           'sha256': 'a1e84a0831683c60b90025e781a0784efb3309f230748d000a6f9545af4171dc'},
 'L09-D': {'bytes': 29870,
           'cli': 1,
           'file': 'Pocket-Lattice-L09-D-source.zip',
           'head': 'a241bfac8c0035bdfe7aa10ba1f4cca38e86862e',
           'methods': 5,
           'pr': 125,
           'sha256': '965d9a235975889ed6b837e7a06490b7b846970b3e5653dba7e517efbb588f82'},
 'L10-C': {'bytes': 43160,
           'cli': 1,
           'file': 'Pocket-Lattice-L10-C-js-source.zip',
           'head': '423f9302ebda5d52298fce085fe1dfc1f8775ef4',
           'methods': 5,
           'pr': 138,
           'sha256': '91eb0abbfb4ed9415529e9e3766161ac894504854c98cf769e26b7434ea0b5fb'},
 'L11-C': {'bytes': 40909,
           'cli': 1,
           'file': 'Pocket-Lattice-L11-C-js-stability-source.zip',
           'head': '2c6bf7942d00aa39ac100fa47333c01acf871352',
           'methods': 9,
           'pr': 137,
           'sha256': '79737b8354f4ac8e12f307c023b4b60790fd0d5ccafb30d3c54b88630a03efab'},
 'L12-C': {'bytes': 41651,
           'cli': 1,
           'file': 'Pocket-Lattice-L12-C-js-source.zip',
           'head': '6f63bd9f9b60fc970e0450b16f635be1eac1bd26',
           'methods': 4,
           'pr': 139,
           'sha256': '91afd3ac29e6d682e5b4b6351c96544e7d862b8ffb13c225588f1b4a8619d4db'},
 'L14-C': {'bytes': 17457,
           'cli': 1,
           'file': 'Pocket-Lattice-L14-C-source.zip',
           'head': 'd77bcf066bb4c39182a9d4771095d412e5088d10',
           'methods': 7,
           'pr': 141,
           'sha256': '8cc2fc23c4c582bcd5f51f9ca6f660697749b6f024e947536bc3605094c0d985'},
 'L15-D': {'bytes': 44376,
           'cli': 1,
           'file': 'Pocket-Lattice-L15-D-source.zip',
           'head': '5cef7fb899ad0765efb822a0e3f8c1c54a2f3ec8',
           'methods': 5,
           'pr': 147,
           'sha256': '647d841b70d9140141893bc0abc37447d540890d4dce9bf0282a164893c7cab7'},
 'L16-C': {'bytes': 19934,
           'cli': 1,
           'file': 'Pocket-Lattice-L16-C-js-source.zip',
           'head': '1b097cf9a506687fa45f7569e13a072db8241112',
           'methods': 4,
           'pr': 83,
           'sha256': '410d444a9934f8de8212436ccce06e16c6db7cc78fdaf31f3cb82ae58f054604'},
 'L17-C': {'bytes': 43280,
           'cli': 1,
           'file': 'Pocket-Lattice-L17-C-js-impact-source.zip',
           'head': '16df6785e58a709d223b56620539167fe2841854',
           'methods': 9,
           'pr': 146,
           'sha256': 'c7c9138e4915d84cd68c8225e97808c3f32381fa6ad2d85a8c5afa56c65c95c9'},
 'L18-C': {'bytes': 35825,
           'cli': 1,
           'file': 'Pocket-Lattice-L18-C-source.zip',
           'head': 'e0b61d03884c03fd2033ed3bf553f82cbbb8f292',
           'methods': 5,
           'pr': 148,
           'sha256': 'a801f1426e74e1c7501e09890ef618050a414d6d70d201090cefcb3b42871264'}}

ORIGINAL_COUNTS = {'E01': 3,
 'L01': 13,
 'L02': 15,
 'L03': 16,
 'L04': 12,
 'L05': 11,
 'L06': 15,
 'L07': 10,
 'L08': 12,
 'L09': 5,
 'L10': 15,
 'L11': 10,
 'L12': 12,
 'L13': 5,
 'L14': 11,
 'L15': 19,
 'L16': 13,
 'L17': 11,
 'L18': 12,
 'L19': 4}

# Fixed commands explicitly equivalent to the original standalone acceptance lists.
FIXED=(('l01','schema_drift'),('l02','multiset_delta'),('l03','grid_coverage'),
       ('l04','bitemporal'),('l05','revision_audit'),('l06','missingness'),
       ('l07','foreign_key_audit'),('l08','crosswalk'),('l09','interval_ledger'),
       ('l10','survey_flow'),('l11','group_split'),('l12','attrition'),
       ('l13','dictionary_renderer'),('l14','inert_table'),('l15','nested_shape'),
       ('l16','quarantine'),('l17','provenance_dag'),('l18','reconcile'),
       ('l19','coverage_report'))
ADDITIONAL={
    "E01":("portable_lattice.evidence_pipeline.test_pipeline","portable_lattice.evidence_pipeline.pipeline",
           "portable_lattice/evidence_pipeline/example.json","portable_lattice/evidence_pipeline/example.expected.json",3),
    "E02":("portable_lattice.l01.e02.test_quality_handoff","portable_lattice.l01.e02.quality_handoff",
           "portable_lattice/l01/e02/example.json","portable_lattice/l01/e02/example.expected.json",11),
    "E03":("portable_lattice.l03.e03.test_temporal_coverage","portable_lattice.l03.e03.temporal_coverage",
           "portable_lattice/l03/e03/example.json","portable_lattice/l03/e03/example.expected.json",9),
    "E04":("portable_lattice.l02.e04.test_pipeline","portable_lattice.l02.e04.pipeline",
           "portable_lattice/l02/e04/example.json","portable_lattice/l02/e04/example.expected.json",9),
    "E05":("portable_lattice.l11.e05.test_workflow","portable_lattice.l11.e05.workflow",
           "portable_lattice/l11/e05/example.json","portable_lattice/l11/e05/example.expected.json",6),
    "E06":("portable_lattice.l17.e06.test_provenance_claims","portable_lattice.l17.e06.provenance_claims",
           "portable_lattice/l17/e06/example.json","portable_lattice/l17/e06/example.expected.json",14),
    "L15-B":("evidence.lattice.l15.test_parity","evidence.lattice.l15.parity_witness",
             None,"evidence/lattice/l15/parity.expected.json",9),
}


# Explicit reviewed third-cycle module and fixture paths. No index commands used.
THIRD_COMMANDS = {'L01-B': ('portable_lattice.l01.chunks.test_chunks',
           'portable_lattice.l01.chunks.schema_chunks',
           [('portable_lattice/l01/chunks/example.produce.json',
             'portable_lattice/l01/chunks/example.produce.expected.json'),
            ('portable_lattice/l01/chunks/example.merge.json',
             'portable_lattice/l01/chunks/example.merge.expected.json')]),
 'L02-B': ('portable_lattice.l02.replay.test_replay_delta',
           'portable_lattice.l02.replay.replay_delta',
           [('portable_lattice/l02/replay/example.json',
             'portable_lattice/l02/replay/example.expected.json')]),
 'L03-B': ('portable_lattice.l03.multi.test_multi',
           'portable_lattice.l03.multi.multi_coverage',
           [('portable_lattice/l03/multi/example.json', 'portable_lattice/l03/multi/example.expected.json')]),
 'L04-B': ('portable_lattice.l04.timeline.test_visibility_timeline',
           'portable_lattice.l04.timeline.visibility_timeline',
           [('portable_lattice/l04/timeline/example.json',
             'portable_lattice/l04/timeline/example.expected.json')]),
 'L05-B': ('portable_lattice.l05.continuity.test_continuity',
           'portable_lattice.l05.continuity.continuity',
           [('portable_lattice/l05/continuity/example.json',
             'portable_lattice/l05/continuity/example.expected.json')]),
 'L06-B': ('portable_lattice.l06.strata.test_stratum_audit',
           'portable_lattice.l06.strata.stratum_audit',
           [('portable_lattice/l06/strata/example.json',
             'portable_lattice/l06/strata/example.expected.json')]),
 'L07-B': ('portable_lattice.l07.impact.test_impact',
           'portable_lattice.l07.impact.impact_audit',
           [('portable_lattice/l07/impact/example.json',
             'portable_lattice/l07/impact/example.expected.json')]),
 'L08-B': ('portable_lattice.l08.compose.test_crosswalk_compose',
           'portable_lattice.l08.compose.crosswalk_compose',
           [('portable_lattice/l08/compose/example.json',
             'portable_lattice/l08/compose/example.expected.json')]),
 'L09-B': ('portable_lattice.l09.capacity.test_capacity_audit',
           'portable_lattice.l09.capacity.capacity_audit',
           [('portable_lattice/l09/capacity/example.json',
             'portable_lattice/l09/capacity/example.expected.json')]),
 'L10-B': ('portable_lattice.l10.bounds.test_eligibility_bounds',
           'portable_lattice.l10.bounds.eligibility_bounds',
           [('portable_lattice/l10/bounds/example.json',
             'portable_lattice/l10/bounds/example.expected.json')]),
 'L11-B': ('portable_lattice.l11.stability.test_stability',
           'portable_lattice.l11.stability.stability_audit',
           [('portable_lattice/l11/stability/example.json',
             'portable_lattice/l11/stability/example.expected.json')]),
 'L12-B': ('portable_lattice.l12.balanced.test_balanced_panel',
           'portable_lattice.l12.balanced.balanced_panel',
           [('portable_lattice/l12/balanced/example.json',
             'portable_lattice/l12/balanced/example.expected.json')]),
 'L13-B': ('portable_lattice.l13.delta.test_dictionary_delta',
           'portable_lattice.l13.delta.dictionary_delta',
           [('portable_lattice/l13/delta/example.json', 'portable_lattice/l13/delta/example.expected.json')]),
 'L14-B': ('portable_lattice.l14.chunks.test_chunk_transport',
           'portable_lattice.l14.chunks.chunk_transport',
           [('portable_lattice/l14/chunks/example.split.json',
             'portable_lattice/l14/chunks/example.split.expected.json'),
            ('portable_lattice/l14/chunks/example.assemble.json',
             'portable_lattice/l14/chunks/example.assemble.expected.json')]),
 'L15-C': ('portable_lattice.l15.wildcard.test_wildcard_shape',
           'portable_lattice.l15.wildcard.wildcard_shape',
           [('portable_lattice/l15/wildcard/example.json',
             'portable_lattice/l15/wildcard/example.expected.json')]),
 'L16-B': ('portable_lattice.l16.custody.test_custody',
           'portable_lattice.l16.custody.custody',
           [('portable_lattice/l16/custody/example.split.json',
             'portable_lattice/l16/custody/example.split.expected.json'),
            ('portable_lattice/l16/custody/example.restore.json',
             'portable_lattice/l16/custody/example.restore.expected.json')]),
 'L17-B': ('portable_lattice.l17.impact.test_lineage_impact',
           'portable_lattice.l17.impact.lineage_impact',
           [('portable_lattice/l17/impact/example.json',
             'portable_lattice/l17/impact/example.expected.json')]),
 'L18-B': ('portable_lattice.l18.intervals.test_bounds_audit',
           'portable_lattice.l18.intervals.bounds_audit',
           [('portable_lattice/l18/intervals/example.json',
             'portable_lattice/l18/intervals/example.expected.json')]),
 'L19-B': ('portable_lattice.l19.comparative.test_dashboard',
           'portable_lattice.l19.comparative.dashboard',
           [('portable_lattice/l19/comparative/example.json',
             'portable_lattice/l19/comparative/example.expected.json')])}


def require(cond,message):
    if not cond:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pin(path,pin):
    require(path.is_file() and not path.is_symlink(),"missing or nonregular source")
    with path.open("rb") as f:
        raw=f.read(MAX_ZIP+1)
    require(len(raw)<=MAX_ZIP and sha(raw)==pin,"source identity mismatch")
    return raw


def unpack(raw,pin):
    require(len(raw)<=MAX_ZIP and sha(raw)==pin,"source archive SHA mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            require(len(infos)<=MAX_MEMBERS,"member limit")
            names=set();folded=set();total=0
            for i in infos:
                name=i.filename;parts=PurePosixPath(name).parts
                require(i.orig_filename==name and parts and not name.startswith("/")
                        and not name.endswith("/") and name=="/".join(parts)
                        and all(re.fullmatch(r"[A-Za-z0-9_.-]+",p) and p not in (".","..") for p in parts),
                        "unsafe member path")
                require(not i.is_dir() and stat.S_IFMT(i.external_attr>>16)==stat.S_IFREG and not i.flag_bits&1,
                        "unsafe member type")
                require(name not in names and name.casefold() not in folded,"duplicate archive path")
                names.add(name);folded.add(name.casefold());total+=i.file_size
                require(i.file_size<=MAX_MEMBER and total<=MAX_EXPANDED,"expanded size limit")
            require(z.testzip() is None,"CRC mismatch")
            return {n:z.read(n) for n in sorted(names)}
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,OSError,EOFError) as exc:
        raise ValueError("invalid source ZIP") from exc


def build(original_path,supplement_path,third_directory,fourth_directory):
    original=unpack(read_pin(original_path,L20_SHA),L20_SHA)
    supplemental=unpack(read_pin(supplement_path,L20_B_SHA),L20_B_SHA)
    require({p for p in supplemental if p.startswith("archives/")}=={v["file"] for v in PACKS.values()},
            "supplemental nested inventory mismatch")
    archives={"L20":original}
    for name,spec in PACKS.items():
        raw=supplemental[spec["file"]]
        require(len(raw)==spec["bytes"],"nested source size mismatch")
        archives[name]=unpack(raw,spec["sha256"])
    require(third_directory.is_dir() and not third_directory.is_symlink(),"invalid third source directory")
    require({p.name for p in third_directory.iterdir()}=={v["file"] for v in THIRD_PINS.values()},
            "third source inventory mismatch")
    for name,spec in THIRD_PINS.items():
        raw=read_pin(third_directory/spec["file"],spec["sha256"])
        require(len(raw)==spec["bytes"],"third source size mismatch")
        archives[name]=unpack(raw,spec["sha256"])
    require(fourth_directory.is_dir() and not fourth_directory.is_symlink(),"invalid fourth source directory")
    require({p.name for p in fourth_directory.iterdir()}=={v["file"] for v in FOURTH_PINS.values()},"fourth source inventory mismatch")
    for name,spec in FOURTH_PINS.items():
        raw=read_pin(fourth_directory/spec["file"],spec["sha256"])
        require(len(raw)==spec["bytes"],"fourth source size mismatch")
        archives[name]=unpack(raw,spec["sha256"])
    versions={}
    for source,files in archives.items():
        for path,raw in files.items():
            versions.setdefault(path,{})[source]=raw
    require(len({k.casefold() for k in versions})==len(versions),"cross-archive case collision")
    tree={};duplicates={};conflicts={}
    for path,items in sorted(versions.items()):
        first=next(iter(items.values()))
        if any(raw!=first for raw in items.values()):
            # Only the pre-observed root MANIFEST conflict can be excluded.
            require(path in {"MANIFEST.json","SHA256SUMS"},
                    "unexpected conflicting path: "+path)
            conflicts[path]={"policy":"exclude all from joined root; preserve exact variants separately",
                             "sources":{s:sha(raw) for s,raw in items.items()}}
        else:
            tree[path]=first
            if len(items)>1:
                duplicates[path]={"sha256":sha(first),"sources":sorted(items),"byte_equal":True}
    require(set(conflicts)=={"MANIFEST.json","SHA256SUMS"},"unexpected root collision inventory")
    return tree,duplicates,conflicts,archives


def _run(root,args,stdin=b""):
    env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TMP","TEMP") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"]="1"
    proc=subprocess.run([sys.executable,"-B","-E","-s",*args],cwd=root,input=stdin,
                        capture_output=True,timeout=120,env=env,check=False)
    require(proc.returncode==0,"reviewed fixed check failed: "+str(args[-1]))
    return proc


def tests(root,mod,count):
    proc=_run(root,["-m","unittest","-v",mod])
    text=proc.stdout+proc.stderr
    match=re.search(rb"^Ran ([0-9]+) tests? in ",text,flags=re.MULTILINE)
    require(match is not None and int(match.group(1))==count and text.rstrip().endswith(b"OK"),
            "unittest count or status mismatch: "+mod)
    return int(match.group(1))


def fixture(root,args,src,expected):
    p=_run(root,args,(root/src).read_bytes() if src else b"")
    require(not p.stderr and p.stdout==(root/expected).read_bytes(),"CLI fixture mismatch: "+expected)
    return {"input":src,"expected":expected,"sha256":sha(p.stdout)}



# Literal reviewed fourth-cycle commands; no commands loaded from outside data.
FOURTH_COMMANDS = {
 "L03-C":("discover",("portable_lattice/l03/js-coverage","test_parity.py"),("node","portable_lattice/l03/js-coverage/cli.mjs"),"portable_lattice/l03/js-coverage/example.json","portable_lattice/l03/js-coverage/example.expected.json"),
 "L09-C":("node","portable_lattice/l09/js-capacity/test_capacity.mjs",("node","portable_lattice/l09/js-capacity/cli.mjs"),"portable_lattice/l09/js-capacity/example.json","portable_lattice/l09/js-capacity/example.expected.json"),
 "L10-C":("discover",("portable_lattice/l10/js-bounds","test*.py"),("node","portable_lattice/l10/js-bounds/cli.mjs"),"portable_lattice/l10/js-bounds/example.json","portable_lattice/l10/js-bounds/example.expected.json"),
 "E07":("discover",("portable_lattice/l02/e07","test*.py"),("module","portable_lattice.l02.e07.custody_replay"),"portable_lattice/l02/e07/example.json","portable_lattice/l02/e07/example.expected.json"),
 "L04-C":("node","portable_lattice/l04/js-timeline/test_timeline.mjs",("node","portable_lattice/l04/js-timeline/cli.mjs"),"portable_lattice/l04/js-timeline/example.json","portable_lattice/l04/js-timeline/example.expected.json"),
 "E08":("module","portable_lattice.l05.e08.test_pipeline",("module","portable_lattice.l05.e08.pipeline"),"portable_lattice/l05/e08/example.json","portable_lattice/l05/e08/example.expected.json"),
 "L06-C":("discover",("portable_lattice/l06/js-strata","test*.py"),("node","portable_lattice/l06/js-strata/cli.mjs"),"portable_lattice/l06/js-strata/example.json","portable_lattice/l06/js-strata/example.expected.json"),
 "E09":("module","portable_lattice.l07.e09.test_crosswalk_impact",("module","portable_lattice.l07.e09.crosswalk_impact"),"portable_lattice/l07/e09/example.json","portable_lattice/l07/e09/example.expected.json"),
 "L09-D":("script","portable_lattice/l09/variable-capacity/test_variable.py",("script","portable_lattice/l09/variable-capacity/variable.py"),"portable_lattice/l09/variable-capacity/example.json","portable_lattice/l09/variable-capacity/example.expected.json"),
 "E10":("script","portable_lattice/l10/wave-bounds/test_wave_bounds.py",("script","portable_lattice/l10/wave-bounds/wave_bounds.py"),"portable_lattice/l10/wave-bounds/example.json","portable_lattice/l10/wave-bounds/example.expected.json"),
 "L08-C":("node","portable_lattice/l08/js-compose/test_compose.mjs",("node","portable_lattice/l08/js-compose/cli.mjs"),"portable_lattice/l08/js-compose/example.json","portable_lattice/l08/js-compose/example.expected.json"),
 "L11-C":("node","portable_lattice/l11/js-stability/test_stability.mjs",("node","portable_lattice/l11/js-stability/cli.mjs"),"portable_lattice/l11/js-stability/example.json","portable_lattice/l11/js-stability/example.expected.json"),
 "L12-C":("discover",("portable_lattice/l12/js-balanced","test*.py"),("node","portable_lattice/l12/js-balanced/cli.mjs"),"portable_lattice/l12/js-balanced/example.json","portable_lattice/l12/js-balanced/example.expected.json"),
 "E11":("module","portable_lattice.l13.e11.test_chunk_dictionary",("module","portable_lattice.l13.e11.chunk_dictionary"),"portable_lattice/l13/e11/example.json","portable_lattice/l13/e11/example.expected.json"),
 "L14-C":("node","portable_lattice/l14/js-recovery/test_recovery.mjs",("node","portable_lattice/l14/js-recovery/cli.mjs"),"portable_lattice/l14/js-recovery/example.json","portable_lattice/l14/js-recovery/example.expected.json"),
 "L15-D":("discover",("portable_lattice/l15/js-wildcard","test_parity.py"),("node","portable_lattice/l15/js-wildcard/cli.mjs"),"portable_lattice/l15/js-wildcard/example.json","portable_lattice/l15/js-wildcard/example.expected.json"),
 "L16-C":("script","portable_lattice/l16/js-quarantine/test_js_quarantine.py",("node","portable_lattice/l16/js-quarantine/cli.mjs"),"portable_lattice/l16/js-quarantine/example.b64","portable_lattice/l16/js-quarantine/example.expected.json"),
 "L18-C":("discover",("portable_lattice/l18/js-intervals","test_parity.py"),("node","portable_lattice/l18/js-intervals/cli.mjs"),"portable_lattice/l18/js-intervals/example.json","portable_lattice/l18/js-intervals/example.expected.json"),
 "E12":("script","portable_lattice/l19/variable-report/test_report.py",("script","portable_lattice/l19/variable-report/report.py"),"portable_lattice/l19/variable-report/example.json","portable_lattice/l19/variable-report/example.expected.json"),
 "L17-C":("node","portable_lattice/l17/js-impact/test_impact.mjs",("node","portable_lattice/l17/js-impact/cli.mjs"),"portable_lattice/l17/js-impact/example.json","portable_lattice/l17/js-impact/example.expected.json")}
PARITY_WITNESSES={"L11-C":("portable_lattice/l11/js-stability/parity_witness.py","portable_lattice/l11/js-stability/parity.expected.json"),
"L17-C":("portable_lattice/l17/js-impact/parity_witness.py","portable_lattice/l17/js-impact/parity.expected.json")}
def fourth_run(root,args,stdin=b""):
    env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TMP","TEMP") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"]="1";env["PYTHONPATH"]=str(root)
    proc=subprocess.run(args,cwd=root,input=stdin,capture_output=True,timeout=180,env=env)
    require(proc.returncode==0,"fixed fourth check failed: "+str(args[-1])+": "+(proc.stderr+proc.stdout)[-2000:].decode("utf-8","replace"))
    return proc
def fourth_tests(root,kind,test,count):
    if kind=="node":args=["node","--test","--test-reporter=tap",test]
    elif kind=="script":args=[sys.executable,"-B","-s",test]
    elif kind=="module":args=[sys.executable,"-B","-s","-m","unittest","-v",test]
    elif kind=="discover":args=[sys.executable,"-B","-s","-m","unittest","discover","-s",test[0],"-p",test[1],"-v"]
    else:raise ValueError("unapproved test mode")
    p=fourth_run(root,args);text=p.stdout+p.stderr
    if kind=="node":
        match=re.search(rb"^# tests ([0-9]+)$",text,re.M)
        require(re.search(rb"^# fail 0$",text,re.M) is not None,"Node tests failed")
    else:
        match=re.search(rb"^Ran ([0-9]+) tests? in ",text,re.M)
        require(text.rstrip().endswith(b"OK"),"Python test status mismatch")
    require(match is not None and int(match.group(1))==count,"fourth count mismatch: "+str(test))
    return count
def fourth_fixture(root,entry,src,expected):
    kind,path=entry
    if kind=="node":args=["node",path]
    elif kind=="script":args=[sys.executable,"-B","-s",path]
    elif kind=="module":args=[sys.executable,"-B","-s","-m",path]
    elif kind=="isolated":args=[sys.executable,"-I","-B",path]
    else:raise ValueError("unapproved fixture mode")
    p=fourth_run(root,args,(root/src).read_bytes() if src else b"")
    require(not p.stderr and p.stdout==(root/expected).read_bytes(),"fourth fixture mismatch: "+expected)
    return {"input":src,"expected":expected,"sha256":sha(p.stdout)}

def replay(original,supplement,third_directory,fourth_directory,main_receipt):
    tree,duplicates,conflicts,archives=build(original,supplement,third_directory,fourth_directory)
    require(sha(main_receipt)==MAIN_READBACK_SHA,"main readback evidence digest mismatch")
    main=json.loads(main_receipt)
    require(main["main_pin"]==MAIN_PIN and main["main_execution"] is False,"main evidence inconsistent")
    main_paths={row["path"] for row in main["l01_files"]}
    require(main_paths=={name for name in tree if name.startswith("portable_lattice/l01/") and name.count("/")==2},
            "main L01 path inventory mismatch")
    for row in main["l01_files"]:
        require(row["matches_original_l20"] is True and sha(tree[row["path"]])==row["sha256"],
                "main L01 source mismatch")
    result={}
    with tempfile.TemporaryDirectory(prefix="l20-j-joined-v3-") as tmp:
        root=Path(tmp)
        for path,raw in tree.items():
            target=root.joinpath(*PurePosixPath(path).parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:f.write(raw)
        for lane,module in FIXED:
            d=root/"portable_lattice"/lane
            count=tests(d,"test_"+module,ORIGINAL_COUNTS[lane.upper()])
            pairs=(("example.encode.json","example.encode.expected.json"),("example.decode.json","example.decode.expected.json")) if lane=="l14" else ((("example.jsonl" if lane=="l16" else "example.json"),"example.expected.json"),)
            fixtures=[fixture(d,[module+".py"],src,exp) for src,exp in pairs]
            result[lane.upper()]={"methods":count,"fixtures":fixtures}
        for mission,(test_mod,module,src,exp,count) in ADDITIONAL.items():
            result[mission]={"methods":tests(root,test_mod,count),"fixtures":[fixture(root,["-m",module],src,exp)]}
        for mission,(test_mod,module,pairs) in THIRD_COMMANDS.items():
            spec=THIRD_PINS[mission]
            require(len(pairs)==spec["cli"],"third-cycle fixed fixture count mismatch")
            result[mission]={"methods":tests(root,test_mod,spec["methods"]),
                             "fixtures":[fixture(root,["-m",module],src,exp) for src,exp in pairs]}
        for mission,(kind,test,entry,src,exp) in FOURTH_COMMANDS.items():
            spec=FOURTH_PINS[mission]
            result[mission]={"methods":fourth_tests(root,kind,test,spec["methods"]),
                             "fixtures":[fourth_fixture(root,entry,src,exp)]}
            if mission=="E07":
                result[mission]["fixtures"].append(fourth_fixture(root,entry,
                  "portable_lattice/l02/e07/example.strict.json","portable_lattice/l02/e07/example.strict.expected.json"))
            require(len(result[mission]["fixtures"])==spec["cli"],"fourth fixture count mismatch")
        extra={mission:fourth_fixture(root,("isolated",path),None,expected) for mission,(path,expected) in PARITY_WITNESSES.items()}
        entries=list(root.rglob("*"))
        require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in entries),"unsafe post-run path type")
        expected_dirs={str(parent) for name in tree for parent in PurePosixPath(name).parents if str(parent)!="."}
        actual_dirs={p.relative_to(root).as_posix() for p in entries if p.is_dir()}
        require(actual_dirs==expected_dirs,"joined directory inventory changed")
        actual={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in entries if p.is_file()}
        expected={k:sha(v) for k,v in tree.items()}
        require(actual==expected,"joined tree mutated during tests: "+json.dumps({"added":sorted(set(actual)-set(expected)),"missing":sorted(set(expected)-set(actual)),"changed":sorted(k for k in set(actual)&set(expected) if actual[k]!=expected[k])}))
    methods=sum(r["methods"] for r in result.values())
    comparisons=sum(len(r["fixtures"]) for r in result.values())
    require(methods==622 and comparisons==70 and len(result)==65,"joined replay coverage count mismatch")
    return {"schema":"pocket.lattice.l20-j.joined_source_v3_evidence.v1",
            "main_pin":MAIN_PIN,"pr150_head":PR150_HEAD,"main_readback_sha256":MAIN_READBACK_SHA,
            "original_l20_sha256":L20_SHA,"supplement_sha256":L20_B_SHA,"supplement_sources":PACKS,"third_cycle_sources":THIRD_PINS,"fourth_cycle_sources":FOURTH_PINS,"extra_parity_witnesses":extra,
            "main_l01_files_exact":len(main_paths),"main_code_executed":False,
            "joined_file_hashes":expected,"joined_directory_count":len(expected_dirs),"identical_duplicate_paths":duplicates,"conflicting_metadata_paths":conflicts,
            "test_methods":methods,"exact_cli_matches":comparisons,"component_suites":result,
            "excluded_verifiers":["portable_lattice/l20/test_verify.py","L20-B standalone verifier suite"],
            "qualification":"joined reviewed synthetic source behavior only; no main merge, production or live data claim"}


def main():
    try:
        require(len(sys.argv)==5,"expected original L20 ZIP, L20-B ZIP and exact third/fourth archive directories")
        main_receipt=Path(__file__).with_name("MAIN_READBACK.json").read_bytes()
        result=replay(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),main_receipt)
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"error":"JOINED_REPLAY_FAILED","reason":str(e)}),file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
