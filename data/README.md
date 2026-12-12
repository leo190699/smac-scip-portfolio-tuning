# Data Contract

The original `SP500.xlsx` workbook is not redistributed. To reproduce the optimization, place an authorized copy at `data/SP500.xlsx` with this structure:

| Sheet | Layout |
|---|---|
| `AssetPrices` | First column: dates. Remaining columns: asset prices. No header row. |
| `IndexPrices` | First column: dates. Second column: benchmark prices. No header row. |

The published study observed 783 weekly prices from 2009-01-01 through 2023-12-28 and 428 asset columns. For new runs the loader sorts and aligns unique price dates before calculating simple returns. Both legs always cover the same interval. A missing quote invalidates the adjacent returns, with no imputation. At least two complete returns must remain.

Do not commit the workbook unless you have confirmed that its license permits redistribution.
