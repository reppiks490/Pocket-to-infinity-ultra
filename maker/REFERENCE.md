# Engineering reference

The nine `ref.*` operations run offline. The entire NIST CODATA 2022 table is embedded in `reference.mjs`. No network connection, scientific package, keys or database are required. In Maker, choose **Tools** and search for a quantity or an operation. The full table search starts in **Physical constants**. Open the calculation and receipt to inspect returned records.

From the repository root with Node 22 or later, read the published value and uncertainty of vacuum permittivity with this command.

```sh
node maker/cli.mjs call ref.constants <<'JSON'
{"query":"vacuum electric permittivity","offset":0,"limit":5}
JSON
```

The first record is 8.854 187 8188 × 10⁻¹² F/m with a standard uncertainty of 1.4 × 10⁻²¹ F/m. For an electronics example, try the following cable geometry.

```sh
node maker/cli.mjs call ref.coax <<'JSON'
{"innerDiameterMm":1,"shieldInsideMm":3.5,"relativePermittivity":2.25,"lengthM":2}
JSON
```

The idealized cable gives approximately 50.076 Ω and 10.007 ns of one-way delay. For all operations, `node maker/cli.mjs describe ID` returns a runnable example, field names, admissible bounds and output schema. Inputs outside those bounds and unexpected fields are rejected. Use the units shown in the input names and descriptions. All calculations use JavaScript binary64 arithmetic.

## Calculations and assumptions

| Operation | Method and scope |
|---|---|
| `ref.constants` | Case-insensitive search across 355 unique names and units. All terms must match. Exact names precede prefixes and other matches. Use `*` for original source order. The offset starts at zero, the limit is 1 to 20. An empty page is refused. `records` includes the published digits, uncertainty, source line and an exactness flag. Unit `1` marks a dimensionless quantity. A displayed ellipsis indicates truncated digits. `value` is the numeric approximation from those displayed digits even when the physical definition is exact. The top-level fields summarize the first record on the page. |
| `ref.photon` | Frequency is c/λ using vacuum wavelength. Energy is hν, converted to eV using elementary charge. Photon rate uses the optical power transmitted after the efficiency factor. This assumes a single wavelength. |
| `ref.lens` | Positive thin lens with object distance greater than focal length. The reciprocal image and object distances sum to reciprocal focal length. Negative magnification denotes inversion. The diameter of the Airy pattern at the first dark ring is approximated by 2.44λ times image distance divided by clear aperture. Aberrations and pupil magnification are excluded. |
| `ref.radiator` | Solve steady-state W = A[εσ(T⁴ − T₀⁴) + H(T − T₀)] in absolute temperatures by bisection through 1500 K. Total area is in cm² on input. H is the supplied convection coefficient in W/(m² K). The air and a large surroundings enclosure share the ambient temperature. The surface has uniform temperature, constant emissivity, unit view factor and no other heat paths. σ is derived from 2π⁵k⁴/(15h³c²) to retain more digits. Refuses insufficient cooling. |
| `ref.noise` | Compute open-circuit Johnson noise variance 4kTRB and independent full shot current noise variance 2eIB, converted through the shunt resistance R. B is one-sided noise-equivalent bandwidth. Assumes a white spectrum, excluding amplifier, low-frequency and correlated noise. |
| `ref.divider` | DC output includes the parallel combination of the lower and load resistors. Also returns unloaded voltage, relative loading error, input current and each resistor's power. Source and resistors are ideal. |
| `ref.coax` | For the ratio q of shield inner diameter to conductor diameter, L′ = μ₀ ln(q)/(2π) and C′ = 2πε₀εᵣ/ln(q). Z = √(L′/C′) and delay = length × √(L′C′). Assumes a uniform nonmagnetic dielectric, negligible internal inductance and lossless TEM propagation. |
| `ref.rc` | Gain and phase of each branch of a series RC pair, with cutoff 1/(2πRC). The capacitor is the low-pass output and the resistor is the high-pass output. The model neglects source impedance, output loading and component parasitics. |
| `ref.trace` | Rectangular copper conductor using R = ρL/A and nominal annealed copper assumptions of 1.7241 × 10⁻⁸ Ω m at 20 °C and 0.00393/K. The linear temperature correction takes the copper temperature as given. Compute return-path drop separately. Resistivity assumptions are material estimates independent of CODATA. This calculation does not predict trace temperature or allowable current. |

## Data, credit and verification

The source is the U.S. National Institute of Standards and Technology, [Fundamental Physical Constants, 2022 CODATA adjustment](https://physics.nist.gov/cuu/Constants/Table/allascii.txt). The numerical table contains factual data from the U.S. government. U.S. government works are in the public domain in the United States under 17 USC 105. The [source record](reference_data/source.json) contains the data source, citation and hashes. See [the CODATA paper](https://doi.org/10.1103/RevModPhys.97.025002) for methodology. Pocket makes no claim of NIST review or endorsement.

The original 40,801 bytes have SHA-256 `77fb90e66c40db3e6eb16630bc9c88e4c7c8beddbe5e71be406f2f26e3f67e67`. The escaped source string in the module retains those bytes. The [readable table](reference_data/allascii.txt) omits trailing spaces for Git. There are 355 records and one lookup operation. The records do not add to the operation count.

Run `node maker/tests/reference.mjs` offline. Tests reconstruct the original data, check both digests and all 355 rows, verify the lookup pagination and uncertainties, and compare the eight calculation tools with physical identities and independently stated reference values. These are computational checks. Physical equipment, measurements and calibration are outside their scope.
