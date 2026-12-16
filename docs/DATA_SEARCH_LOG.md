# Data search log (PAL-25)

Date of the search: 2026-12-16. Question: is there public data from which the inputs of a renewal-ordering
study can be taken, in this priority order?

1. object sizes together with actual renewal or protection deadlines
2. object sizes together with actual retention deadlines
3. object sizes, categories, and a documented retention rule per category
4. category or retention information without sizes
5. object sizes alone

## Result

**Nothing at priority 1, 2 or 3 was found in a form that could be used here.** What was obtained is priority 5:
a random sample of 41,000 file sizes from a public software package index (`data/pypi_sample/`). It is not data
from a preservation archive. Every retention deadline used with it is simulated (Tier 4).

This is a statement about one day of searching from one environment. It is not evidence that no such data exists.

## Searches and outcomes

| # | Search terms | Looked for | Found | Used? | Reason |
| -- | -- | -- | -- | -- | -- |
| 1 | public dataset records management file size retention period disposition date metadata electronic records inventory open data | priority 2 | Schedules and guidance (NARA, Florida, Tennessee, Virginia, ARMA). NARA's inventory elements include a byte count | no | These prescribe what an agency records. No populated item-level dataset with sizes and dates was located |
| 2 | digital preservation repository file-level metadata dataset file sizes format open data archive holdings CSV | priority 3, 5 | Policies, guides, an asset report for DataverseNO | no | No downloadable file-level table with a retention rule was located |
| 3 | object storage trace dataset object sizes TTL retention expiration public trace IBM cloud object store SNIA | priority 1, 5 | IBM Cloud Object Storage traces on SNIA IOTTA: object sizes, one week of requests, 2019 | no | No retention or renewal attribute. Download requires accepting the SNIA trace license, a binding step that was not taken on the user's behalf |
| 4 | 行政文書ファイル管理簿 データ ダウンロード CSV 保存期間 保存期間満了時期 媒体 利用規約 | priority 2 | Japanese administrative file registers. Ministry rules require recording 保存期間 and 保存期間の満了する日, and the registers are published | no | Real retention end dates exist at file-group level, but the registers do not carry byte sizes. Joining them to sizes would mean inventing the sizes |
| 5 | records destruction log open data portal (and variants) | priority 2 | Destruction certificate templates and procedures (Washington, Virginia, TxDOT, California). Virginia's form asks for volume in bytes | no | Templates only. No populated public log was located |
| 6 | Software Heritage graph dataset content length; Govdocs1; NARA catalog file sizes | priority 5 | Software Heritage graph dataset (a real long-term archive, with content lengths); SWH license dataset (arXiv:2308.11258) | no | The graph dataset is served under terms that must be accepted and is far larger than this environment; hosts for the smaller derivatives (Zenodo, Internet Archive) are blocked by this session's network policy. No workaround was attempted |
| 7 | PyPI index API size upload-time | priority 5 | PyPI Simple JSON API exposes per-file `size` and `upload-time` (PEP 700) | **yes** | Public API, reachable, no acceptance step, metadata only. See `data/pypi_sample/manifest.json` |

## Candidates identified but not pursued

- **CI artifact stores** (for example GitHub Actions artifacts) record both a size and an `expires_at`. This is
  the closest public shape to priority 2, but expiry is a platform default for disposable build output, not a
  protection deadline, and this session has no access to other repositories' artifact listings.
- **SNIA IOTTA traces** could be used by a person who reads and accepts the license. They would improve the size
  distribution, not the deadline.

## Selection rule for the sample that was used

Fixed in `scripts/pal25_fetch_pypi.py` and committed before the first run (see the git history): sort all
normalized project names, draw 1,500 without replacement with seed 25, keep every file of every drawn project.
No second draw was made and no project was replaced. 0 reads failed; 55 drawn projects list no files.

## Known selection bias

- Software distributions, not records. No appraisal, no retention process, no evidence renewal.
- Only what the index listed on the retrieval date.
- Heavy project concentration: the 10 largest projects in the draw hold 81% of the bytes and 34% of the files.
  A different seed could move byte-level statistics substantially. `results/pal25.json` therefore also reports
  the distribution with one file per project (the largest).
- The largest file in the draw is 109 MB. PyPI applies upload size limits, so the upper tail is censored by
  platform policy. Archives of video, imaging or database dumps have tails this sample cannot show.

## License and redistribution

No dataset license is stated for PyPI index metadata. The committed file holds only integers and coarse
categories (draw ordinal, size, upload year, file kind, yanked flag). It contains no project names, file names,
URLs, author fields or file contents. Whether these facts need a license in a given jurisdiction has not been
legally assessed; if the dataset is ever part of a public release, that should be checked first.
