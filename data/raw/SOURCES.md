# Raw data sources

Every file in this folder was downloaded from the public source named below. The files have not been edited.

| File | Source | Publisher | Retrieved | Notes |
|---|---|---|---|---|
| `janaushadhi_products.csv` | [Product & MRP List, "Download CSV"](https://janaushadhi.gov.in/product-portfolio/product-mrp-list) | Pharmaceuticals & Medical Devices Bureau of India (PMBI), Govt. of India | 2026-11-30 | 2,453 products. Columns: Sr No, Drug Code, Generic Name, Unit Size, MRP, Group Name. 2,100 have a price; MRP 0 means "under process". |
| `nppa_compendium_2022.pdf` / `.txt` | [Compendium of Prices 2022](https://nppa.gov.in/storage/uploads/pdf/Compendium-Prices-2022pdf-464b22085495ff4e3f8700c0e00cf45d.pdf) | National Pharmaceutical Pricing Authority (NPPA), Govt. of India | 2026-11-30 | Ceiling prices of scheduled formulations under DPCO 2013, as of 10.08.2022. 999 priced rows. Prices are revised every April by WPI (DPCO para 16). |
| `brands.csv` | [Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset) (MIT); also on [Kaggle](https://www.kaggle.com/datasets/shudhanshusingh/az-medicine-dataset-of-india) (CC BY-SA 4.0) | Community dataset | 2026-11-30 | 253,973 brands with manufacturer, pack size and composition. Used **only** to map a brand name to its salt composition, not as an official price source. |

Credit: product and price data come from **PMBI (Jan Aushadhi)** and **NPPA, Government of India**. This credit must be shown prominently wherever the data or derived outputs are published.
