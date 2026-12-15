# paper

The final report: [dye-packs-for-ai-report.pdf](dye-packs-for-ai-report.pdf), 6 pages, IEEE conference format.

| File | What it is |
|---|---|
| `dye-packs-for-ai-report.pdf` | The report. |
| `figures/` | Figs. 2–4 as vector PDFs (`alarm_tradeoff`, `placement_loss`, `ablations`), and all four figures as 600-dpi PNGs for slides (`decoys.png` is Fig. 1). |
| `make_figures.py` | Redraws Figs. 2–4 from the results files, sized for the page and without built-in titles (the captions carry them). |

All chart text is in Times New Roman, like the report. `make_figures.py` uses Liberation Serif, a free font with the same letter widths, where Times New Roman is not installed; the charts in `figures/` were made that way, and running the script on Windows or macOS gives Times New Roman itself.

Every number in the report comes from the results files and the main README.

To redraw the charts:

    python paper/make_figures.py
