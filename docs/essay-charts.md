# How to publish an essay chart

A reader should be able to understand the comparison, unit, period and source without opening the chart. Use a single, evidence-based headline. Keep the accompanying paragraph free to explain why it matters.

## Add a figure

1. Choose a short lowercase slug with hyphens. Copy one of the [existing chart definitions](../site/imbalance/charts) to `site/imbalance/charts/<slug>.json`. Give one source or vintage its own definition.
2. Replace the content and data. Verify the numbers against the source, including signs, periods, denominators, estimates and rounding. Add a test for the new series or a frozen reference to [the historical checks](../tools/test_chart_history.py).
3. Put a marker like `<!-- chart:china-trade -->` on its own line between paragraphs. Use your slug without the extension. Each page starts at figure 01. Do not paste the rendered HTML back into the essay.
4. Build the site as usual. The [site builder](../tools/site.py) reads each marker and includes the stylesheet and script only on pages that use figures. Invalid specifications stop the build. The essay must use the shared site shell.
5. Review the inline and expanded chart, then publish the source files together. Leave generated `dist/` files out of the commit. A change under `site/` triggers the normal production build.

## Pick a form

| Comparison | Starting file | Data contract |
| --- | --- | --- |
| Annual paths | [china-trade.json](../site/imbalance/charts/china-trade.json) | `lines` takes 2–10 consecutive integer years and 1–4 named series, each with one finite number per year. Choose integer `low`, `high` and positive `step`, a unit suffix and 0–3 decimals. Include the whole range. |
| One ranking with a reference | [income.json](../site/imbalance/charts/income.json) | `ranking` takes descending rows of name, nonnegative dollar value and published gap label. Mark the reference row with `baseline` in the third column and put its name in the top-level `baseline` field. The optional `estimate` names the hatched row. |
| Two series in selected periods | [exports.json](../site/imbalance/charts/exports.json) | `paired-bars` takes up to three rows of period and two nonnegative values, two labels, an axis maximum and tick step. Enter the comparison window and the two reported changes in series order. The visible values use one decimal. |

For catch-up comparisons, ask whether both countries gained ground against a common benchmark. In [the Japan essay](../site/imbalance/charts/japan-us-benchmark.json), we divide the original, unrounded purchasing-power-adjusted GDP per person by the same year's U.S. value and multiply by 100. The shaded gap is the percentage shortfall from that year's U.S. level. A widening gap can coexist with rising output per person. Avoid claims about absolute impoverishment, wages or real growth from a relative GDP measure alone.

The `relative-gdp` view is specific to this 1990–2026 comparison. The source is IMF WEO, October 2026, annual PPPPC data, release 9.0.0. The JSON includes a snapshot URL for the exact release. The three columns of levels are U.S., Japan and Poland. The annual table shows the original dollar convention rounded to the nearest ten. A regression test verifies that all 74 Japan and Poland observations reproduce the original plotted coordinates.

The original Japan–Poland paths and the Setser graphic are archival cases. The first retains the original SVG geometry and the four explicitly labeled dollar amounts. The second displays the supplied image with responsive axes and a link to the untouched original. The separate series in the longer China essay are approximate readings of that image. Keep these three definitions distinct.

For a different measure or geometry, add a reusable view to [the renderer](../tools/essay_charts.py) and its tests. Use [the figure stylesheet](../site/essay-charts.css) and [shared controls](../site/essay-charts.js). Extend the data contract for missing periods, more series, negative bars or unequal time spacing before plotting them. Leave missing observations as gaps. Never silently smooth, interpolate, change the comparison window or rescale a source.

## Write the label and source

- `topic` is a short subject for the figure number line. The `title` states one finding the marks actually show. Reserve causal claims for supported analysis in the essay.
- `measure` states what is measured, the unit, dates and any adjustment or base year the reader needs. Distinguish percent from percentage points, value from volume, mean from median and real from nominal.
- `source` names the provider, series or publication and vintage. Give a stable source link when available by setting `credit` to the precise linked phrase and `url` to the HTTPS address. Include attribution for third-party work.
- `note` explains estimates, exclusions, transformations, exceptional rows and precision. Flag estimates on the chart as well. Keep original qualifications and use only the precision the source supports.
- `alt` summarizes the comparison in plain language, giving the important values and dates. A reader using a screen reader should get the same takeaway. Add a native data table for a multi-series figure.

## Visual rules

- Match the publication’s paper, ink, serif title and sans-serif labels. Use the red accent for the focal series, blue for comparisons, muted bars for context and thin guides. Preserve any color meanings the essay refers to.
- Put values next to the marks or in aligned columns. Use direct names, line patterns, hatching or a text key so color is never the only clue. Separate colliding labels without moving the underlying points.
- Start bars at zero. Use a single labeled scale for comparable series. Keep every tick honest about units and elapsed time. Do not connect years across missing observations.
- On phones, reflow labels into a key or table before shrinking type. The normal page should never require side scrolling. An intentionally enlarged chart can pan inside the dialog. Keep units, estimates and attribution in the expanded view.
- The chart must still explain itself with JavaScript disabled. Hover and touch can reveal detail. Keep all important information available through visible labels or accessible HTML.

## Review before publishing

From the repository root, run the offline checks.

```sh
python -m unittest discover -s tools -p 'test_chart*.py'
```

Build with the normal data checkouts in place and inspect at 320, 390, 768 and 1280 pixels in light and dark mode. Check the first, last and extreme values against the original source. Verify the baseline, all estimate labels, nearby prose, visible source, keyboard access, touch behavior, Escape, return of focus and the original graphic link where applicable. Repeat these checks on the published page. A visual update should leave every historical data test passing without changing its expected values.
