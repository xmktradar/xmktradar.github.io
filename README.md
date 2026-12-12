# The Crowd Tape

Daily **US stock-market crowd sentiment** from public posts — Traditional Chinese + English.

**Live site:** [https://thecrowdtape.com/](https://thecrowdtape.com/?utm_source=github&utm_medium=repo&utm_campaign=readme)

美股群眾情緒／另類數據日更站。

## What this is

We track a curated set of market voices (mainly on X), summarize consensus and outliers, and publish a bilingual dashboard. Not investment advice — a tape of what the crowd is saying.

## Feeds & machine-readable

| Resource | URL |
| --- | --- |
| EN RSS | https://thecrowdtape.com/en/feed.xml |
| ZH RSS | https://thecrowdtape.com/zh/feed.xml |
| LLMs | https://thecrowdtape.com/llms.txt |
| Full LLMs | https://thecrowdtape.com/llms-full.txt |

## Repo notes

This repository powers [GitHub Pages](https://pages.github.com/) for **thecrowdtape.com**. Content and schedules are updated by automation; please open an issue or PR for site bugs or docs fixes.

Profile: [xmktradar](https://github.com/xmktradar)


## 防再發：stance 儲存值唔可以改名（2026-12-12 教訓）

貼文數據儲存嘅 stance 值係「睇好／睇淡／中性／未表態」（`tools/analyse_posts.py` VALID），
頁面顯示可以寫「看好／看淡」，但前端 `S_OF` lookup 嘅 key 一定要保留儲存值。
2026-12-12 術語統一將 key 改成顯示字，結果全部 stance 變未表態，
共同看好／共同看淡／好淡分歧三個板塊變空（cons_hist 後端數據仍然正確）。

防線：`tools/check_contract.py`（Build check，每個 PR）驗 S_OF key；
`tools/stats.js`（Update site 重建）喺有帖但 bull/bear views 為 0、或出現未知 stance 值時 fail，
唔會靜靜發佈空板塊；`tools/stance_keys.test.js` 係回歸 test。
做任何術語／文案統一之前，先分清顯示字同數據儲存值。
