# Sources

## Relational Transformer

| Source | Used for |
|---|---|
| https://arxiv.org/abs/2610.17867 (Ranjan et al., RT-J) | what the model is; the default context of 8,192 cells |
| https://star-project.stanford.edu/rt-j | project page: context length, masked target |
| https://doi.org/10.48550/arxiv.2510.06377 (Ranjan et al., Relational Transformer, ICLR 2026) | the first Relational Transformer paper |
| https://github.com/stanford-star/relational-transformer (Apache-2.0), PyPI `relational-transformer` 1.11.0 | the code that validates, preprocesses and scores; `notebooks/byod.ipynb` and `examples/README.md` for running on an own database |
| https://github.com/stanford-star/relbench/blob/main/byod/README.md | the database format |
| https://huggingface.co/stanford-star/rt-j (Apache-2.0 weights) | the checkpoint, revision `4ee4c583895304cb3529120bf86fc9e04711b4b6` |

## Item Response Warehouse

| Source | Used for |
|---|---|
| https://doi.org/10.3758/s13428-025-02796-y (Domingue et al. 2025, Behavior Research Methods) | the IRW paper |
| https://itemresponsewarehouse.org/getstarted.html | access routes; CSV per table without an account |
| https://github.com/ben-domingue/irw | data standard (`id`, `item`, `resp`) and table metadata |

The three tables (licence as on the table page; SHA-256 of the CSV as downloaded on 22 November 2026):

| Table | Page | Licence on the page | Source data | Redivis reference | SHA-256 of CSV |
|---|---|---|---|---|---|
| `borges_brazil_residency_2024_cbt` | https://itemresponsewarehouse.org/tables/borges_brazil_residency_2024_cbt/ | CC0 1.0 | https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/YJP1ZM | `datapages.item_response_warehouse:as2e:v82_0.borges_brazil_residency_2024_cbt:7s9k` | `61cc3b2d050f4c9b68b8abb542d418c46e785514f50a3c8be893656a401ebcf9` |
| `credentialform_lnirt` | https://itemresponsewarehouse.org/tables/credentialform_lnirt/ | GPL-3.0 | https://cran.r-project.org/web/packages/LNIRT/index.html (reference: Cizek and Wollack, eds., 2016, Handbook of quantitative methods for detecting cheating on tests, Routledge) | `datapages.item_response_warehouse:as2e:v82_0.credentialform_lnirt:qbdp` | `79190b0c2ad632a304464cc7c1065a8d4d7ceb0813afdecf6219713da5863235` |
| `condon_2025_caq` | https://itemresponsewarehouse.org/tables/condon_2025_caq/ | CC0 1.0 | https://doi.org/10.7910/DVN/2IBBMG (Condon, Zabelina, Revelle 2025, Reproducibility data for: Creative Achievement and Individual Differences, Harvard Dataverse V5) | `datapages.item_response_warehouse_5:3ykx:v12_0.condon_2025_caq:41ey` | `e0e8b03884920c3d0e76cbd816b895c2ee825a7aebd477e0b01795c0d9574b60` |

Licence handling: raw CSVs stay in `data/raw/` (not committed). Only derived numbers (metrics, predictions for held-out
responses, figures) are committed. `credentialform_lnirt` is GPL-3.0; the repository carries derived statistics only.

## Statistics

Rasch, G. (1960). Probabilistic models for some intelligence and attainment tests. Birnbaum, A. (1968), in Lord and
Novick, Statistical theories of mental test scores. Efron, B., and Tibshirani, R. J. (1993). An introduction to the
bootstrap. https://doi.org/10.1201/9780429246593

## Third-party components of the page and write-up

| Component | Licence |
|---|---|
| Copy Button, Evil Buttons (`site/src/components/evil-buttons/`), modified | Apache-2.0, `site/licenses/evil-buttons-LICENSE.txt` |
| Text Highlighter, Fancy Components (`site/src/components/fancy/`), modified | MIT, `site/licenses/fancy-components-LICENSE.txt` |
| Fluid Tabs, Sona UI (`site/src/components/sona/`), modified | MIT, `site/licenses/sona-ui-LICENSE.txt` |
| shadcn/ui (`site/src/components/ui/`) | MIT, https://github.com/shadcn-ui/ui |
| Inter, Plus Jakarta Sans, IBM Plex Mono | SIL Open Font License 1.1, texts beside the font files |
| KaTeX | MIT, `note/fonts/katex/LICENSE-katex.txt` |
