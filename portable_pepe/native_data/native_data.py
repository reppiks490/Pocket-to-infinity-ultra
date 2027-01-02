"""Eighty-seven local, fixed productivity and arithmetic operations. No network or subprocess.
MCP stdio for authorized local clients; no capability installation or host access grants.
"""
import argparse, base64, hashlib, json, pathlib, sys, math
HERE = pathlib.Path(__file__).resolve().parent
PINS = {
 "precipitation_spells.py": "ba30950883698690bd51913e76e6337599c0003e591193c3e65157995452642c",
 "reference_coverage.py": "fe4b1bffc48b4317f174ce2ad15ce3d06c78fa82f38a53670d3ab8987d33ba37",
 "retail_calendar.py": "43df2922e1950827181ba2094c8e5c5740e495c9212f958ec8192c03bc8bdc1a",
 "characteristic_polynomial.py": "65db6759301c2dadca531de4371f7bf665f9bad67281462202faf81a73b80b02",
 "monthly_recurrence.py": "bd139b6a4f37283400444a83a3f9b4b2046d688f6b31c0d54e788f50518d7ea8",
 "squarefree.py": "abf171f72490f00237eba32c643ba3a916ea8321dce6179a675653cfdb0053e9",
 "typed_unpivot.py": "2474fa72fefb9bf92cfcb0b85aa97238073f4176ab346010c5a02d7d9313e1a0",
 "typed_pivot.py": "8b7a40a5c0c18b32bc425ddae3356fce6348e84eb7372ca7e824516fec013e7a",
 "rational_least_squares.py": "75aeaf1a6835e6e48ad15b2ec095bbdb5ef9ae1ed931bbf15e90e77e77f249c7",
 "typed_group.py": "76c0f6a335e77568a4852ce3b1cfc16fab3796cbdb5138e8acef74e9cb85040f",
 "symmetric_inertia.py": "3c959f6d77a1c4caf6e0b082fe630c8d9707ae676f4d0298531b1e6b3966ea67",
 "typed_lookup.py": "88bbf42c1580d6069f8d3fd4cc57226df4724444a7e4ab8f7fb117a7816c26b1",
 "sturm_count.py": "c021c60668fbe6166a81197b8ee90bc26a3cc73704cb404ab4ff7c57b2d1397e",
 "typed_row_sort.py": "ba4bc3c496f0f9b62e0cdfe233fad6b529b814e49221d66f001b47f9ed9ca6fb",
 "convex_hull.py": "e65c38a19198e6632e4e07b0f2bef1c244c58d0207d2af8300d1c62e4cce1a8a",
 "functional_dependency.py": "7302ff4c1f63f113ec0026e1aad7a06de212e8b94a87c452d214aa9866f8a903",
 "rank_factorization.py": "34636b4d45cc154b10ccb5d09c82b15ed11f70294be0c5ad44d40a2f570edec0",
 "polynomial_resultant.py": "ee06c2e915357220d8749bdc69dbffcec05f02ca873fcc8ee40a4241ac8fc37b",
 "dispersion.py": "5003bf506da1c6bafd7cb365595f59fd5659ba5f5573c375e3290d0d8616cef1",
 "path_signature.py": "26ca9c50e76b6dfc3496551aa460c67f87bb3196471a518ec3ce85ca4fab9eb9",
 "linear_contrast.py": "ce022676beb306876fc6f9f249f4ae6f3d580859663752c30a59018602f64536",
 "rank_agreement.py": "a6a7c4d4bf6ca3e56eee95e96fd4c41f64044a78b247bc31d4b8462332f4b715",
 "table_window.py": "5f951811f8acc57113be177255909365d01f130208406d846ff6697d31bdf987",
 "recurrence.py": "ed2b9d7d4da25f8332b6c98d00e2100a8c0de058da90551a83c4b7d074c6e6cb",
 "rebin_bounds.py": "5c8f914478ff6febacbf9c0339e95951dc6de94478c7de2cdb998622feac90d4",
 "polynomial_calculus.py": "697abb5f7ee6c481c9dbe9c11c1078a15a0eea9b91f117c6638ddbb5ef20a5a9",
 "category_partition.py": "0420a6b4675abf9c9a8aadc236a5d796c27dd815bef51919e26450e0f3a8cae3",
 "cdf_distance.py": "13dfa966edca920524558ba5722b4743549c9438a7bdb106711a45e1d29e9755",
 "interval_sum.py": "81a6e30580497d1803d542d3e29467533547cc6793c8bb2ae8071800d4accc26",
 "level_set.py": "d8af49b465ebac3dfc1a8d042351820cc4173df5121f47a3a85dd5e868e2d201",
 "label_csv.py": "a1c7896b5b4e737a0236c55b1304f5af1908be5096916182e77a481f2b24c454",
 "sparse_labels.py": "1ecef9fdcb2747e7e7e3d1b4985c06f0eb87021ff1819e935801a44dbbdb418f",
 "compatibility.py": "c5900087c1449cb640f67a889b5e10b60f416a0c7b03cf398b87b3d9260c09b5",
 "preimage.py": "30eddf5fa67547d4bcfacf80103d0e54c4e2ed7b5be9f347b559b39e479602df",
 "sparse_diff.py": "4c74b481397a317317831dbc76fe5d4879817c9cc07362cc184d495d0c6d568f",
 "rounding.py": "c97b74d87643dceb2173e0f5ded37d18cef4dc6568a9473fe7199405e0ca5199",
 "differences.py": "731486a39fee521c91260485a1101b03d9a1d66eddac7cd74c24c7c13cf4dc13",
 "sparse_affine.py": "e14fb09639d2b179ed55b099e128622b1bcb78d39a6a46903d5fb7a6fdffeef8",
 "display.py": "b7a48541cfe7b91347958b087890c79c112b746226a90fd0c5e451ea5a9ba587",
 "affine.py": "7856277fda55ebb2fbf1dbc80c4047fe47c1c3773b19f5c3a33b6573381c1e64",
 "binning.py": "9ee57924cf212c5b35c361cc883c1efa545bf45f6c3248a913906dbaafda3d28",
 "enclosure.py": "5c4ab111837e970b795175f7941f736e675a95c6ed02eca17d78d97646dc437e",
 "exact_count.py": "b8942d6e1af4027167d6ffd420a7b6666d87bba5203e236d630da57119862ee1",
 "portable_enclosure.py": "e7f7705b67b23d309eb67b113cd13a91f77da6551455e0b759c9fcc03b5a9685",
 "interval_bounds.py": "363e921e7ee2ff24cff5cc57ed6f9a6875ea01e2df06c59ad80e8de75660fc3f",
 "rectangle_coverage.py": "6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73",
 "histogram_csv.py": "4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9",
 "histogram_coverage.py": "fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9",
 "histogram_compare.py": "e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02",
 "poly_csv.py": "bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5",
 "poly_coverage.py": "90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b",
 "poly_round.py": "6e95a102c22605d4aee54d88d2ac79af37e7b0a94ac626a5981deeccdc307c20",
 "interval_round.py": "42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd",
 "poly_interp.py": "db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf",
 "material_csv.py": "56c86d7fcce762b84db74141401ce8f310f2348a1508917170354f2424a22836",
 "material_batch.py": "b988e4d6ebbc6addf7eedb9ded005ea041c09611e733a3a25f778caed62f9e4c",
 "pack_plan.py": "2544ae70829cc7c0a1c5a89bec803637ad3dfb02193335b938452226ce59752d",
 "score_csv.py": "7c5c5d658e897023f668890f675f024161d28ec94ac36449fc2bdb6e8f1b94de",
 "score_round.py": "1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618",
 "score_coverage.py": "ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604",
 "unit_csv.py": "7d658213759e24bf98ec2c1d4720f0bb9382d98505c1fdb1bdc096f10f92548d",
 "pair_units.py": "ebb91daca6398d2748a7aabb7df6f28976de344d6135ebdabb12e985b03040a4",
 "unit_coverage.py": "dd9a14e7188488ed21c6034a0943d8782f8ec028bdc2ff384474daeddc8dfe93",
 "roadmap_observation.py": "bdaca2cf7c902d1601dafd4c8abea093085a4745c38ddd54c399de84bd315979",
 "roadmap_csv.py": "97bd419493ab8f5943647d84634e371915c40cfd1204a1fd791f4338fb66a034",
 "study_admission.py": "dd6d868df9968be2e4c0155089565efda4ffca70cd400d244f597cc567c37f6b",
 "admission_csv.py": "2aefa734f47e6e076bee32bd1b5471458e0fa6f61b580b36e066bc1651dd7fdf",

 "booklet_coverage.py": "7690794923dbd9edb9f7c30b40864e7f3a41bd608778f0e7451a51dc27d7dcb1",
 "contracts.py": "3032f3aae52274a16af1a14d2009f7df6a144a9f7e77ffa30b8523f4c5bac1ac",
 "paired.py": "b109113263ba8f47fa1e96142ce0a98a070d2984037b218f66ca3aaf04f1f6ff",
 "roadmap.py": "52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4",
 "study_evidence.py": "f686be0f34fa3fbc8d6c4a559a783e3eb735712e8d8ed71be92bd8edcbf49f9d",
 "study_model.py": "f2abfd354fa2ed2219eb2c2c552777f39f554655fda882ae27745ea8a7e6814a",
 "deliver.py": "1e6abfe8482592252f8fad945273d20d2debaa92bc8ea2dedbf542ff20ff8fc5",
 "report.css": "218d386611e81a4c24be8d6b7244d6f34f3edde4db530c8e413d5541c4913cd3",

 "tag_coverage.py": "ef88dc7010841ca71734f9613b09f9a21e980d4288f01ea9b416314d77b19f06",
 "tag_coverage_csv.py": "98cc871f69cc29e99a10b841c8d0a14b3a2712822d46d67d65588aa1b76e5083",
 "anchored_tag_index.py": "867817eba151d882fc1b96491f62c75a116d65a6eb42012cd6de40f957f017eb",
 "booklet_sheet_plan.py": "1b2ca8adf1c54b85adebe89cc75708f44cdb259cf3ea0d37426afb5291474c3b",
 "contributor_order_compare.py": "be1625ae2b2f1d912122c93205417b7e3cd1ebb30590c81a4c90a574c2fc0d59",
 "silent_cue_lanes.py": "9ce23e8f2b80b513095eab9a839c3e77736d17aad9517f768d37e8c1bbc42695",
 "interval_depth_ledger.py": "9c6132721778cf11f5620a1401d04a96a5f5ec1161b8b8aa154e818fad7c93c9",
 "rational_linear_system.py": "3e12bcb7700fd9734079eda583588c6fa366e7edaa899c7cba0eec64dfe7a77b",
 "workday_milestone_variance.py": "53604f526d381b85f2863152235b551e7b4a44f4f4b676e4703d0daa2cc0f644",
 "literal_record_reconcile.py": "08e4c424b204e9cc8ed5d2dec7b703b62d16b35f763e0db35bb1158ad49b4828",
 "literal_typed_xlsx.py": "e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226",
 "paired_comparison_svg.py": "63baa0ab0f1db2b554165716d6631f3429c107a6161dfa393ffbe958dbffc78c",
 "literal_indent_preview.py": "6c6f1e885d6d9da8cdf95b4965ab46ddd59b14f59d9c1c24293ca77462eaa014",
 "weighted_trim.py": "b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558",
 "trim_csv.py": "feb5df5eee5d1b22b59ba705a4d607ee113eb4c2f35c8e9267c63d7d44a96c95",
 "rational_dot.py": "b305c0806021a2cdd4475d291d9ed995fb951d62b6ec14a6ffd93dc3b689b58b",
 "header_paths.py": "3d8a9b182db840bece2240f8c8b07a8a83847724746d896d8d59bd4dab0d9e3f",
 "schema_drift.py": "ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9",
 "column_order.py": "2c0f0b943398fe84d2c56123bae88be3df39efab2dfdc8db8b965b2e7d0783e0",
 "glossary_index.py": "b2eaae8f0a17ec5579f503c392a3ba4ba58d18ec7820ac908dd6e406b1f8b879",
 "shot_cues.py": "72fce49ba328bf9b477de98b39ef724485dfc80dcf1863a16ee7e7e37af10510",
 "line_endings.py": "47816096b328703383d405cb406b8b85daffc8f379aabe5056165d21ed3645e0",
 "typed_transpose.py": "99ed9ab7bee9beec425af2255446cfb109b2d8c7527b6bd2c9ae6ba4d450708b",
 "milestone_variance.py": "3a62a3cec1f6092e6516c878a6820803adc842dde5fc1d4bfdbaae60dd34380f",
 "integer_apportion.py": "0ad2072b83270b16a2ae2fa481dcccf7b18cbd8dbd53cab4fa5c68da3626c9d4",
 "citation_order.py": "fb58e0197b76a52400425103018ed6f4f5a7d9b16274d6aa1d529128461441b6",
 "degree_days.py": "705e5a97e9581c885d9ba2f44b35ed8f142151c89d1a0723adeeb2ee4d2b16cb",
 "plain_pages.py": "26a6d7d8cc439fb61af884e40de259979eaaff0e88020770d06407c52ae8d94d",
 "scalar_runs.py": "a65eb07d82e7e8e1968ace1788d7df4254f51417772f0d217aa403caa8ad33ff",
 "rational_determinant.py": "900adf5f0c7c363876ecdd037cdf63e9650c18632bb5603631d25d46b4b19404",
 "iso_week_dates.py": "63d0a37abad85273892a3a1bbb9c24abe28a0f65561818a7711857b0eb6d0d5b",
 "rate_integral.py": "f254a0a57584f2bbd41163b50653b1e94e794b731e4b73b2c4d7ea5fcf823ff2",
 "definition_variants.py": "d3bf30a1b7e38439be9caed4ada988e1831607ca5d34f1e2a593fefa6289d918",
 "literal_range.py": "a3cc4cc0adbd7862184668c05b0d63539aed2248b3a8e08a7a1166a78074b5e6",
 "histogram_svg.py": "1d43fbe463cc641654314b577df8d54e5cded875ecd5ea3a1c1dd841019e4599",
 "unicode_offsets.py": "65434675839fe72f3440e6151465a44bc48ece3ef735444ba5d6f871169d969c",
 "multiset_delta.py": "b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347",
 "revision_audit.py": "d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5",
 "foreign_key_audit.py": "38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17",
 "reconcile.py": "d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8",
 "crosswalk.py": "c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee",
 "grid_coverage.py": "eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868",
 "interval_ledger.py": "8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309",
 "coverage_report.py": "7bdf83d6b2791b66cba602c417b8636384bf003c0ecfb3c5dcd7edd4d794cced",
 "rational_polynomial_gcd.py": "62f9c2a9c0d42ce58b15306191a1f4280c45d60c7fad625cdbe7cfc6a13835ae",
 "business_day_plan.py": "7ae53b0ae490f05b843deb6023115f988a7e3138eac60c57d2eaf3163eae1940",
 "literal_paste_preview.py": "fc8ee2ec525b1f6cd744a5701b8735536af39463fa60b808a1fc53345679dc22",
 "silent_edit_cues.py": "8e0c1221522b62e8d092d556620c3e040088f593d910910ceca8855548890ea6",
 "rename_fields.py": "f2ec22b330df16280b7e5209d97401e46155a6e2f77eaf69425d754d52f2178a",
 "date_claim_compare.py": "d656f4d5c1cc3443adeced5f284f962520140868bf01f053d60f6d96fc7120f1",
 "gauge_intervals.py": "260af19fc6e95e03296eed5a808b299b1c2261604b54449bec026386402d7ce5",
 "revision_anchors.py": "a684b51cafc36fe3625da2f04214640d6d8216c7ae7e18e51c6275d98324acc4",
 "logical_pages_html.py": "5bf12f3c0ff6eca02aad3f09e11aa35593d34463a37b3ea93095c97994d491f6",
 "sparse_records.py": "d2b6e130313ec05847423904a4595159134ccc8fe39a913afd55aeb73763a11d",
 "shared_workdays.py": "f9f470fb119b205738c8d88010888cc6e2c121597f614eba892b41fffb7f2966",
 "saffron_palette.py": "ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021",
 "saffron_mean_bounds.py": "76766d0584b85daa748e96c3c89a1b6d6728e8892ec08facd51919d82659f075",
 "saffron_date_coverage.py": "d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d",
 "saffron_sum_diagnostic.py": "814eb6166e9d8b55f2a4037ed941974766addb43f405fe44089df5f46205fd98",
 "saffron_weighted_influence.py": "b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4",
 "saffron_offset_overlap.py": "2926d420930fd9ed6955da26a06f6088217645243c4d580e57287292c076a381",
 "saffron_rgba_audit.py": "a7b0ba2d8059929b41d6fce4558b06ac0a158813aede86b7bbd3ff1423c89ec9",
 "saffron_cue_coverage.py": "bf8246809a7472cee0107f363e1eeab12fe3d269731e054d089000f0454825a2",
 "saffron_rate_duration.py": "eef3555cf7ad64fd7d5f4162f465be483c88e2d748926ea0cd6c7741cdd7e610",
 "saffron_norm_diagnostic.py": "921ff1585a9dfb2202f5ffa25348c2554fcf993cb5e598608813409550d20ad5",
 "saffron_compact_coverage.py": "52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a",
 "saffron_grid_png.py": "dc5a4e6060512109d13022c7efc6cff128912c450ced39db13704d83563009c6",
 "saffron_silent_wav.py": "80360105b4b966d639e127b25331c065cfd605f3ea5e51e898bae09591b34424",
 "direct_adapters.py": "5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743",
 "saffron_coverage_csv.py": "4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60",
 "saffron_coverage_import.py": "b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23",
}
MAX = 1_048_576
def verify_sources():
 for filename,digest in PINS.items():
  path=HERE/filename
  if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
   raise ValueError("Reviewed source mismatch")
verify_sources()
sys.path.insert(0,str(HERE))
from pack_plan import plan as craft_pack_plan
from material_batch import audit as craft_batch_audit
from material_csv import export as craft_csv_export, verify as craft_csv_verify
from poly_interp import interpolate as abstract_interp
from poly_round import report as poly_display
from poly_coverage import audit as poly_sparse
from poly_csv import export as poly_csv_export
from histogram_compare import compare as histogram_compare
from histogram_coverage import audit as histogram_coverage
from histogram_csv import export as histogram_csv_export
from rectangle_coverage import measure as rectangle_measure
from interval_bounds import evaluate as interval_evaluate
from portable_enclosure import evaluate as enclosure_evaluate
from interval_sum import evaluate as interval_sum_evaluate
from level_set import evaluate as level_set_evaluate
from cdf_distance import evaluate as cdf_evaluate
from category_partition import evaluate as category_partition_evaluate
from linear_contrast import evaluate as linear_contrast_evaluate
from sparse_run_length import sparse as sparse_rational_runs_evaluate
from decimal_representation import evaluate as decimal_representation_evaluate
from pair_tolerance import evaluate as pair_tolerance_evaluate
from contingency import evaluate as count_table_reference_evaluate
from bernstein import evaluate as bernstein_midpoint_evaluate
from civil_recurrence_preview import evaluate as civil_recurrence_preview_evaluate
from grid_coordinates import evaluate as grid_coordinates_evaluate
from path_signature import evaluate as path_signature_evaluate
from dispersion import evaluate as dispersion_evaluate
from polynomial_resultant import evaluate as polynomial_resultant_evaluate
from rank_factorization import evaluate as rank_factorization_evaluate
from functional_dependency import evaluate as functional_dependency_evaluate
from convex_hull import evaluate as convex_hull_evaluate
from typed_row_sort import evaluate as typed_row_sort_evaluate
from rational_least_squares import evaluate as rational_least_squares_evaluate
from typed_pivot import evaluate as typed_pivot_evaluate
from typed_unpivot import evaluate as typed_unpivot_evaluate
from squarefree import evaluate as squarefree_evaluate
from monthly_recurrence import evaluate as monthly_recurrence_evaluate
from characteristic_polynomial import evaluate as characteristic_polynomial_evaluate
from retail_calendar import evaluate as retail_calendar_evaluate
from reference_coverage import evaluate as reference_coverage_evaluate
from precipitation_spells import evaluate as precipitation_spells_evaluate
from typed_group import evaluate as typed_group_evaluate
from symmetric_inertia import evaluate as symmetric_inertia_evaluate
from typed_lookup import evaluate as typed_lookup_evaluate
from sturm_count import evaluate as sturm_count_evaluate
from rank_agreement import evaluate as rank_agreement_evaluate
from table_window import evaluate as table_window_evaluate
from recurrence import evaluate as recurrence_evaluate
from rebin_bounds import evaluate as rebin_bounds_evaluate
from polynomial_calculus import evaluate as polynomial_calculus_evaluate
from label_csv import export as label_csv_export, read_rows as label_csv_read
from sparse_labels import evaluate as sparse_labels_evaluate
from compatibility import evaluate as compatibility_evaluate
from preimage import evaluate as preimage_evaluate
def abstract_interval_sum(a):return bounded_coverage_result(interval_sum_evaluate(a))
def abstract_polynomial_resultant(a):return bounded_coverage_result(polynomial_resultant_evaluate(a))
def abstract_rational_rank_factorization(a):return bounded_coverage_result(rank_factorization_evaluate(a))
def observed_functional_dependency(a):return bounded_coverage_result(functional_dependency_evaluate(a))
def abstract_rational_convex_hull(a):return bounded_coverage_result(convex_hull_evaluate(a))
def literal_typed_row_sort(a):return bounded_coverage_result(typed_row_sort_evaluate(a))
def abstract_rational_least_squares(a):return bounded_coverage_result(rational_least_squares_evaluate(a))
def static_monthly_civil_recurrence_preview(a):return bounded_coverage_result(monthly_recurrence_evaluate(a))
def abstract_rational_polynomial_squarefree(a):return bounded_coverage_result(squarefree_evaluate(a))
def literal_typed_sparse_unpivot(a):return bounded_coverage_result(typed_unpivot_evaluate(a))
def literal_typed_sparse_pivot(a):return bounded_coverage_result(typed_pivot_evaluate(a))
def abstract_rational_characteristic_polynomial(a):return bounded_coverage_result(characteristic_polynomial_evaluate(a))
def explicit_445_reporting_preview(a):return bounded_coverage_result(retail_calendar_evaluate(a))
def literal_daily_precipitation_spells(a):return bounded_coverage_result(precipitation_spells_evaluate(a))
def literal_bibliography_reference_coverage(a):return bounded_coverage_result(reference_coverage_evaluate(a))
def literal_typed_group_partition(a):return bounded_coverage_result(typed_group_evaluate(a))
def abstract_symmetric_rational_inertia(a):return bounded_coverage_result(symmetric_inertia_evaluate(a))
def literal_typed_lookup_preview(a):return bounded_coverage_result(typed_lookup_evaluate(a))
def abstract_rational_sturm_count(a):return bounded_coverage_result(sturm_count_evaluate(a))
def abstract_absolute_dispersion(a):return bounded_coverage_result(dispersion_evaluate(a))
def abstract_planar_path_signature(a):return bounded_coverage_result(path_signature_evaluate(a))
def literal_grid_coordinates(a):return bounded_coverage_result(grid_coordinates_evaluate(a))
def static_civil_recurrence_preview(a):return bounded_coverage_result(civil_recurrence_preview_evaluate(a))
def abstract_bernstein_midpoint_enclosure(a):return bounded_coverage_result(bernstein_midpoint_evaluate(a))
def abstract_count_table_reference(a):return bounded_coverage_result(count_table_reference_evaluate(a))
def abstract_reference_pair_tolerance(a):return bounded_coverage_result(pair_tolerance_evaluate(a))
def abstract_decimal_representability(a):return bounded_coverage_result(decimal_representation_evaluate(a))
def abstract_sparse_rational_runs(a):
 if type(a) is not dict or set(a)!={"positions"} or type(a["positions"]) is not list or not 1<=len(a["positions"])<=256:raise ValueError("Position schema")
 for r in a["positions"]:
  if type(r) is not dict or set(r)-{"value"}:raise ValueError("Position schema")
  v=r.get("value")
  if v is not None and type(v) not in (str,int,bool):raise ValueError("Bounded literal scalars only")
  if type(v) is str and len(v)>64:raise ValueError("Text too long")
  if type(v) is int and abs(v)>9007199254740991:raise ValueError("Integer too large")
 return bounded_coverage_result(sparse_rational_runs_evaluate(a))
def abstract_signed_linear_contrasts(a):return bounded_coverage_result(linear_contrast_evaluate(a))
def abstract_paired_midrank_agreement(a):return bounded_coverage_result(rank_agreement_evaluate(a))
def abstract_table_window_totals(a):return bounded_coverage_result(table_window_evaluate(a))
def abstract_formal_recurrence(a):return bounded_coverage_result(recurrence_evaluate(a))
def abstract_marginal_rebin_bounds(a):return bounded_coverage_result(rebin_bounds_evaluate(a))
def abstract_polynomial_calculus(a):return bounded_coverage_result(polynomial_calculus_evaluate(a))
def abstract_category_partition(a):return bounded_coverage_result(category_partition_evaluate(a))
def abstract_cdf_distance(a):return bounded_coverage_result(cdf_evaluate(a))
def abstract_piecewise_linear_level_set(a):return bounded_coverage_result(level_set_evaluate(a))
def abstract_rounded_label_coverage(a):
 if type(a) is not dict or type(a.get("items")) is not list or not 1<=len(a["items"])<=64:raise ValueError("Item schema/count")
 def bounded_scalar(v):
  if v is not None and type(v) not in (str,int,bool,float):raise ValueError("Label value must be bounded scalar")
  if type(v) is str and len(v)>128:raise ValueError("Label text exceeds bound")
  if type(v) is int and abs(v)>9007199254740991:raise ValueError("Label integer exceeds exact bound")
  if type(v) is float and not math.isfinite(v):raise ValueError("Label number must be finite")
 for x in a["items"]:
  if type(x) is not dict:raise ValueError("Item schema")
  if "label" not in x:continue
  v=x["label"]
  if type(v) is dict:
   if not set(v)<={"display","places","mode"}:raise ValueError("Label schema")
   for w in v.values():bounded_scalar(w)
  else:bounded_scalar(v)
 return bounded_coverage_result(sparse_labels_evaluate(a))
def abstract_rounded_label_coverage_csv(a):
 r=abstract_rounded_label_coverage(a)
 out=label_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("CSV exceeds bound")
 parsed=label_csv_read(out)
 if len(parsed)!=16+r["declared"] or len(parsed)>80:raise ValueError("Generated CSV mismatch")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"columns":15,"rows":len(parsed),"scope":"Inert canonical typed label CSV; no spreadsheet execution, arbitrary import or actual original inference."})
def abstract_rounded_label_intersection(a):return bounded_coverage_result(compatibility_evaluate(a))
from sparse_diff import evaluate as sparse_diff_evaluate
from rounding import evaluate as diff_rounding_evaluate
from differences import evaluate as diff_evaluate
from sparse_affine import evaluate as sparse_affine_evaluate
from display import evaluate as affine_display_evaluate
from affine import evaluate as affine_evaluate
from binning import evaluate as bin_evaluate
def abstract_difference_coverage(a):
 if type(a) is not dict or type(a.get("items")) is not list:raise ValueError("Item schema")
 for row in a["items"]:
  if type(row) is not dict:raise ValueError("Item schema")
  if "value" not in row:continue
  v=row["value"]
  if v is not None and type(v) not in (str,int,bool,float):raise ValueError("Value must be bounded scalar")
  if type(v) is str and len(v)>128:raise ValueError("Value text exceeds bound")
  if type(v) is int and abs(v)>9007199254740991:raise ValueError("Value integer exceeds exact bound")
  if type(v) is float and not math.isfinite(v):raise ValueError("Value number must be finite")
 return bounded_coverage_result(sparse_diff_evaluate(a))
def abstract_difference_rounding(a):return bounded_coverage_result(diff_rounding_evaluate(a))
def abstract_forward_differences(a):return bounded_coverage_result(diff_evaluate(a))
def abstract_layout_coverage(a):
 if type(a) is not dict or type(a.get("items")) is not list:raise ValueError("Item schema")
 for row in a["items"]:
  if type(row) is not dict:raise ValueError("Item schema")
  for k in ("x","y"):
   if k not in row:continue
   v=row[k]
   if v is not None and type(v) not in (str,int,bool,float):raise ValueError("Coordinate must be a bounded scalar")
   if type(v) is str and len(v)>128:raise ValueError("Coordinate text exceeds bound")
   if type(v) is int and abs(v)>9007199254740991:raise ValueError("Coordinate integer exceeds exact bound")
   if type(v) is float and not math.isfinite(v):raise ValueError("Coordinate number must be finite")
 return bounded_coverage_result(sparse_affine_evaluate(a))
def abstract_layout_display(a):return bounded_coverage_result(affine_display_evaluate(a))
def abstract_layout_affine(a):return bounded_coverage_result(affine_evaluate(a))
def abstract_rational_binning(a):return bounded_coverage_result(bin_evaluate(a))
def abstract_decimal_grid_enclosure(a):return bounded_coverage_result(enclosure_evaluate(a))
def abstract_interval_arithmetic(a):return bounded_coverage_result(interval_evaluate(a))
def abstract_rectangle_union(a):return bounded_coverage_result(rectangle_measure(a))
from score_csv import export as component_csv_export,verify as component_csv_verify
from score_round import evaluate as score_evaluate
from score_coverage import audit as score_audit
from unit_csv import export_csv as unit_csv_export, verify_csv as unit_csv_verify
from pair_units import compare as unit_compare
from unit_coverage import inspect_pairs as unit_inspect
from roadmap_observation import observe as roadmap_observe
from roadmap_csv import export_csv as roadmap_csv_export, verify_csv as roadmap_csv_verify
from study_admission import inspect_runs as admission_inspect
from admission_csv import export_csv as admission_export, verify_csv as admission_verify
from booklet_coverage import cover as booklet_cover
from paired import analyze as paired_analyze
from roadmap import schedule as owner_schedule, gantt as owner_gantt, drawio as owner_drawio
from study_evidence import audit as study_audit
from study_model import assess as study_assess
from deliver import html as study_html, review as study_review
from contracts import SPEC as study_spec, PAIR as study_pair, EVIDENCE as study_evidence_schema, PLAN as study_plan_schema, obj as study_obj
from tag_coverage import cover as tag_cover
from tag_coverage_csv import export_csv as tag_export, verify_csv as tag_verify
from anchored_tag_index import index as tag_index
from booklet_sheet_plan import plan as booklet_plan
from contributor_order_compare import compare as abstract_order
from silent_cue_lanes import pack as silent_lanes
from interval_depth_ledger import total as interval_depth
from rational_linear_system import solve as linear_solve
from workday_milestone_variance import evaluate as workday_variance
from literal_record_reconcile import reconcile as record_reconcile
from literal_typed_xlsx import build as typed_xlsx
from paired_comparison_svg import render as paired_svg
from literal_indent_preview import preview as indent_preview
from weighted_trim import evaluate as trim_eval
from trim_csv import export as trim_export
from rational_dot import rational_dot
from header_paths import header_paths,restore_headers
from schema_drift import compare
from column_order import reorder
from glossary_index import index
from shot_cues import map_cues
from line_endings import split, restore
from typed_transpose import transpose
from milestone_variance import compare as milestone_variance
from integer_apportion import apportion
from citation_order import order as citation_order
from degree_days import compare as degree_days
from plain_pages import paginate
from scalar_runs import encode as runs_encode, decode as runs_decode
from rational_determinant import determinant
from iso_week_dates import convert as iso_week
from rate_integral import integrate as rate_integral
from definition_variants import variants
from literal_range import select as literal_range
from histogram_svg import chart as histogram
from unicode_offsets import convert as unicode_offsets
from multiset_delta import compare as multiset_compare
from revision_audit import audit as revision_audit
from foreign_key_audit import audit as foreign_key_audit
from reconcile import audit as reconcile_claims
from crosswalk import audit as crosswalk_audit
from grid_coverage import coverage as grid_coverage
from interval_ledger import analyze as interval_analysis
from coverage_report import render as coverage_report
from rational_polynomial_gcd import gcd_exact as polynomial_gcd
from business_day_plan import plan as business_plan
from literal_paste_preview import preview as paste_preview
from silent_edit_cues import remap as silent_remap
from rename_fields import rename as field_rename
from date_claim_compare import reconcile as date_claims
from gauge_intervals import audit as gauge_audit
from revision_anchors import reconcile as anchor_reconcile
from logical_pages_html import render as page_html
from sparse_records import encode as sparse_pack,decode as sparse_restore
from shared_workdays import compare as shared_days
from saffron_palette import evaluate as contrast_eval
from saffron_mean_bounds import evaluate as mean_eval
from saffron_date_coverage import evaluate as civil_eval
from saffron_sum_diagnostic import evaluate as sum_diag_eval
from saffron_weighted_influence import evaluate as weighted_inf_eval
from saffron_offset_overlap import evaluate as offset_ov_eval
from saffron_rgba_audit import evaluate as rgba_audit_eval
from saffron_cue_coverage import evaluate as cue_cov_eval
from saffron_rate_duration import evaluate as rate_dur_eval
from saffron_norm_diagnostic import evaluate as norm_eval
from saffron_compact_coverage import compact as compact_eval
from saffron_grid_png import encode as png_eval
from saffron_silent_wav import encode as silence_eval
from direct_adapters import rational_influence as rational_inf_eval, capacity_worksheet as capacity_eval, coverage_roundtrip_csv as coverage_csv_eval
def bounded_coverage_result(r):
 if len(emit(r).encode("utf8"))>524288:raise ValueError("Coverage result exceeds 512 KiB encoded JSON bound")
 return r
def abstract_polynomial_coverage(a):
 if type(a) is not dict or type(a.get("points")) is not list:raise ValueError("Point schema")
 for row in a["points"]:
  if type(row) is not dict:raise ValueError("Point schema")
  for v in row.values():
   if v is not None and type(v) not in (str,int,bool,float):raise ValueError("Point values must be bounded scalars")
   if type(v) is str and len(v)>128:raise ValueError("Point text exceeds limit")
   if type(v) is int and abs(v)>9007199254740991:raise ValueError("Point integer exceeds exact bound")
   if type(v) is float and not math.isfinite(v):raise ValueError("Point number must be finite")
 return bounded_coverage_result(poly_sparse(a))
def abstract_category_count_csv(a):
 abstract_category_count_coverage(a)
 out=histogram_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("CSV exceeds bound")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Literal abstract count coverage ledger; no formula execution, missing-count inference or spreadsheet import."})
def abstract_category_count_coverage(a):
 if type(a) is not dict:raise ValueError("Count schema")
 for side in ("left","right"):
  if type(a.get(side)) is not dict:raise ValueError("Count table schema")
  for v in a[side].values():
   if v is not None and type(v) not in (str,int,bool,float):raise ValueError("Count values must be bounded scalars")
   if type(v) is str and len(v)>128:raise ValueError("Count text exceeds limit")
   if type(v) is int and abs(v)>9007199254740991:raise ValueError("Count integer exceeds exact bound")
   if type(v) is float and not math.isfinite(v):raise ValueError("Count number must be finite")
 return bounded_coverage_result(histogram_coverage(a))
def abstract_category_count_compare(a):
 return bounded_coverage_result(histogram_compare(a))
def abstract_polynomial_csv(a):
 abstract_polynomial_coverage(a)
 out=poly_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("CSV exceeds bound")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Literal abstract polynomial coverage ledger; no forecast, missing-node inference or spreadsheet import."})
def abstract_polynomial_display(a):
 return bounded_coverage_result(poly_display(a))
def abstract_polynomial_interpolation(a):
 return bounded_coverage_result(abstract_interp(a))
def ordinary_craft_csv(a):
 ordinary_craft_coverage(a)
 out=craft_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288 or not craft_csv_verify(a,out):raise ValueError("Craft CSV exceeds bound or differs from canonical result")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Fictional ordinary craft stock data; inert CSV only, no actual procurement or spreadsheet import."})
def ordinary_craft_coverage(a):
 out=craft_batch_audit(a)
 if out["summary"]["known_packs"]>9007199254740991 or any(r["plan"] is not None and r["plan"]["packs"]>9007199254740991 for r in out["items"]):raise ValueError("Pack count exceeds interoperable exact integer bound")
 return bounded_coverage_result(out)
def ordinary_craft_packs(a):
 out=craft_pack_plan(a)
 if out["packs"]>9007199254740991:raise ValueError("Pack count exceeds interoperable exact integer bound")
 return bounded_coverage_result(out)
def synthetic_component_csv(a):
 out=component_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288 or not component_csv_verify(a,out):raise ValueError("Component CSV exceeds bound or differs from canonical result")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Fictional non-personal component data; no grades, formulas, actual spreadsheet or automatic import."})
def synthetic_percentage(a):return bounded_coverage_result(score_evaluate(a))
def synthetic_component_coverage(a):return bounded_coverage_result(score_audit(a))
def study_unit_csv(a):
 out=unit_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("Unit CSV exceeds 512 KiB")
 if not unit_csv_verify(a,out):raise ValueError("Unit CSV not exact")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Typed ordinary paired unit coverage only; no auto-import, actual measurement or external action."})
def study_unit_compare(a):return bounded_coverage_result(unit_compare(a))
def study_unit_coverage(a):return bounded_coverage_result(unit_inspect(a))
def study_roadmap_observation(a):return bounded_coverage_result(roadmap_observe(a))
def study_roadmap_csv(a):
 out=roadmap_csv_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("Roadmap CSV exceeds 512 KiB")
 if not roadmap_csv_verify(a,out):raise ValueError("Roadmap CSV not exact")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Typed caller-reported effort only, not elapsed time, completion or actual calendar."})
def study_admission(a):return bounded_coverage_result(admission_inspect(a))
def study_admission_csv(a):
 out=admission_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("Admission CSV exceeds 512 KiB")
 if not admission_verify(a,out):raise ValueError("Admission CSV not exact")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Verified inert typed summary; no raw values, source authenticity, imputation or import."})
def study_pairs(a):
 if set(a)!={"rows"}:raise ValueError("Expected matched rows")
 return bounded_coverage_result(paired_analyze(a["rows"]))
def study_literal_evidence(a):
 if set(a)!={"sources","claims"}:raise ValueError("Expected supplied pages and claims")
 return bounded_coverage_result({"evidence":study_audit(a["sources"],a["claims"]),"scope":"Literal supplied-source checks only; source authority and interpretation not verified."})
def study_owner_schedule(a):
 plan=owner_schedule(a)
 return bounded_coverage_result({"schedule":plan,"svg":owner_gantt(plan).decode("utf8"),"drawio":owner_drawio(plan).decode("utf8"),"scope":"One owner per workday; feasible heuristic, not guaranteed optimal or external calendar action."})
def study_assess_report(a):
 model=study_assess(a)
 return bounded_coverage_result({"study":model,"html":study_html(model).decode("utf8"),"review_markdown":study_review(model).decode("utf8"),"scope":"Descriptive supplied synthetic or ordinary data only; not an automatic release, financial, medical or safety decision."})
def booklet_coverage(a):return bounded_coverage_result(booklet_cover(a))
def tag_coverage(a):return bounded_coverage_result(tag_cover(a))
def tag_coverage_csv(a):
 out=tag_export(a);raw=out.encode("utf8")
 if len(raw)>524288:raise ValueError("Coverage CSV exceeds 512 KiB")
 if not tag_verify(a,out):raise ValueError("Coverage CSV cannot be verified")
 return bounded_coverage_result({"csv":out,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"Verified inert summary, not original note reconstruction."})
def literal_json_bytes(a):
 if set(a)!={"json_text"} or type(a["json_text"]) is not str:raise ValueError("Expected literal JSON text")
 raw=a["json_text"].encode("utf-8","strict")
 if len(raw)>65536:raise ValueError("Literal JSON byte limit")
 return raw
def weighted_trim(a):return trim_eval(literal_json_bytes(a))
def weighted_trim_csv(a):
 out=trim_export(literal_json_bytes(a))
 return {"csv":out.decode("utf8"),"bytes":len(out),"sha256":hashlib.sha256(out).hexdigest(),"scope":"Exact generated typed receipt, not original row reconstruction."}
def contrast_matrix(a):return contrast_eval(literal_json_bytes(a))
def missing_mean(a):return mean_eval(literal_json_bytes(a))
def civil_coverage(a):return civil_eval(literal_json_bytes(a))
def sum_diag(a):return sum_diag_eval(literal_json_bytes(a))
def weighted_inf(a):return weighted_inf_eval(literal_json_bytes(a))
def offset_ov(a):return offset_ov_eval(literal_json_bytes(a))
def rgba_audit(a):return rgba_audit_eval(literal_json_bytes(a))
def cue_cov(a):return cue_cov_eval(literal_json_bytes(a))
def rate_dur(a):return rate_dur_eval(literal_json_bytes(a))
def norm_diagnostic(a):return norm_eval(literal_json_bytes(a))
def wide_literal_json_bytes(a):
 if set(a)!={"json_text"} or type(a["json_text"]) is not str:raise ValueError("Expected literal JSON text")
 raw=a["json_text"].encode("utf-8","strict")
 if len(raw)>524288:raise ValueError("Literal JSON byte limit")
 return raw
def compact_civil(a):
 out=compact_eval(wide_literal_json_bytes(a))
 return {"compact_json":out.decode("utf-8"),"bytes":len(out),"sha256":hashlib.sha256(out).hexdigest(),"scope":"Structural verification only; source digest label is not authentication."}
def binary_result(out,mime):
 return {"mime_type":mime,"bytes":len(out),"sha256":hashlib.sha256(out).hexdigest(),"base64":base64.b64encode(out).decode("ascii")}
def grid_png(a):return binary_result(png_eval(literal_json_bytes(a)),"image/png")
def silent_wav(a):return binary_result(silence_eval(literal_json_bytes(a)),"audio/wav")
def rational_weighted(a):return rational_inf_eval(literal_json_bytes(a))
def civil_capacity(a):return capacity_eval(wide_literal_json_bytes(a))
def civil_csv(a):
 out=coverage_csv_eval(wide_literal_json_bytes(a))
 return {"csv":out.decode("utf-8"),"bytes":len(out),"sha256":hashlib.sha256(out).hexdigest(),"scope":"Verified typed roundtrip, source digest label is not authentication."}
def grid_observations(a):
 if set(a)!={"start","end","step_seconds","observations"}:raise ValueError("Invalid grid")
 return grid_coverage(**a)
def interval_observations(a):
 if set(a)!={"window","intervals"}:raise ValueError("Invalid interval ledger")
 return interval_analysis(**a)
def render_coverage(a):
 if set(a)!={"grid","interval"}:raise ValueError("Invalid coverage receipts")
 return coverage_report(**a)
def portable_crosswalk(a):
 if set(a)!={"source_vocab","target_vocab","selected_version","cardinality","edges"}:raise ValueError("Invalid crosswalk")
 # This gateway accepts portable exact integers only. Source normalizes signed real zero.
 for k in ("source_vocab","target_vocab","edges"):
  if type(a[k]) is not list:raise ValueError("Invalid crosswalk rows")
 vals=a["source_vocab"]+a["target_vocab"]
 for e in a["edges"]:
  if type(e) is not dict or set(e)!={"source","target","version"}:raise ValueError("Invalid edge")
  vals.extend((e["source"],e["target"]))
 if any(type(v) is int and abs(v)>9007199254740991 for v in vals):raise ValueError("Portable integer limit")
 return crosswalk_audit(a)
def keyed_multiset(a):
 if set(a)!={"before","after","key_fields"}:raise ValueError("Invalid snapshots")
 return multiset_compare(a["before"],a["after"],a["key_fields"])
def revision_sequence(a):
 if set(a) not in ({"events"},{"events","windows"}) or ("windows" in a and a["windows"] is None):raise ValueError("Invalid revision observations")
 return revision_audit(**a)
def foreign_key(a):
 if set(a)!={"parents","children","parent_keys","child_keys"}:raise ValueError("Invalid relation observations")
 return foreign_key_audit(**a)
def scalar_encode(a):
 if set(a)!={"values"}:raise ValueError("Invalid scalar values")
 return runs_encode(a["values"])
def scalar_decode(a):
 if set(a)!={"length","runs"}:raise ValueError("Invalid scalar runs")
 return runs_decode(a["length"],a["runs"])
def split_lines(a):
 if set(a)!={"text"}:raise ValueError("Invalid line input")
 return split(a["text"])
def restore_lines(a):
 if set(a)!={"rows"}:raise ValueError("Invalid line rows")
 return restore(a["rows"])
def compare_rows(a):
 if type(a) is not dict or set(a)!={"before","after"}:raise ValueError("Invalid comparison input")
 return compare(a["before"],a["after"])
def obj(properties):
 return {"type":"object","properties":properties,"required":list(properties),"additionalProperties":False}
def array(items,minimum=0,maximum=1000):
 return {"type":"array","items":items,"minItems":minimum,"maxItems":maximum}
label={"type":["string","null"],"maxLength":128}
policy={"type":"string","enum":["literal","carry_horizontal_missing"]}
fraction=array({"type":"string","maxLength":11},2,2)
column=obj({"id":{"type":"string"},"raw":array(label,1,4),"effective":array(label,1,4)})
row={"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"]}}
scalar={"type":["string","number","boolean","null"]}
pos={"type":"integer","minimum":0,"maximum":63}
shot=obj({"id":{"type":"string","maxLength":64},"start_ms":{"type":"integer","minimum":0,"maximum":86400000},"end_ms":{"type":"integer","minimum":0,"maximum":86400000}})
cue=obj({**shot["properties"],"text":{"type":"string","maxLength":1024}})
line=obj({"text":{"type":"string","maxLength":65536},"ending":{"type":"string","enum":["CRLF","CR","LF","NEL","LS","PS","NONE"]}})
note=obj({"label":{"type":"string","maxLength":128},"text":{"type":"string","maxLength":8192}})
dim={"type":"integer","minimum":0,"maximum":128}
units={"type":"integer","minimum":0,"maximum":1000000000}
date={"type":["string","null"],"maxLength":10}
milestone=obj({"id":{"type":"string","maxLength":128},"baseline":date,"revised":date})
bibrecord=obj({"id":{"type":"string","maxLength":128},"title":{"type":"string","maxLength":512},"year":{"type":["integer","null"],"minimum":1,"maximum":9999}})
bibsection=obj({"label":{"type":"string","maxLength":128},"citations":array({"type":"string","maxLength":128},0,128)})
temp={"type":"integer","minimum":-100000,"maximum":100000}
day_record=obj({"date":{"type":"string","maxLength":10},"min_millicelsius":temp,"max_millicelsius":temp})
plain_section=obj({"heading":{"type":"string","maxLength":240},"lines":array({"type":"string","maxLength":240},1,512)})
utc_second={"type":"string","maxLength":20,"pattern":"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$"}
endpoint={"type":"integer","minimum":-2147483648,"maximum":2147483647}
receipt={"type":"object","description":"Exact unmodified receipt from the corresponding fixed local coverage operation."}
rational_coeff=array({"type":"string","maxLength":9},2,2)
field_label={"type":"string","maxLength":256}
bounded_grid=array(array(scalar,1,128),1,256)
business_date={"type":"string","maxLength":10}
business_task=obj({"id":{"type":"string","maxLength":48},"days":{"type":"integer","minimum":1,"maximum":3660},"predecessors":array({"type":"string","maxLength":48},0,128)})
cut=obj({"id":{"type":"string","maxLength":64},"start_ms":{"type":"integer","minimum":0,"maximum":86400000},"end_ms":{"type":"integer","minimum":0,"maximum":86400000}})
compact_json=obj({"json_text":{"type":"string","maxLength":524288,"description":"Literal JSON text, maximum 524288 UTF-8 bytes, outer transport maximum 1 MiB. No paths or commands."}})
literal_json=obj({"json_text":{"type":"string","maxLength":65536,"description":"Literal JSON payload, UTF-8 byte limit 65536; no paths, files or commands."}})
rational_pair_int=array({"type":"integer","minimum":-1000000,"maximum":1000000},2,2)
calendar_date={"type":"string","pattern":"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}
milestone_dates=obj({"id":{"type":"string","maxLength":48},"baseline":calendar_date,"revised":calendar_date})
literal_scalar={"type":["null","boolean","integer","string"],"maximum":9007199254740991,"minimum":-9007199254740991,"maxLength":1024}
literal_record={"type":"object","maxProperties":128,"additionalProperties":literal_scalar}
xlsx_kind={"type":"string","enum":["null","boolean","integer","decimal","text"]}
xlsx_cell=obj({"type":xlsx_kind,"value":{"type":["null","boolean","integer","string"],"maximum":999999999999999,"minimum":-999999999999999,"maxLength":256}})
chart_row=obj({"label":{"type":"string","maxLength":20},"before":{"type":"integer","minimum":-1000000,"maximum":1000000},"after":{"type":"integer","minimum":-1000000,"maximum":1000000}})
abstract_id={"type":"string","maxLength":64}
abstract_claim=obj({"work":abstract_id,"source":abstract_id,"scope":{"type":"string","enum":["complete","partial","unknown"]},"contributors":{"type":["array","null"],"items":abstract_id,"maxItems":128}})
lane_cue=obj({"id":{"type":"string","maxLength":48},"start":{"type":"integer","minimum":0,"maximum":1000000},"end":{"type":"integer","minimum":1,"maximum":1000000},"text":{"type":"string","maxLength":1024}})
depth_interval=obj({"id":{"type":"string","maxLength":48},"series":{"type":"string","maxLength":48},"start":{"type":"integer","minimum":0,"maximum":31536000},"end":{"type":"integer","minimum":1,"maximum":31536000},"unit":{"type":"string","enum":["mm","in"]},"depth":{"type":["string","null"],"maxLength":16}})
tag_anchor=obj({"tag":{"type":"string","maxLength":64},"start":{"type":"integer","minimum":0,"maximum":8192},"end":{"type":"integer","minimum":1,"maximum":8192},"quote":{"type":"string","maxLength":256}})
anchored_note=obj({"id":{"type":"string","maxLength":48},"text":{"type":"string","maxLength":8192},"sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"tags":array(tag_anchor,0,64)})
score_policy={"threshold_percent":{"type":"string","maxLength":16},"places":{"type":"integer","minimum":0,"maximum":6},"mode":{"type":"string","enum":["half_even","half_up"]}}
score_id={"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"}
score_max={"type":"integer","minimum":1,"maximum":10**12}
OPS={
 "math.rational_dot_exact":(rational_dot,"Compute an exact bounded fraction dot product.",obj({"left":array(fraction,1,32),"right":array(fraction,1,32)})),
 "data.header_paths":(header_paths,"Preserve literal multi-row header paths and explicit horizontal carry.",obj({"headers":array(array(label,1,64),1,4),"policy":policy})),
 "data.restore_headers":(restore_headers,"Restore original headers from verified positional metadata.",obj({"policy":policy,"header_rows":{"type":"integer","minimum":1,"maximum":4},"column_count":{"type":"integer","minimum":1,"maximum":64},"columns":array(column,1,64)})),
 "data.observed_schema_drift":(compare_rows,"Compare two observed scalar-record snapshots, without emitting values.",obj({"before":array(row),"after":array(row)})),
 "data.reorder_columns":(reorder,"Reorder positional scalar table columns and return inverse order.",obj({"rows":array(array(scalar,1,64),0,256),"order":array(pos,1,64)})),
 "text.glossary_concordance":(index,"Index literal terms in supplied labeled notes.",obj({"notes":array(note,1,64),"terms":array({"type":"string","maxLength":64},1,64)})),
 "media.silent_shot_cues":(map_cues,"Map original silent cues to contiguous shot-local times.",obj({"shots":array(shot,1,128),"cues":array(cue,0,512)})),
 "text.split_line_endings":(split_lines,"Preserve original line endings and provide normalized LF preview.",obj({"text":{"type":"string","maxLength":65536}})),
 "text.restore_line_endings":(restore_lines,"Restore exact text from canonical line records.",obj({"rows":array(line,1,4096)})),
 "data.typed_transpose":(transpose,"Transpose a typed positional table preserving explicit dimensions.",obj({"row_count":dim,"column_count":dim,"rows":array(array(scalar,0,128),0,128)})),
 "project.milestone_variance":(milestone_variance,"Compare supplied baseline and revised calendar dates.",obj({"milestones":array(milestone,1,512)})),
 "math.integer_apportion":(apportion,"Allocate indivisible units using exact largest remainders.",obj({"units":units,"weights":array(units,1,128)})),
 "research.citation_order":(citation_order,"Number explicit caller-supplied citations by first occurrence.",obj({"records":array(bibrecord,1,256),"sections":array(bibsection,1,128)})),
 "science.degree_days":(degree_days,"Aggregate supplied daily min/max midpoint degree-days exactly.",obj({"base_millicelsius":temp,"days":array(day_record,1,366)})),
 "doc.plain_pages":(paginate,"Paginate supplied prewrapped plain text keeping headings with content.",obj({"lines_per_page":{"type":"integer","minimum":2,"maximum":120},"sections":array(plain_section,1,128)})),
 "data.scalar_runs_encode":(scalar_encode,"Encode consecutive identical typed scalar values as canonical runs.",obj({"values":array(scalar,0,4096)})),
 "data.scalar_runs_decode":(scalar_decode,"Restore bounded scalar values from canonical runs.",obj({"length":{"type":"integer","minimum":0,"maximum":4096},"runs":array(obj({"value":scalar,"count":{"type":"integer","minimum":1,"maximum":4096}}),0,4096)})),
 "math.rational_determinant":(determinant,"Compute exact determinant of a square matrix of rational pairs.",obj({"matrix":array(array(fraction,1,8),1,8)})),
 "calendar.iso_week_convert":(iso_week,"Convert a Gregorian date to ISO week date or the reverse.",{"type":"object","oneOf":[obj({"date":{"type":"string","maxLength":10}}),obj({"iso_year":{"type":"integer","minimum":1,"maximum":9999},"iso_week":{"type":"integer","minimum":1,"maximum":53},"iso_weekday":{"type":"integer","minimum":1,"maximum":7}})]}),
 "science.observed_rate_integral":(rate_integral,"Integrate supplied nonnegative mL/s samples without extrapolating gaps.",obj({"max_gap_seconds":{"type":"integer","minimum":1,"maximum":86400},"samples":array(obj({"second":{"type":"integer","minimum":0,"maximum":31536000},"rate_ml_s":{"type":["integer","null"],"minimum":0,"maximum":1000000}}),2,1000)})),
 "text.definition_variants":(variants,"Group exact caller-supplied literal definitions and source labels.",obj({"records":array(obj({"term":{"type":"string","maxLength":128},"definition":{"type":"string","maxLength":2048},"source_label":{"type":"string","maxLength":128}}),1,512)})),
 "data.literal_a1_range":(literal_range,"Select an explicit rectangle of supplied literal typed cells.",obj({"rows":array(array(scalar,1,128),1,256),"start":{"type":"string","maxLength":5},"end":{"type":"string","maxLength":5}})),
 "chart.integer_histogram_svg":(histogram,"Create exact integer counts and an editable labeled SVG histogram.",obj({"title":{"type":"string","maxLength":80},"minimum":{"type":"integer","minimum":-1000000,"maximum":1000000},"maximum":{"type":"integer","minimum":-1000000,"maximum":1000000},"bins":{"type":"integer","minimum":1,"maximum":24},"values":array({"type":"integer","minimum":-1000000000,"maximum":1000000000},0,4096)})),
 "text.unicode_offsets":(unicode_offsets,"Translate exact Unicode scalar boundaries between codepoint, UTF-8 and UTF-16 units.",obj({"text":{"type":"string","maxLength":65536},"unit":{"type":"string","enum":["codepoint","utf8_byte","utf16_unit"]},"offsets":array({"type":"integer","minimum":0},0,4096)})),
 "data.keyed_multiset_delta":(keyed_multiset,"Compare supplied typed record snapshots, retaining duplicate ambiguity.",obj({"before":array(row,0,1000),"after":array(row,0,1000),"key_fields":array({"type":"string","maxLength":128},1,8)})),
 "data.foreign_key_audit":(foreign_key,"Report exact typed parent-child integrity and ambiguous duplicates without joining data.",obj({"parents":array({**row,"maxProperties":64},0,10000),"children":array({**row,"maxProperties":64},0,10000),"parent_keys":array({"type":"string","maxLength":256},1,16),"child_keys":array({"type":"string","maxLength":256},1,16)})),
 "data.revision_sequence_audit":(revision_sequence,"Report missing and conflicting supplied revision observations without inferring continuity.",{"type":"object","properties":{"events":array(obj({"entity_id":{"type":"string","maxLength":256},"sequence":{"type":"integer","minimum":1,"maximum":9007199254740991},"revision_id":{"type":"string","maxLength":256},"payload_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"}}),0,10000),"windows":array(obj({"entity_id":{"type":"string","maxLength":256},"start":{"type":"integer","minimum":1,"maximum":9007199254740991},"end":{"type":"integer","minimum":1,"maximum":9007199254740991}}),0,10000)},"required":["events"],"additionalProperties":False}),
 "science.measurement_claim_reconcile":(reconcile_claims,"Compare supplied exact decimal measurement claims only within matching unit/time context.",obj({"tolerance":{"type":"string","maxLength":66},"claims":array(obj({"measurement_id":{"type":"string","maxLength":128},"window_start":{"type":"string","maxLength":20},"window_end":{"type":"string","maxLength":20},"unit":{"type":"string","maxLength":128},"source_id":{"type":"string","maxLength":128},"revision_id":{"type":"string","maxLength":128},"value":{"type":"string","maxLength":66}}),0,2000)})),
 "data.category_crosswalk_audit":(portable_crosswalk,"Audit explicit mapping version and cardinality; normalizes signed real zero. No inferred mappings.",obj({"source_vocab":array({"type":["string","number","boolean"]},0,1000),"target_vocab":array({"type":["string","number","boolean"]},0,1000),"selected_version":{"type":"string","maxLength":512},"cardinality":{"type":"string","enum":["one_to_one","many_to_one"]},"edges":array(obj({"source":{"type":["string","number","boolean"]},"target":{"type":["string","number","boolean"]},"version":{"type":"string","maxLength":512}}),0,10000)})),
 "data.utc_grid_coverage":(grid_observations,"Count supplied UTC observations on an explicit half-open second grid; distinguish missing, duplicate, off-grid and outside.",obj({"start":utc_second,"end":utc_second,"step_seconds":{"type":"integer","minimum":1,"maximum":31622400},"observations":array(utc_second,0,20000)})),
 "data.interval_coverage_ledger":(interval_observations,"Compute exact gap, union and overlap from supplied integer intervals, without external monitoring.",obj({"window":array(endpoint,2,2),"intervals":array(obj({"id":{"type":"string","maxLength":128},"start":endpoint,"end":endpoint}),0,2000)})),
 "doc.coverage_report":(render_coverage,"Reconcile exact UTC grid and interval receipts, then return static HTML and text with hashes. No external completeness claim.",obj({"grid":receipt,"interval":receipt})),
 "math.rational_polynomial_gcd":(polynomial_gcd,"Find exact rational polynomial common factor and quotient witnesses (ascending coefficients).",obj({"left":array(rational_coeff,1,9),"right":array(rational_coeff,1,9)})),
 "project.business_day_plan":(business_plan,"Plan precedence-only tasks on supplied working dates and return editable CSV.",obj({"start":business_date,"end":business_date,"workweek":array({"type":"integer","minimum":1,"maximum":7},1,7),"holidays":array(business_date,0,3660),"tasks":array(business_task,1,128)})),
 "data.literal_paste_preview":(paste_preview,"Preview literal grid replacement after exact expected-cell match; return inverse.",obj({"rows":bounded_grid,"anchor":{"type":"string","maxLength":5},"expected":bounded_grid,"replacement":bounded_grid})),
 "media.silent_edit_cues":(silent_remap,"Map supplied silent cue metadata through explicitly selected reordered source clips.",obj({"clips":array(cut,1,128),"cues":array(obj({**cut["properties"],"text":{"type":"string","maxLength":1024}}),0,512)})),
 "data.rename_fields_exact":(field_rename,"Simultaneously rename literal scalar fields with inverse mapping; no overwrite.",obj({"rows":array(row,0,1000),"mapping":array(array(field_label,2,2),1,128)})),
 "research.publication_date_claim_compare":(date_claims,"Compare literal partial date claims by supplied identity/event and preserve uncertainty.",obj({"claims":array(obj({"identity":field_label,"event":field_label,"source":field_label,"date":{"type":["string","null"],"maxLength":10}}),1,1024)})),
 "science.gauge_increment_ledger":(gauge_audit,"Measure supplied cumulative gauge increments only within valid same-epoch observations.",obj({"samples":array(obj({"second":{"type":"integer","minimum":0,"maximum":315360000},"epoch":{"type":"string","maxLength":64},"cumulative_micrometres":{"type":["integer","null"],"minimum":0,"maximum":1000000000}}),2,4096),"max_gap_seconds":{"type":"integer","minimum":1,"maximum":86400}})),
 "text.revision_anchors":(anchor_reconcile,"Compare exact prior-revision anchors with supplied current text, retaining ambiguity.",obj({"previous":{"type":"string","maxLength":262144},"current":{"type":"string","maxLength":262144},"previous_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"anchors":array(obj({"id":{"type":"string","maxLength":64},"start":{"type":"integer","minimum":0},"end":{"type":"integer","minimum":1},"quote":{"type":"string","maxLength":4096}}),0,256)})),
 "doc.logical_pages_html":(page_html,"Render internally consistent logical pagination receipt as static editable HTML; physical fit unverified.",obj({"title":{"type":"string","maxLength":240},"receipt":{"type":"object","description":"Exact output from doc.plain_pages"}})),
 "data.sparse_records_pack":(sparse_pack,"Pack supplied scalar records into ordered fields and explicit presence masks.",obj({"columns":array({"type":"string","maxLength":128},1,64),"rows":array({"type":"object","maxProperties":64,"additionalProperties":{"type":["string","number","boolean","null"]}},0,256)})),
 "data.sparse_records_restore":(sparse_restore,"Restore supplied sparse records without turning absent fields into nulls.",obj({"columns":array({"type":"string","maxLength":128},1,64),"records":array(obj({"present":{"type":"string","maxLength":64,"pattern":"^[01]+$"},"values":array(scalar,0,64)}),0,256)})),
 "calendar.shared_project_days":(shared_days,"Compare explicit abstract project calendars and return shared workdays and an editable CSV.",obj({"start":business_date,"end":business_date,"calendars":array(obj({"id":{"type":"string","maxLength":48,"pattern":"^[A-Za-z][A-Za-z0-9_-]*$"},"weekdays":array({"type":"integer","minimum":1,"maximum":7},0,7),"open":array(business_date,0,366),"closed":array(business_date,0,366)}),2,16)})),
 "design.opaque_contrast_matrix":(contrast_matrix,"Evaluate caller-supplied opaque sRGB token pairs and thresholds. No accessibility certification.",literal_json),
 "data.missing_mean_bounds":(missing_mean,"Compute exact conditional mean bounds from supplied decimal JSON text; no imputation or inference beyond caller bounds.",literal_json),
 "project.civil_date_coverage":(civil_coverage,"Segment supplied half-open Gregorian date spans and count covered, overlapping and uncovered civil days.",literal_json),
 "math.decimal_sum_diagnostic":(sum_diag,"Compare exact supplied decimal sum against binary conversion and arithmetic error.",literal_json),
 "math.weighted_mean_influence":(weighted_inf,"Compute exact nonnegative weight shares, weighted mean and leave-one-out influence.",literal_json),
 "calendar.explicit_offset_overlap":(offset_ov,"Compare two explicit-offset half-open UTC intervals; no timezone rules inferred.",literal_json),
 "design.rgba_grid_audit":(rgba_audit,"Audit caller-supplied small literal RGBA grid, palette and alpha bounds; no file decoding.",literal_json),
 "media.silent_cue_coverage":(cue_cov,"Count covered, overlapping and uncovered frame spans for supplied silent cue metadata.",literal_json),
 "science.exact_rate_duration":(rate_dur,"Reconcile provided signed piecewise constant ordinary rates and positive durations in matching units.",literal_json),
 "math.euclidean_norm_diagnostic":(norm_diagnostic,"Compare exact squared norm with naive and stable float results; bounded numeric input.",literal_json),
 "data.compact_civil_coverage_receipt":(compact_civil,"Validate and compact a literal civil date coverage receipt. Digest label is not authentication.",compact_json),
 "design.literal_rgba_png":(grid_png,"Encode supplied original bounded RGBA pixels as a lossless PNG returned as base64.",literal_json),
 "media.original_silent_pcm_wav":(silent_wav,"Generate bounded original silent PCM WAV returned as base64; no music or recordings.",literal_json),
 "math.exact_weighted_trim":(weighted_trim,"Compute descriptive exact weighted tail trim and winsorized mean from supplied ordinary measurements.",literal_json),
 "data.weighted_trim_csv_roundtrip":(weighted_trim_csv,"Return an inert typed CSV of exact weighted trim receipt after roundtrip validation.",literal_json),
 "math.rational_weighted_influence":(rational_weighted,"Exact weighted influence with explicit integer fractions or decimal strings, bounded scale.",literal_json),
 "project.civil_coverage_capacity":(civil_capacity,"Validated literal civil coverage worksheet, assignment-days and exact active-count statistics.",compact_json),
 "data.civil_coverage_csv_roundtrip":(civil_csv,"Produce bounded inert coverage CSV only after exact typed roundtrip validation.",compact_json),
 "math.rational_linear_system":(linear_solve,"Solve a bounded square rational linear system; report unique, non-unique or inconsistent with exact residual.",obj({"matrix":array(array(rational_pair_int,1,8),1,8),"rhs":array(rational_pair_int,1,8)})),
 "project.workday_milestone_variance":(workday_variance,"Compare explicit milestone dates on a caller-supplied work calendar, with signed civil/workday variance and CSV.",obj({"start":calendar_date,"end":calendar_date,"weekdays":array({"type":"integer","minimum":1,"maximum":7},1,7),"holidays":array(calendar_date,0,3661),"milestones":array(milestone_dates,1,512)})),
 "data.literal_record_reconcile":(record_reconcile,"Reconcile two supplied scalar records, preserving conflicting values and distinguishing absent from null.",obj({"left":literal_record,"right":literal_record})),
 "doc.literal_typed_xlsx":(typed_xlsx,"Create an original bounded literal XLSX with parallel type grid, no executable formulas; returns base64.",obj({"rows":array(array(xlsx_cell,1,32),1,128)})),
 "chart.paired_comparison_svg":(paired_svg,"Generate an original static paired comparison SVG from bounded integer measurements.",obj({"title":{"type":"string","maxLength":60},"before_label":{"type":"string","maxLength":16},"after_label":{"type":"string","maxLength":16},"rows":array(chart_row,1,20)})),
 "text.literal_indent_preview":(indent_preview,"Preview leading ASCII tab expansion with reversible codepoint offsets, without editing files.",obj({"text":{"type":"string","maxLength":16384},"tab_width":{"type":"integer","minimum":1,"maximum":16}})),
 "research.abstract_order_compare":(abstract_order,"Compare two supplied abstract ordered label claims; no identity inference or factual attribution.",obj({"left":abstract_claim,"right":abstract_claim})),
 "media.silent_cue_lanes":(silent_lanes,"Place supplied original silent cue metadata in minimal nonoverlapping lanes; timing CSV only.",obj({"duration_frames":{"type":"integer","minimum":1,"maximum":1000000},"cues":array(lane_cue,0,512)})),
 "science.observed_interval_depth":(interval_depth,"Sum supplied nonoverlapping observed depth intervals, explicit mm/in units; no extrapolation or prediction.",obj({"start_second":{"type":"integer","minimum":0,"maximum":31536000},"end_second":{"type":"integer","minimum":1,"maximum":31536000},"series":{"type":"string","maxLength":48},"intervals":array(depth_interval,0,1024)})),
 "text.literal_anchored_tag_index":(tag_index,"Index caller-labeled literal source anchors and note-level cooccurrences; no fact, relationship or identity inference.",obj({"notes":array(anchored_note,1,64)})),
 "doc.logical_booklet_sheet_plan":(booklet_plan,"Create an original logical left-bound booklet placement plan with editable CSV and static HTML; no physical print settings.",obj({"title":{"type":"string","maxLength":120},"pages":{"type":"integer","minimum":1,"maximum":256}})),
 "text.literal_tag_coverage":(tag_coverage,"Create a bounded coverage matrix of caller-supplied literal tag anchors; zero means no supplied anchor, not topic absence.",obj({"notes":array(anchored_note,1,64)})),
 "data.literal_tag_coverage_csv":(tag_coverage_csv,"Generate and verify bounded inert long-form tag coverage CSV; refuse outputs exceeding 512 KiB rather than truncate.",obj({"notes":array(anchored_note,1,64)})),
 "study.paired_measurements":(study_pairs,"Compare supplied matched ordinary measurements; descriptive paired statistics, exact sign probability, sensitivity and explicit assumptions.",study_obj({"rows":array(study_pair,2,500)})),
 "study.literal_page_evidence":(study_literal_evidence,"Match caller-supplied quotations to pages and locate ambiguity and literal ratios; no verification of source authority.",study_obj(study_evidence_schema)),
 "study.owner_workday_schedule":(study_owner_schedule,"Plan supplied ordinary project tasks with owner availability and holidays, generating a static SVG and editable draw.io XML.",study_plan_schema),
 "study.assess_report":(study_assess_report,"Build a static offline matched-study HTML and Markdown review, with optional supplied citations and owner-constrained plan; no autonomous decisions.",study_spec),
 "doc.logical_booklet_coverage":(booklet_coverage,"Annotate a logical booklet sheet plan with exact supplied text digests, missing, null, empty, whitespace and original-page coverage; not physical PDF or print.",obj({"title":{"type":"string","maxLength":120},"pages":{"type":"integer","minimum":1,"maximum":256},"records":array(obj({"page":{"type":"integer","minimum":1,"maximum":256},"text":{"type":["string","null"],"maxLength":8192},"sha256":{"type":["string","null"],"maxLength":64}}),0,256)})),
 "study.paired_run_admission":(study_admission,"Preflight caller-supplied measurement records by exact ID, distinguishing absent, null, malformed, precision loss and valid; no automatic import.",study_obj({"before":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"value":{}},("value",)),0,500),"after":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"value":{}},("value",)),0,500)})),
 "data.paired_run_admission_csv":(study_admission_csv,"Generate an inert exact typed CSV of the paired-run admission diagnostic, with content hashes only and a bounded result.",study_obj({"before":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"value":{}},("value",)),0,500),"after":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"value":{}},("value",)),0,500)})),
 "study.roadmap_observation":(study_roadmap_observation,"Compare caller-reported effort to a bounded date-only model, preserve absent, null, invalid, zero and positive values; not an actual schedule or owner identity.",study_obj({"plan":study_plan_schema,"observations":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,24}$"},"reported_days":{}},("reported_days",)),0,40)})),
 "data.roadmap_observation_csv":(study_roadmap_csv,"Export an inert typed CSV summary of caller-reported roadmap effort, explicit unknowns and exact digest.",study_obj({"plan":study_plan_schema,"observations":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,24}$"},"reported_days":{}},("reported_days",)),0,40)})),
 "science.paired_ordinary_unit_compare":(study_unit_compare,"Compare two explicit ordinary compatible quantities using exact rational conversion and signed delta; separate absolute and difference temperatures, display eligibility only.",study_obj({"dimension":{"type":"string","enum":["length","mass","duration","temperature_absolute","temperature_difference"]},"before":study_obj({"value":{"type":"string","maxLength":48},"unit":{"type":"string","maxLength":16}}),"after":study_obj({"value":{"type":"string","maxLength":48},"unit":{"type":"string","maxLength":16}})})),
 "science.paired_unit_coverage":(study_unit_coverage,"Diagnose bounded explicit ordinary paired quantity coverage and exact comparable deltas; retain incomplete, invalid, exact-only and display-eligible pairs.",study_obj({"dimension":{"type":"string","enum":["length","mass","duration","temperature_absolute","temperature_difference"]},"pairs":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"before":{},"after":{}},("before","after")),0,500)})),
 "data.paired_unit_coverage_csv":(study_unit_csv,"Export a typed inert CSV of explicit ordinary paired-unit coverage including exact rational strings, unknowns and receipt digest.",study_obj({"dimension":{"type":"string","enum":["length","mass","duration","temperature_absolute","temperature_difference"]},"pairs":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"before":{},"after":{}},("before","after")),0,500)})),
 "math.synthetic_percentage_threshold":(synthetic_percentage,"Compare exact synthetic component-completion percentage with explicit display rounding; not a real grade or person score.",obj({"earned":{"type":"integer","minimum":0,"maximum":10**12},"maximum":score_max,**score_policy})),
 "math.synthetic_weighted_component_coverage":(synthetic_component_coverage,"Compute exact observed-weight coverage and mathematical bounds for fictional non-personal components; unknown is not zero, no real grading or prediction.",obj({"items":array(obj({"id":score_id,"maximum":score_max,"weight":{"type":"integer","minimum":1,"maximum":10**9}}),0,500),"observations":array(study_obj({"id":score_id,"earned":{}},("earned",)),0,500),**score_policy})),
 "data.synthetic_weighted_component_csv":(synthetic_component_csv,"Export bounded canonical inert CSV of fictional component coverage; exact percentages, missing values and display policies, no actual grades or import.",obj({"items":array(obj({"id":score_id,"maximum":score_max,"weight":{"type":"integer","minimum":1,"maximum":10**9}}),0,500),"observations":array(study_obj({"id":score_id,"earned":{}},("earned",)),0,500),**score_policy})),
 "math.ordinary_craft_pack_count":(ordinary_craft_packs,"Exact minimal packs and remainder for supplied same-unit ordinary craft supplies; exact interoperable pack count bound; no buying, material advice, unit inference or regulated use.",obj({"per_batch":{"type":"string","maxLength":61},"batches":{"type":"integer","minimum":0,"maximum":100000},"available":{"type":"string","maxLength":61},"pack_size":{"type":"string","maxLength":61}})),
 "math.ordinary_craft_pack_coverage":(ordinary_craft_coverage,"Exact coverage of supplied ordinary craft pack plans and known stock; unknown is not zero; no purchase, sourcing, regulated material or external action.",obj({"batches":{"type":"integer","minimum":0,"maximum":100000},"items":array(obj({"id":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"unit":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"per_batch":{"type":"string","maxLength":61},"pack_size":{"type":"string","maxLength":61}}),0,500),"stock":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"unit":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"available":{}},("available",)),0,500)})),
 "data.ordinary_craft_pack_coverage_csv":(ordinary_craft_csv,"Export bounded inert UTF-8 CRLF CSV of supplied ordinary craft stock coverage; raw values remain literal typed JSON, no purchases or spreadsheet import.",obj({"batches":{"type":"integer","minimum":0,"maximum":100000},"items":array(obj({"id":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"unit":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"per_batch":{"type":"string","maxLength":61},"pack_size":{"type":"string","maxLength":61}}),0,500),"stock":array(study_obj({"id":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"unit":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"},"available":{}},("available",)),0,500)})),
 "math.abstract_polynomial_interpolation":(abstract_polynomial_interpolation,"Exact Newton polynomial interpolation of 2 to 12 supplied abstract rational nodes; queries outside declared interval return null. No forecasting, physical models or causal claims.",obj({"points":array(obj({"x":{"type":"string","maxLength":50},"y":{"type":"string","maxLength":50}}),2,12),"queries":array({"type":"string","maxLength":50},0,64)})),
 "math.abstract_polynomial_display":(abstract_polynomial_display,"Exact decimal display and signed residual of supplied abstract polynomial interpolation values; no extrapolation, forecasts or physical-model accuracy claim.",obj({"data":obj({"points":array(obj({"x":{"type":"string","maxLength":50},"y":{"type":"string","maxLength":50}}),2,12),"queries":array({"type":"string","maxLength":50},0,64)}),"digits":{"type":"integer","minimum":0,"maximum":18},"mode":{"type":"string","enum":["half_even","half_up"]},"tolerance":{"type":"string","maxLength":50}})),
 "math.abstract_polynomial_coverage":(abstract_polynomial_coverage,"Audit supplied sparse abstract rational nodes with typed unknowns. Known subset is separate; full polynomial stays null when incomplete. No prediction or extrapolation.",obj({"points":array(study_obj({"x":{"type":["string","number","boolean","null"],"maxLength":128},"y":{"type":["string","number","boolean","null"],"maxLength":128}},("x","y")),2,12),"queries":array({"type":"string","maxLength":50},0,64)})),
 "data.abstract_polynomial_coverage_csv":(abstract_polynomial_csv,"Export literal CSV of supplied sparse abstract nodes, typed states and known-subset queries; no formula execution.",obj({"points":array(study_obj({"x":{"type":["string","number","boolean","null"],"maxLength":128},"y":{"type":["string","number","boolean","null"],"maxLength":128}},("x","y")),2,12),"queries":array({"type":"string","maxLength":50},0,64)})),
 "math.abstract_category_count_compare":(abstract_category_count_compare,"Compare complete aligned abstract count tables; exact raw overlap, Jaccard and normalized share differences; no inference.",obj({"categories":array({"type":"string","maxLength":32},1,128),"left":{"type":"object","maxProperties":128,"additionalProperties":{"type":"string","maxLength":24}},"right":{"type":"object","maxProperties":128,"additionalProperties":{"type":"string","maxLength":24}}})),
 "math.abstract_category_count_coverage":(abstract_category_count_coverage,"Audit declared sparse abstract count tables with typed unknowns; paired known subset separately normalized, full remains null unless complete. No inference.",obj({"categories":array({"type":"string","maxLength":32},1,128),"left":{"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"],"maxLength":128}},"right":{"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"],"maxLength":128}}})),
 "data.abstract_category_count_coverage_csv":(abstract_category_count_csv,"Export literal CSV of abstract count coverage, typed states and separately normalized paired subset.",obj({"categories":array({"type":"string","maxLength":32},1,128),"left":{"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"],"maxLength":128}},"right":{"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"],"maxLength":128}}})),
 "math.abstract_rectangle_union":(abstract_rectangle_union,"Exact abstract half-open rectangle union, multiplicity, overlap and bounding-box coverage.",obj({"rectangles":array(obj({"id":{"type":"string","maxLength":32},"x0":{"type":"string","maxLength":50},"y0":{"type":"string","maxLength":50},"x1":{"type":"string","maxLength":50},"y1":{"type":"string","maxLength":50}}),1,32)})),
 "math.abstract_interval_arithmetic":(abstract_interval_arithmetic,"Exact arithmetic on supplied independent closed rational intervals; zero-containing divisor yields undefined.",obj({"op":{"type":"string","enum":["add","subtract","multiply","divide"]},"left":array({"type":"string","maxLength":100},2,2),"right":array({"type":"string","maxLength":100},2,2)})),
 "math.abstract_decimal_grid_enclosure":(abstract_decimal_grid_enclosure,"Exact outer/inner decimal grid bounds and lossless inclusive count for a supplied abstract closed interval.",obj({"bounds":array({"type":"string","maxLength":256},2,2),"places":{"type":"integer","minimum":0,"maximum":32}})),
 "math.abstract_rational_binning":(abstract_rational_binning,"Exact rational explicit-bin membership and counts with below/above preserved.",obj({"edges":array({"type":"string","maxLength":256},2,65),"values":array({"type":"string","maxLength":100},1,64)})),
 "math.abstract_layout_affine":(abstract_layout_affine,"Exact rational 2-D abstract layout coordinate transform and inverse, no physical inference.",obj({"matrix":array(array({"type":"string","maxLength":100},3,3),2,2),"points":array(array({"type":"string","maxLength":100},2,2),1,64)})),
 "math.abstract_layout_display":(abstract_layout_display,"Exact rational abstract layout transform with separate rounded decimal labels and label collisions.",obj({"matrix":array(array({"type":"string","maxLength":100},3,3),2,2),"points":array(array({"type":"string","maxLength":100},2,2),1,64),"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}})),
 "math.abstract_layout_coverage":(abstract_layout_coverage,"Exact sparse abstract layout observations with canonical scalar states, complete points and separate rounded labels.",obj({"matrix":array(array({"type":"string","maxLength":100},3,3),2,2),"items":array(study_obj({"id":{"type":"string","maxLength":40},"x":{"type":["string","number","boolean","null"],"maxLength":128},"y":{"type":["string","number","boolean","null"],"maxLength":128}},("x","y")),1,64),"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}})),
 "math.abstract_forward_differences":(abstract_forward_differences,"Exact forward difference table of supplied abstract indexed rational values, no forecasting or physical interpretation.",obj({"values":array({"type":"string","maxLength":40},2,64),"order":{"type":"integer","minimum":1,"maximum":8}})),
 "math.abstract_difference_rounding":(abstract_difference_rounding,"Compare rounding inputs first with exact abstract indexed difference labels and error bounds.",obj({"values":array({"type":"string","maxLength":40},2,64),"order":{"type":"integer","minimum":1,"maximum":8},"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}})),
 "math.abstract_difference_coverage":(abstract_difference_coverage,"Exact sparse abstract indexed sequence coverage preserving unavailable windows, scalar states and rounded labels.",obj({"items":array(study_obj({"id":{"type":"string","maxLength":40},"value":{"type":["string","number","boolean","null"],"maxLength":128}},("value",)),2,64),"order":{"type":"integer","minimum":1,"maximum":8},"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}})),
 "math.abstract_rounded_label_preimage":(preimage_evaluate,"Exact rational compatibility interval for a supplied canonical abstract decimal label with explicit open or closed endpoints; no source-value inference.",obj({"display":{"type":"string","maxLength":128},"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}})),
 "math.abstract_rounded_label_intersection":(abstract_rounded_label_intersection,"Exact interval intersection of supplied canonical abstract decimal labels assuming one abstract original; no real source-value inference.",obj({"reports":array(obj({"id":{"type":"string","maxLength":40},"display":{"type":"string","maxLength":128},"places":{"type":"integer","minimum":0,"maximum":32},"mode":{"type":"string","enum":["half_even","half_up"]}}),1,64)})),
 "math.abstract_rounded_label_coverage":(abstract_rounded_label_coverage,"Sparse abstract same-original label compatibility; missing states and canonical parsed JSON retained, no actual value inference.",obj({"items":array(study_obj({"id":{"type":"string","maxLength":40},"label":{"anyOf":[{"type":["string","number","boolean","null"],"maxLength":128},{"type":"object","properties":{"display":{"type":["string","number","boolean","null"],"maxLength":128},"places":{"type":["string","number","boolean","null"],"maxLength":128},"mode":{"type":["string","number","boolean","null"],"maxLength":128}},"additionalProperties":False}]}},("label",)),1,64)})),
 "data.abstract_rounded_label_coverage_csv":(abstract_rounded_label_coverage_csv,"Generate bounded inert typed CSV preserving abstract sparse same-original label coverage; no spreadsheet execution.",obj({"items":array(study_obj({"id":{"type":"string","maxLength":40},"label":{"anyOf":[{"type":["string","number","boolean","null"],"maxLength":128},{"type":"object","properties":{"display":{"type":["string","number","boolean","null"],"maxLength":128},"places":{"type":["string","number","boolean","null"],"maxLength":128},"mode":{"type":["string","number","boolean","null"],"maxLength":128}},"additionalProperties":False}]}},("label",)),1,64)})),
 "math.abstract_interval_sum":(abstract_interval_sum,"Exact attainable sum of independent abstract scalar intervals; open/closed endpoints and target membership; no actual-value inference.",obj({"intervals":array(obj({"lower":{"type":"string","maxLength":64},"upper":{"type":"string","maxLength":64},"lower_closed":{"type":"boolean"},"upper_closed":{"type":"boolean"}}),1,64),"target":{"type":"string","maxLength":64}})),
 "math.abstract_piecewise_linear_level_set":(abstract_piecewise_linear_level_set,"Exact equality preimages of supplied abstract piecewise-linear scalar nodes; point and plateau unions, no extrapolation or prediction.",obj({"points":array(obj({"x":{"type":"string","maxLength":24},"y":{"type":"string","maxLength":24}}),1,64),"target":{"type":"string","maxLength":24}})),
 "math.abstract_cdf_distance":(abstract_cdf_distance,"Exact descriptive CDF area and maximum cumulative difference for supplied abstract nonnegative weights; zero totals explicitly undefined.",obj({"items":array(obj({"point":{"type":"string","maxLength":24},"a":{"type":"string","maxLength":24},"b":{"type":"string","maxLength":24}}),1,64)})),
 "math.abstract_category_partition":(abstract_category_partition,"Exact half-open abstract categorical interval comparison; uncovered states remain unknown.",obj({"domain":array({"type":"string","maxLength":26},2,2),"left":array(obj({"start":{"type":"string","maxLength":26},"end":{"type":"string","maxLength":26},"label":{"type":"string","maxLength":32}}),0,32),"right":array(obj({"start":{"type":"string","maxLength":26},"end":{"type":"string","maxLength":26},"label":{"type":"string","maxLength":32}}),0,32)})),
 "math.abstract_polynomial_calculus":(abstract_polynomial_calculus,"Exact derivative, zero-constant primitive, endpoint values and oriented definite integral of a supplied formal rational polynomial.",obj({"coefficients":array({"type":"string","maxLength":26},1,32),"bounds":array({"type":"string","maxLength":26},2,2)})),
 "math.abstract_marginal_rebin_bounds":(abstract_marginal_rebin_bounds,"Exact per-target marginal mass bounds of supplied abstract histograms without an assumed within-bin distribution.",obj({"source_edges":array({"type":"string","maxLength":26},2,33),"target_edges":array({"type":"string","maxLength":26},2,33),"mass":array({"type":"string","maxLength":26},1,32)})),
 "math.abstract_formal_recurrence":(abstract_formal_recurrence,"Exact finite formal affine recurrence from supplied rational coefficients, seeds and bias; no prediction.",obj({"coefficients":array({"type":"string","maxLength":26},1,8),"seeds":array({"type":"string","maxLength":26},1,8),"bias":{"type":"string","maxLength":26},"terms":{"type":"integer","minimum":1,"maximum":32}})),
 "math.abstract_table_window_totals":(abstract_table_window_totals,"Exact totals and arithmetic means in up to 32 independently selected half-open rectangular windows of supplied abstract numbers.",obj({"table":array(array({"type":"string","maxLength":26},1,16),1,16),"windows":array(array({"type":"integer","minimum":0,"maximum":16},4,4),1,32)})),
 "math.abstract_paired_midrank_agreement":(abstract_paired_midrank_agreement,"Descriptive exact midrank agreement for supplied abstract matched pairs; sign and squared magnitude; not predictive or inferential.",obj({"pairs":array(array({"type":"string","maxLength":26},2,2),1,64)})),
 "math.abstract_signed_linear_contrasts":(abstract_signed_linear_contrasts,"Exact supplied abstract signed weighted contrasts with contribution cancellation and offset invariance; no fitted weights, scoring or prediction.",obj({"rows":array(obj({"id":{"type":"string","maxLength":32},"value":{"type":"string","maxLength":26}}),1,32),"contrasts":array(obj({"id":{"type":"string","maxLength":32},"weights":{"type":"object","maxProperties":32,"additionalProperties":{"type":"string","maxLength":26}}}),1,16)})),
 "math.abstract_sparse_rational_runs":(abstract_sparse_rational_runs,"Exact contiguous runs and known adjacent transitions in supplied ordered rational observations; missing states stay unknown; no inference or prediction.",obj({"positions":array({"type":"object","properties":{"value":{"type":["string","integer","boolean","null"],"maxLength":64,"minimum":-9007199254740991,"maximum":9007199254740991}},"additionalProperties":False},1,256)})),
 "math.abstract_decimal_representability":(abstract_decimal_representability,"Exact finite decimal representability of supplied abstract rational strings with minimal scale and declared place fit; repeating values remain unavailable; no inferred precision.",obj({"values":array({"type":"string","maxLength":26},1,128),"places":{"type":"integer","minimum":0,"maximum":40}})),
 "math.abstract_reference_pair_tolerance":(abstract_reference_pair_tolerance,"Exact descriptive directional tolerance for supplied abstract reference and candidate rational strings; no inferred tolerance, units or consequential decisions.",obj({"pairs":array(obj({"reference":{"type":"string","maxLength":26},"candidate":{"type":"string","maxLength":26}}),1,128),"absolute":{"type":"string","maxLength":26},"relative":{"type":"string","maxLength":26}})),
 "math.abstract_count_table_reference":(abstract_count_table_reference,"Exact descriptive product-of-margins reference for bounded abstract integer tables; residuals and descriptive contributions only, no significance or inference.",obj({"counts":array(array({"type":"integer","minimum":0,"maximum":999999999999},2,16),2,16)})),
 "math.abstract_bernstein_midpoint_enclosure":(abstract_bernstein_midpoint_enclosure,"Exact formal rational Bernstein basis conversion and midpoint convex-hull enclosure on [0,1], not exact extrema or prediction.",obj({"power":array({"type":"string","maxLength":26},1,13),"degree":{"type":"integer","minimum":0,"maximum":12},"queries":array({"type":"string","maxLength":26},1,64)})),
 "calendar.static_civil_recurrence_preview":(static_civil_recurrence_preview,"Static bounded weekly Gregorian civil-date occurrence preview with explicit inclusion/exclusion and editable CSV; no alarms, calendar writes or dispatch.",obj({"anchor":{"type":"string","maxLength":10},"start":{"type":"string","maxLength":10},"end":{"type":"string","maxLength":10},"interval_weeks":{"type":"integer","minimum":1,"maximum":52},"weekdays":array({"type":"integer","minimum":1,"maximum":7},1,7),"exclude":array({"type":"string","maxLength":10},0,256),"include":array({"type":"string","maxLength":10},0,256)})),
 "data.literal_grid_coordinates":(literal_grid_coordinates,"Reversible literal typed rectangular grid to positional coordinate/value cells and back; complete cells only, no formulas or external file. Encoded result capped at 512 KiB.",{"type":"object","properties":{"mode":{"type":"string","enum":["long","wide"]},"rows":{"type":"integer","minimum":0,"maximum":64},"columns":{"type":"integer","minimum":0,"maximum":64},"grid":array(array({"type":["null","boolean","integer","string"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991},0,64),0,64),"cells":array(obj({"row":{"type":"integer","minimum":0,"maximum":63},"column":{"type":"integer","minimum":0,"maximum":63},"value":{"type":["null","boolean","integer","string"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}}),0,4096)},"required":["mode","rows","columns"],"additionalProperties":False}),
 "math.abstract_planar_path_signature":(abstract_planar_path_signature,"Exact first and second level signature and oriented signed area for an abstract rational polygonal path; no physical or temporal inference.",obj({"points":array(array({"type":"string","maxLength":20},2,2),2,64)})),
 "math.abstract_absolute_dispersion":(abstract_absolute_dispersion,"Exact descriptive mean, median and unscaled absolute deviations of supplied abstract rational data, no inference or decision.",obj({"values":array({"type":"string","maxLength":26},1,128)})),
 "math.abstract_polynomial_resultant":(abstract_polynomial_resultant,"Exact resultant of two nonzero formal rational polynomials of degree 0 to 8, low-to-high coefficients; no physical or predictive interpretation.",obj({"left":array({"type":"string","maxLength":20},1,9),"right":array({"type":"string","maxLength":20},1,9)})),
 "math.abstract_rational_rank_factorization":(abstract_rational_rank_factorization,"Exact rank factorization and certificate of a bounded abstract rectangular rational matrix; no physical or predictive interpretation.",obj({"matrix":array(array({"type":"string","maxLength":20},1,8),1,8)})),
 "data.observed_functional_dependency":(observed_functional_dependency,"Audit observed typed within-table dependencies, incomplete fields, conflicting classes and exact pair counts; no inferred rule or external action.",obj({"records":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"determinant":array({"type":"string","maxLength":128},1,8),"dependent":array({"type":"string","maxLength":128},1,8)})),
 "math.abstract_rational_convex_hull":(abstract_rational_convex_hull,"Exact convex hull and rational area of up to 64 supplied abstract planar points, with degenerate dimensions; no physical or predictive interpretation.",obj({"points":array(array({"type":"string","maxLength":20},2,2),1,64)})),
 "data.literal_typed_row_sort":(literal_typed_row_sort,"Reversible stable typed literal row sort with explicit missing/null state order, no coercion or external spreadsheet actions.",obj({"records":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"keys":array(obj({"field":{"type":"string","maxLength":128},"type":{"type":"string","enum":["integer","string","boolean"]},"direction":{"type":"string","enum":["asc","desc"]},"state_order":array({"type":"string","enum":["value","null","missing"]},3,3)}),1,8)})),
 "math.abstract_rational_sturm_count":(abstract_rational_sturm_count,"Exact distinct real-root count of a formal rational polynomial of degree up to eight on supplied non-root endpoints; no physical or predictive interpretation.",obj({"coefficients":array({"type":"string","maxLength":20},1,9),"lo":{"type":"string","maxLength":20},"hi":{"type":"string","maxLength":20}})),
 "data.literal_typed_lookup_preview":(literal_typed_lookup_preview,"Bounded literal typed left lookup with unique right projection, explicit missing/null and ambiguity; no inferred mapping or external write.",obj({"left":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"right":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"left_keys":array({"type":"string","maxLength":128},1,8),"right_keys":array({"type":"string","maxLength":128},1,8),"right_fields":array({"type":"string","maxLength":128},1,8),"null_policy":{"type":"string","enum":["literal","never"]}})),
 "math.abstract_symmetric_rational_inertia":(abstract_symmetric_rational_inertia,"Exact positive, negative and zero inertia for a bounded formal symmetric rational matrix under congruence; no physical or predictive interpretation.",obj({"matrix":array(array({"type":"string","maxLength":20},1,8),1,8)})),
 "data.literal_typed_group_partition":(literal_typed_group_partition,"Exact literal typed composite grouping with stable row membership and field-presence counts; missing/null distinct; no external write.",obj({"records":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"keys":array({"type":"string","maxLength":128},1,8),"summarize":array({"type":"string","maxLength":128},1,8)})),
 "math.abstract_rational_least_squares":(abstract_rational_least_squares,"Exact bounded formal rational least-squares projection, residual, rank and canonical solution; no statistical or predictive interpretation.",obj({"matrix":array(array({"type":"string","maxLength":20},1,8),1,8),"target":array({"type":"string","maxLength":20},1,8)})),
 "data.literal_typed_sparse_pivot":(literal_typed_sparse_pivot,"Exact sparse literal typed labeled pivot; collisions retained, no filling or aggregation.",obj({"records":array({"type":"object","maxProperties":32,"additionalProperties":{"type":["string","integer","boolean","null"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}},0,256),"row_field":{"type":"string","maxLength":128},"column_field":{"type":"string","maxLength":128},"value_field":{"type":"string","maxLength":128}})),
 "math.abstract_rational_characteristic_polynomial":(abstract_rational_characteristic_polynomial,"Exact formal characteristic polynomial, trace and determinant of bounded rational square matrix; no numerical eigenvalue or predictive inference.",obj({"matrix":array(array({"type":"string","maxLength":20},1,6),1,6)})),
 "calendar.explicit_445_reporting_preview":(explicit_445_reporting_preview,"Explicit bounded 4-4-5 reporting calendar and day mappings, 52 or 53 weeks; no inferred company calendar or external write.",obj({"year_start":{"type":"string","maxLength":10},"weeks":{"type":"integer","minimum":52,"maximum":53},"dates":array({"type":"string","maxLength":10},0,366)})),
 "research.literal_bibliography_reference_coverage":(literal_bibliography_reference_coverage,"Bounded literal supplied bibliography reference coverage, missing identifiers and cycle membership; no external fetching or authority claim.",obj({"records":array(obj({"id":{"type":"string","maxLength":128},"references":array({"type":"string","maxLength":128},0,64)}),0,128),"roots":array({"type":"string","maxLength":128},1,16)})),
 "science.literal_daily_precipitation_spells":(literal_daily_precipitation_spells,"Bounded literal daily precipitation measurements and contiguous wet/dry/missing spells, exact totals; no forecast.",obj({"start":{"type":"string","maxLength":10},"end":{"type":"string","maxLength":10},"threshold_mm":{"type":"string","maxLength":20},"records":array(obj({"date":{"type":"string","maxLength":10},"mm":{"type":["string","null"],"maxLength":20}}),0,366)})),
 "data.literal_typed_sparse_unpivot":(literal_typed_sparse_unpivot,"Restore selected literal row, column and value fields from a supplied sparse pivot; preserve source order and types; no external writes.",obj({"row_axis":array(obj({"state":{"type":"string","enum":["missing","null","value"]},"value":{"type":["null","boolean","integer","string"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}}),0,64),"column_axis":array(obj({"state":{"type":"string","enum":["missing","null","value"]},"value":{"type":["null","boolean","integer","string"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}}),0,64),"cells":array(obj({"row":{"type":"integer","minimum":0,"maximum":63},"column":{"type":"integer","minimum":0,"maximum":63},"status":{"type":"string","enum":["unique","collision"]},"observations":array(obj({"source_index":{"type":"integer","minimum":0,"maximum":255},"state":{"type":"string","enum":["missing","null","value"]},"value":{"type":["null","boolean","integer","string"],"maxLength":256,"minimum":-9007199254740991,"maximum":9007199254740991}}),1,256)}),0,256),"source_rows":{"type":"integer","minimum":0,"maximum":256},"row_field":{"type":"string","maxLength":128},"column_field":{"type":"string","maxLength":128},"value_field":{"type":"string","maxLength":128}})),
 "math.abstract_rational_polynomial_squarefree":(abstract_rational_polynomial_squarefree,"Exact bounded rational formal polynomial square-free decomposition by repeated multiplicity; not numeric roots or irreducible factorization.",obj({"coefficients_ascending":array({"type":"string","maxLength":20},1,9)})),
 "calendar.static_monthly_civil_recurrence_preview":(static_monthly_civil_recurrence_preview,"Static monthly civil-date schedule with explicit skip/clamp policy; skipped grid months touched by the window; no calendar writes or alarms.",obj({"anchor":{"type":"string","maxLength":10},"start":{"type":"string","maxLength":10},"end":{"type":"string","maxLength":10},"interval_months":{"type":"integer","minimum":1,"maximum":24},"missing_day_policy":{"type":"string","enum":["skip","clamp"]}})),
}
def descriptors():
 return [{"name":n,"description":d,"inputSchema":s} for n,(_,d,s) in OPS.items()]
def emit(obj):
 return json.dumps(obj,ensure_ascii=True,allow_nan=False,separators=(",",":"))
def loads(raw):
 if len(raw)>MAX:raise ValueError("Input too large")
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError("Duplicate field")
   d[k]=v
  return d
 def bad(_):raise ValueError("Invalid number")
 return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=bad)
def invoke(name,args):
 if type(name) is not str or name not in OPS or type(args) is not dict:raise ValueError("Unknown or invalid fixed local operation")
 return OPS[name][0](args)
def error(i,code,message):
 return {"jsonrpc":"2.0","id":i,"error":{"code":code,"message":message}}
def reply(q):
 if type(q) is not dict or q.get("jsonrpc")!="2.0" or type(q.get("method")) is not str:return error(None,-32600,"Invalid request")
 i=q.get("id")
 if "id" not in q:return None
 if type(i) not in (int,str):return error(None,-32600,"Invalid request id")
 p=q.get("params",{})
 if type(p) is not dict:return error(i,-32602,"Invalid parameters")
 try:
  method=q["method"]
  if method=="initialize":
   version=p.get("protocolVersion")
   if version not in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25"):version="2025-11-25"
   result={"protocolVersion":version,"capabilities":{"tools":{}},"serverInfo":{"name":"pocket-native-data","version":"85.0.0"}}
  elif method=="ping":result={}
  elif method=="tools/list":result={"tools":descriptors()}
  elif method=="tools/call":
   if set(p)!={"name","arguments"}:raise ValueError("Expected name and arguments")
   result={"content":[{"type":"text","text":emit(invoke(p["name"],p["arguments"]))}],"isError":False}
  else:return error(i,-32601,"Unknown method")
  return {"jsonrpc":"2.0","id":i,"result":result}
 except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return error(i,-32602,"Invalid or refused operation")
def serve():
 while True:
  raw=sys.stdin.buffer.readline(MAX+1)
  if not raw:return
  if len(raw)>MAX:
   print(emit(error(None,-32600,"Input too large")),flush=True);return
  try:r=reply(loads(raw))
  except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):r=error(None,-32700,"Invalid JSON")
  if r is not None:print(emit(r),flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("mode",choices=("list","call","mcp"))
 p.add_argument("name",nargs="?")
 a=p.parse_args()
 if a.mode=="list" and a.name is None:print(emit(descriptors()))
 elif a.mode=="mcp" and a.name is None:serve()
 elif a.mode=="call" and a.name is not None:print(emit(invoke(a.name,loads(sys.stdin.buffer.read(MAX+1)))))
 else:raise ValueError("Invalid invocation")
if __name__=="__main__":
 try:main()
 except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):raise SystemExit("Local data operation refused") from None
