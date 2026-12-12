# NIST FIPS 186-5 P-256 and P-384 Zero-NOT Prime-Field Boolean Circuits (19 Circuits)

Nineteen verified, zero-NOT, zero-dead-gate straight-line Boolean circuits over `{AND, XOR, XNOR}` implementing exact canonical prime-field arithmetic (`ModAdd`, `ModSub`, `ModNeg`, `ModSqr`, `ModMul`, mapping canonical inputs `[0, p - 1]` to canonical outputs `[0, p - 1]`) for the two standard **NIST FIPS 186-5** Solinas elliptic-curve prime fields deployed across TLS 1.3, ECDSA, ECDH, FIDO2/WebAuthn, threshold signing, and secure multi-party computation:

- **NIST P-256 (`secp256r1`, `p = 2^256 - 2^224 + 2^192 + 2^96 - 1`, 256-bit — 10 circuits):**
  - `p256_add`: **`767` AND** (`min_and`) and **`AD = 10`, `GD = 22`** (`min_ad`, `4,274` AND).
  - `p256_sub`: **`765` AND** (`min_and`) and **`AD = 10`, `GD = 23`** (`min_ad`, `3,759` AND).
  - `p256_neg`: **`669` AND** (`min_and`) and **`AD = 9`, `GD = 19`** (`min_ad`, `1,652` AND).
  - `p256_sqr`: **`34,595` AND** (`min_and`, recursive Karatsuba squaring + Solinas reduction) and **`AD = 39`, `GD = 96`** (`min_ad`, `76,023` AND, carry-save symmetric squaring + carry-save FIPS 186-5 Solinas reduction).
  - `p256_mul`: **`58,765` AND** (`min_and`, recursive Karatsuba + Solinas reduction) and **`AD = 40`, `GD = 102`** (`min_ad`, `141,887` AND, carry-save Wallace multiplication + carry-save FIPS 186-5 Solinas reduction).
- **NIST P-384 (`secp384r1`, `p = 2^384 - 2^128 - 2^96 + 2^32 - 1`, 384-bit — 9 circuits):**
  - `p384_add`: **`1,151` AND** (`min_and`) and **`AD = 11`, `GD = 24`** (`min_ad`, `6,611` AND).
  - `p384_sub`: **`1,149` AND** (`min_and`) and **`AD = 11`, `GD = 25`** (`min_ad`, `6,606` AND).
  - `p384_neg`: **`1,117` AND** (`min_and`) and **`AD = 10`, `GD = 20`** (`min_ad`, `2,996` AND).
  - `p384_sqr`: **`64,990` AND** (`min_and`, recursive Karatsuba squaring) and **`AD = 48`, `GD = 110`** (`min_ad`, `164,864` AND).
  - `p384_mul`: **`108,459` AND** (`min_and`, recursive Karatsuba + 2-stage Solinas reduction; `p384_mul` ships the `min_and` profile to keep every netlist file compact at `<= 13 MB`).

## Complete Circuit Table

All metrics below are computed directly from `circuits/index.json` (`0` NOT gates and `0` dead gates in every circuit):

| Circuit | I/O Bits | `#AND` | `AD` | Total Gates | `GD` |
| --- | :---: | ---: | ---: | ---: | ---: |
| `p256_add_min_and` | `512 -> 256` | **`767`** | **`258`** | `3,191` | `772` |
| `p256_add_min_ad` | `512 -> 256` | **`4,274`** | **`10`** | `8,227` | `22` |
| `p256_sub_min_and` | `512 -> 256` | **`765`** | **`257`** | `3,189` | `770` |
| `p256_sub_min_ad` | `512 -> 256` | **`3,759`** | **`10`** | `7,757` | `23` |
| `p256_neg_min_and` | `256 -> 256` | **`669`** | **`159`** | `1,751` | `478` |
| `p256_neg_min_ad` | `256 -> 256` | **`1,652`** | **`9`** | `3,117` | `19` |
| `p256_sqr_min_and` | `256 -> 256` | **`34,595`** | **`961`** | `123,572` | `2,895` |
| `p256_sqr_min_ad` | `256 -> 256` | **`76,023`** | **`39`** | `227,746` | `96` |
| `p256_mul_min_and` | `512 -> 256` | **`58,765`** | **`962`** | `203,747` | `2,901` |
| `p256_mul_min_ad` | `512 -> 256` | **`141,887`** | **`40`** | `424,680` | `102` |
| `p384_add_min_and` | `768 -> 384` | **`1,151`** | **`386`** | `4,665` | `1,156` |
| `p384_add_min_ad` | `768 -> 384` | **`6,611`** | **`11`** | `12,298` | `24` |
| `p384_sub_min_and` | `768 -> 384` | **`1,149`** | **`385`** | `4,915` | `1,154` |
| `p384_sub_min_ad` | `768 -> 384` | **`6,606`** | **`11`** | `13,704` | `25` |
| `p384_neg_min_and` | `384 -> 384` | **`1,117`** | **`351`** | `2,967` | `1,054` |
| `p384_neg_min_ad` | `384 -> 384` | **`2,996`** | **`10`** | `5,830` | `20` |
| `p384_sqr_min_and` | `384 -> 384` | **`64,990`** | **`1,153`** | `225,109` | `3,476` |
| `p384_sqr_min_ad` | `384 -> 384` | **`164,864`** | **`48`** | `482,814` | `110` |
| `p384_mul_min_and` | `768 -> 384` | **`108,459`** | **`1,154`** | `362,901` | `3,480` |

> **I/O convention:** All field elements are represented as canonical unsigned LSB-first binary integers in `[0, p - 1]` (256 bits for `P-256`, 384 bits for `P-384`). Binary circuits concatenate `a || b`. Every output is guaranteed canonically reduced to `[0, p - 1]` (including `ModNeg(0) = 0`).

## Constructions and Attribution

> **Scope and attribution note:** While prior cryptographic engineering and MPC/ZK literature studies software, hardware, and arithmetic-sharing implementations of NIST P-256 and P-384 (NIST FIPS 186-5; Solinas 1999) as well as general-purpose MPC circuit compilers (Kolesnikov–Sadeghi–Schneider 2009; Demmler et al. ACM CCS 2015; Büscher et al. ESORICS 2016), standalone verified zero-NOT `{AND, XOR, XNOR}` Boolean circuit netlists spanning both low-AND Karatsuba and low-AND-depth carry-save Solinas reduction profiles for P-256 and P-384 have not previously been released as a unified benchmark archive. These circuits instantiate established binary arithmetic techniques—recursive Karatsuba multiplication and squaring (Karatsuba & Ofman 1962), symmetric carry-save squaring, Wallace carry-save trees (Wallace 1964), Sklansky parallel-prefix adders (Sklansky 1960), NIST FIPS 186-5 / Solinas generalized Mersenne reduction (Solinas 1999) keeping the intermediate 512/768-bit product in carry-save form `(r0, r1)` on `min_ad` profiles, and parallel speculative `(R, R + K)` final canonicalization—as concrete, machine-verified zero-NOT netlists. No claim of global gate-count or depth optimality is made.

## Formal SAT Equivalence Proofs (Kissat 4.0.4)

All six linear-arithmetic Pareto pairs (`min_and === min_ad`) are formally proven mathematically equivalent via Tseitin CNF miter encoding solved to `UNSAT` by Kissat 4.0.4:

- `p256_add_min_and === p256_add_min_ad` over all canonical `[0, P_256 - 1]^2` (`12,446` vars, `42,688` clauses, `3.04s` `UNSAT`).
- `p256_sub_min_and === p256_sub_min_ad` over all `2^512` input bit patterns (`11,714` vars, `40,285` clauses, `2.87s` `UNSAT`).
- `p256_neg_min_and === p256_neg_min_ad` over all `2^256` input bit patterns (`5,380` vars, `18,176` clauses, `0.28s` `UNSAT`).
- `p384_add_min_and === p384_add_min_ad` over all canonical `[0, P_384 - 1]^2` (`18,755` vars, `63,675` clauses, `6.55s` `UNSAT`).
- `p384_sub_min_and === p384_sub_min_ad` over all `2^768` input bit patterns (`19,771` vars, `68,258` clauses, `6.29s` `UNSAT`).
- `p384_neg_min_and === p384_neg_min_ad` over all `2^384` input bit patterns (`9,565` vars, `32,612` clauses, `0.61s` `UNSAT`).

## Verification

Run the standalone, zero-dependency verifier (14x14 boundary-value grids including `0, 1, 2^32-1, 2^96-1, 2^128-1, p-1, p-2, floor(p/2)` plus 256 deterministic random canonical field elements per circuit, exact stat/filename parity checks, and last-gate negative mutation controls on all 19 circuits):

```bash
python3 verify_nist_p256_p384.py
sha256sum -c SHA256SUMS
```

## References

- National Institute of Standards and Technology (NIST), *Digital Signature Standard (DSS)*, FIPS PUB 186-5, February 2023.
- J. A. Solinas, *Generalized Mersenne Numbers*, Technical Report CORR 99-39, Centre for Applied Cryptographic Research, University of Waterloo, 1999.
- A. Karatsuba and Y. Ofman, *Multiplication of Many-Digital Numbers by Automatic Computers*, Doklady Akad. Nauk SSSR, 145:293–294, 1962.
- C. S. Wallace, *A Suggestion for a Fast Multiplier*, IEEE Trans. Electronic Computers, EC-13(1):14–17, 1964.
- J. Sklansky, *Conditional-Sum Addition Logic*, IRE Trans. Electronic Computers, EC-9(2):226–231, 1960.
- V. Kolesnikov, A.-R. Sadeghi, and T. Schneider, *Improved Garbled Circuit Building Blocks and Applications to Auctions and Computing Minima*, CANS 2009 (IACR ePrint 2009/411).
- D. Demmler, G. Dessouky, F. Koushanfar, A.-R. Sadeghi, T. Schneider, and S. Zeitouni, *Automated Synthesis of Optimized Circuits for Secure Computation*, ACM CCS 2015.
- N. Büscher, A. Holzer, A. Weber, and S. Katzenbeisser, *Compiling Low Depth Circuits for Practical Secure Computation*, ESORICS 2016.

## License

MIT License — see [LICENSE](LICENSE).
