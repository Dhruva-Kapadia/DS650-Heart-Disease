// Dash supplies React. Renders the 100% stacked risk bar and, on the right,
// either the age box plot or the count-by-age line plot (Age view toggle).
window.age_chart = {
  AgeDistribution: function AgeDistribution({ id, payload }) {
    const h = React.createElement;
    const [focusInfo, setFocusInfo] = React.useState(null);
    const [tip, setTip] = React.useState(null); // hovered point in the line plot
    const view = payload && payload.view === "line" ? "line" : "box";

    // Clear hover text when switching between box and line view.
    React.useEffect(() => {
      setFocusInfo(null);
      setTip(null);
    }, [view]);

    if (!payload || !Array.isArray(payload.stacked) || !Array.isArray(payload.boxes)) {
      return h("div", { id, className: "age-empty" }, "Upload a CSV to see this chart");
    }

    const activeDetail =
      focusInfo ||
      (() => {
        const b0 = payload.boxes[0] && payload.boxes[0].stats;
        const b1 = payload.boxes[1] && payload.boxes[1].stats;
        const s0 = payload.stacked[0];
        const s1 = payload.stacked[1];
        const parts = [];
        if (s0 && s1) {
          parts.push(
            `${payload.factorLabel} — No HD: ${s0.yesPct.toFixed(1)}% (${s0.yesCount.toLocaleString()}/${s0.total.toLocaleString()}) · Yes HD: ${s1.yesPct.toFixed(1)}% (${s1.yesCount.toLocaleString()}/${s1.total.toLocaleString()})`
          );
        }
        if (b0 && b1) {
          parts.push(
            `Median age — No HD: ${b0.median.toFixed(1)} yrs (IQR ${b0.q1.toFixed(0)}–${b0.q3.toFixed(0)}) · Yes HD: ${b1.median.toFixed(1)} yrs (IQR ${b1.q1.toFixed(0)}–${b1.q3.toFixed(0)})`
          );
        }
        if (view === "line" && Array.isArray(payload.linePoints) && payload.linePoints.length) {
          const peak = key =>
            payload.linePoints.reduce((a, b) => (b[key] > a[key] ? b : a));
          const pn = peak("no");
          const py = peak("yes");
          return `Most common age — No HD: ${pn.age} (${pn.no.toLocaleString()} patients) · Yes HD: ${py.age} (${py.yes.toLocaleString()} patients)`;
        }
        return parts.join("  |  ");
      })();

    // ---- Left SVG: 100% Stacked Bar Chart (Tableau style) ----------------
    const barW = 300;
    const barH = 330;
    const barM = { top: 22, right: 16, bottom: 38, left: 48 };
    const barPlotW = barW - barM.left - barM.right;
    const barPlotH = barH - barM.top - barM.bottom;
    const barY = pct => barM.top + barPlotH * (1 - Math.max(0, Math.min(100, pct)) / 100);

    const colSpan = barPlotW / Math.max(1, payload.stacked.length);
    const singleBarW = Math.min(54, colSpan * 0.44);

    const stackedSvg = h(
      "svg",
      {
        className: "age-svg",
        viewBox: `0 0 ${barW} ${barH}`,
        role: "img",
        "aria-label": `${payload.stackedTitle} for ${payload.factorLabel}`
      },
      // Y-axis gridlines & labels (0% to 100%)
      ...[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map(t =>
        h(
          "g",
          { key: `pct-${t}` },
          h("line", {
            x1: barM.left,
            x2: barW - barM.right,
            y1: barY(t),
            y2: barY(t),
            className: "age-gridline"
          }),
          h(
            "text",
            {
              x: barM.left - 8,
              y: barY(t) + 3.5,
              textAnchor: "end",
              className: "age-tick-label"
            },
            `${t}%`
          )
        )
      ),
      // Y-axis title
      h(
        "text",
        {
          x: 13,
          y: barM.top + barPlotH / 2,
          textAnchor: "middle",
          transform: `rotate(-90, 13, ${barM.top + barPlotH / 2})`,
          className: "age-axis-title"
        },
        payload.stackedYLabel || "% of Total Count of Heart Disease"
      ),
      // Stacked bars per group ("No", "Yes")
      ...payload.stacked.map((g, idx) => {
        const cx = barM.left + colSpan * (idx + 0.5);
        const x0 = cx - singleBarW / 2;

        // Bottom segment: Factor Present ("Yes" / coral-red like Tableau)
        const presentH = Math.max(0, (g.yesPct / 100) * barPlotH);
        const presentY = barM.top + barPlotH - presentH;

        // Top segment: Factor Absent ("No" / steel-blue like Tableau)
        const absentH = Math.max(0, (g.noPct / 100) * barPlotH);
        const absentY = presentY - absentH;

        const msg = `${payload.factorLabel} (Heart disease: ${g.label}) — Present: ${g.yesPct.toFixed(1)}% (${g.yesCount.toLocaleString()}), Absent: ${g.noPct.toFixed(1)}% (${g.noCount.toLocaleString()})`;

        return h(
          "g",
          {
            key: g.key,
            className: "age-bar-group",
            tabIndex: 0,
            onMouseEnter: () => setFocusInfo(msg),
            onFocus: () => setFocusInfo(msg),
            onClick: () => setFocusInfo(msg)
          },
          presentH > 0 &&
            h("rect", {
              x: x0,
              y: presentY,
              width: singleBarW,
              height: presentH,
              className: "age-bar-present"
            }),
          absentH > 0 &&
            h("rect", {
              x: x0,
              y: absentY,
              width: singleBarW,
              height: absentH,
              className: "age-bar-absent"
            }),
          h(
            "text",
            {
              x: cx,
              y: barH - 12,
              textAnchor: "middle",
              className: "age-cat-label"
            },
            g.label
          )
        );
      })
    );

    // ---- Right SVG: Box Plot (Tableau style) ------------------------------
    const boxW = 310;
    const boxH = 330;
    const boxM = { top: 22, right: 16, bottom: 42, left: 46 };
    const boxPlotW = boxW - boxM.left - boxM.right;
    const boxPlotH = boxH - boxM.top - boxM.bottom;

    const allAgeNums = payload.boxes.flatMap(b => {
      if (!b.stats) return [];
      return [
        b.stats.lowerFence,
        b.stats.upperFence,
        ...(b.stats.outliers || []),
        ...(payload.pointMode === "all" ? b.stats.values || [] : [])
      ];
    });

    const rawMin = allAgeNums.length ? Math.min(...allAgeNums) : 25;
    const rawMax = allAgeNums.length ? Math.max(...allAgeNums) : 85;
    const yMin = Math.max(0, Math.floor((rawMin - 2) / 5) * 5);
    const yMax = Math.ceil((rawMax + 2) / 5) * 5;
    const ageY = val =>
      boxM.top + boxPlotH * (1 - (val - yMin) / Math.max(1, yMax - yMin));

    const ticks = [];
    for (let t = yMin; t <= yMax; t += 5) ticks.push(t);

    const boxColSpan = boxPlotW / Math.max(1, payload.boxes.length);
    const boxWidth = Math.min(52, boxColSpan * 0.42);

    const boxSvg = h(
      "svg",
      {
        className: "age-svg",
        viewBox: `0 0 ${boxW} ${boxH}`,
        role: "img",
        "aria-label": `${payload.boxTitle}`
      },
      // Horizontal gridlines & Age ticks
      ...ticks.map(t =>
        h(
          "g",
          { key: `age-${t}` },
          h("line", {
            x1: boxM.left,
            x2: boxW - boxM.right,
            y1: ageY(t),
            y2: ageY(t),
            className: "age-gridline"
          }),
          h(
            "text",
            {
              x: boxM.left - 8,
              y: ageY(t) + 3.5,
              textAnchor: "end",
              className: "age-tick-label"
            },
            String(t)
          )
        )
      ),
      // Y-axis title ("Age")
      h(
        "text",
        {
          x: 13,
          y: boxM.top + boxPlotH / 2,
          textAnchor: "middle",
          transform: `rotate(-90, 13, ${boxM.top + boxPlotH / 2})`,
          className: "age-axis-title"
        },
        payload.boxYLabel || "Age"
      ),
      // Box plots per group
      ...payload.boxes.map((grp, idx) => {
        const st = grp.stats;
        if (!st) return null;

        const cx = boxM.left + boxColSpan * (idx + 0.5);
        const x0 = cx - boxWidth / 2;
        const yQ3 = ageY(st.q3);
        const yMed = ageY(st.median);
        const yQ1 = ageY(st.q1);
        const yHi = ageY(st.upperFence);
        const yLo = ageY(st.lowerFence);
        const capW = boxWidth * 0.55;

        const summaryText = `${grp.shortLabel} (n=${st.n.toLocaleString()}) — Median: ${st.median.toFixed(1)}, Q1: ${st.q1.toFixed(1)}, Q3: ${st.q3.toFixed(1)}, Whiskers: ${st.lowerFence.toFixed(1)}–${st.upperFence.toFixed(1)}`;
        const lines = grp.label.split("\n");

        return h(
          "g",
          {
            key: grp.key,
            className: "age-box-group",
            tabIndex: 0,
            onMouseEnter: () => setFocusInfo(summaryText),
            onFocus: () => setFocusInfo(summaryText),
            onClick: () => setFocusInfo(summaryText)
          },
          // Vertical whisker line
          h("line", {
            x1: cx,
            x2: cx,
            y1: yHi,
            y2: yLo,
            className: "age-whisker-line"
          }),
          // Top & bottom whisker caps
          h("line", {
            x1: cx - capW / 2,
            x2: cx + capW / 2,
            y1: yHi,
            y2: yHi,
            className: "age-whisker-cap"
          }),
          h("line", {
            x1: cx - capW / 2,
            x2: cx + capW / 2,
            y1: yLo,
            y2: yLo,
            className: "age-whisker-cap"
          }),
          // Lower half of box (Q1 to Median) - darker grey shading like Tableau
          yQ1 > yMed &&
            h("rect", {
              x: x0,
              y: yMed,
              width: boxWidth,
              height: Math.max(1, yQ1 - yMed),
              className: "age-box-lower"
            }),
          // Upper half of box (Median to Q3) - lighter grey shading like Tableau
          yMed > yQ3 &&
            h("rect", {
              x: x0,
              y: yQ3,
              width: boxWidth,
              height: Math.max(1, yMed - yQ3),
              className: "age-box-upper"
            }),
          // Box outline & median bar
          h("rect", {
            x: x0,
            y: yQ3,
            width: boxWidth,
            height: Math.max(2, yQ1 - yQ3),
            className: "age-box-border"
          }),
          h("line", {
            x1: x0,
            x2: x0 + boxWidth,
            y1: yMed,
            y2: yMed,
            className: "age-median-line"
          }),
          // Outliers (or all points if selected)
          ...(payload.pointMode === "all"
            ? (st.values || []).map((v, i) =>
                h("circle", {
                  key: `pt-${i}`,
                  cx: cx + (((i % 7) - 3) * (boxWidth * 0.14)),
                  cy: ageY(v),
                  r: 2.5,
                  fill: grp.color,
                  opacity: 0.45
                })
              )
            : payload.pointMode === "outliers"
            ? (st.outliers || []).map((v, i) =>
                h("circle", {
                  key: `out-${i}`,
                  cx: cx,
                  cy: ageY(v),
                  r: 4,
                  fill: grp.color
                })
              )
            : []),
          // X-axis group labels
          h(
            "text",
            {
              x: cx,
              y: boxH - 20,
              textAnchor: "middle",
              className: "age-cat-label"
            },
            ...lines.map((ln, li) =>
              h("tspan", { key: li, x: cx, dy: li === 0 ? 0 : 13 }, ln)
            )
          )
        );
      })
    );

    // ---- Right SVG (alternative): count-by-age line plot -------------------
    const pts = Array.isArray(payload.linePoints) ? payload.linePoints : [];
    const lnW = 310;
    const lnH = 330;
    const lnM = { top: 22, right: 16, bottom: 42, left: 52 };
    const lnPlotW = lnW - lnM.left - lnM.right;
    const lnPlotH = lnH - lnM.top - lnM.bottom;

    const ageMin = pts.length ? pts[0].age : 0;
    const ageMax = pts.length ? pts[pts.length - 1].age : 1;
    const countMax = pts.length ? Math.max(...pts.map(p => Math.max(p.no, p.yes))) : 1;

    // "Nice" y-axis step so ticks land on round numbers.
    const rawStep = countMax / 7;
    const mag = Math.pow(10, Math.floor(Math.log10(Math.max(1, rawStep))));
    const yStep = [1, 2, 2.5, 5, 10].map(m => m * mag).find(v => v >= rawStep) || mag * 10;
    const yTop = Math.max(yStep, Math.ceil(countMax / yStep) * yStep);

    const lnX = a => lnM.left + lnPlotW * ((a - ageMin) / Math.max(1, ageMax - ageMin));
    const lnY = v => lnM.top + lnPlotH * (1 - v / yTop);

    const yTicks = [];
    for (let t = 0; t <= yTop + 1e-9; t += yStep) yTicks.push(t);
    const xTicks = [];
    for (let t = Math.ceil(ageMin / 10) * 10; t <= ageMax; t += 10) xTicks.push(t);

    const series = [
      { key: "no", label: "No heart disease", cls: "age-line--no", color: "#2a78d6" },
      { key: "yes", label: "Heart disease", cls: "age-line--yes", color: "#d9541e" }
    ];

    const tipEl = (() => {
      if (!tip) return null;
      const tw = 132;
      const th = 30;
      let tx = tip.x + 8;
      if (tx + tw > lnW - 2) tx = tip.x - tw - 8;
      let ty = tip.y - th - 6;
      if (ty < 2) ty = tip.y + 8;
      return h(
        "g",
        { key: "tip", pointerEvents: "none" },
        h("rect", { x: tx, y: ty, width: tw, height: th, rx: 4, className: "age-tip-box" }),
        h("text", { x: tx + 7, y: ty + 12, className: "age-tip-text", fontWeight: 600 }, tip.line1),
        h("text", { x: tx + 7, y: ty + 24, className: "age-tip-text" }, tip.line2)
      );
    })();

    const lineSvg = h(
      "svg",
      {
        className: "age-svg",
        viewBox: `0 0 ${lnW} ${lnH}`,
        role: "img",
        "aria-label": payload.lineTitle || "Patients by age",
        onMouseLeave: () => setTip(null)
      },
      // Horizontal gridlines & count ticks
      ...yTicks.map(t =>
        h(
          "g",
          { key: `cnt-${t}` },
          h("line", { x1: lnM.left, x2: lnW - lnM.right, y1: lnY(t), y2: lnY(t), className: "age-gridline" }),
          h(
            "text",
            { x: lnM.left - 8, y: lnY(t) + 3.5, textAnchor: "end", className: "age-tick-label" },
            t.toLocaleString()
          )
        )
      ),
      // Age ticks along the bottom
      ...xTicks.map(t =>
        h(
          "text",
          { key: `ax-${t}`, x: lnX(t), y: lnH - lnM.bottom + 14, textAnchor: "middle", className: "age-tick-label" },
          String(t)
        )
      ),
      // Axis titles
      h(
        "text",
        {
          x: 12,
          y: lnM.top + lnPlotH / 2,
          textAnchor: "middle",
          transform: `rotate(-90, 12, ${lnM.top + lnPlotH / 2})`,
          className: "age-axis-title"
        },
        payload.lineYLabel || "Number of patients"
      ),
      h(
        "text",
        { x: lnM.left + lnPlotW / 2, y: lnH - 8, textAnchor: "middle", className: "age-axis-title" },
        payload.lineXLabel || "Age (years)"
      ),
      // One 2px line per group
      ...series.map(sr =>
        h("polyline", {
          key: `line-${sr.key}`,
          points: pts.map(p => `${lnX(p.age)},${lnY(p[sr.key])}`).join(" "),
          className: `age-line ${sr.cls}`
        })
      ),
      // One dot per age
      ...series.flatMap(sr =>
        pts.map(p =>
          h("circle", {
            key: `dot-${sr.key}-${p.age}`,
            cx: lnX(p.age),
            cy: lnY(p[sr.key]),
            r: 2.4,
            className: "age-dot",
            style: { fill: sr.color, stroke: "#ffffff" }
          })
        )
      ),
      // Larger invisible hit targets carry the per-point tooltip
      ...series.flatMap(sr =>
        pts.map(p => {
          const cx = lnX(p.age);
          const cy = lnY(p[sr.key]);
          const ageText = `Age ${p.age}`;
          const line2 = `${sr.label}: ${p[sr.key].toLocaleString()}`;
          const show = () => {
            setTip({ x: cx, y: cy, line1: ageText, line2 });
            setFocusInfo(`${ageText} — ${line2} patients`);
          };
          return h("circle", {
            key: `hit-${sr.key}-${p.age}`,
            cx,
            cy,
            r: 6,
            className: "age-hit",
            tabIndex: 0,
            onMouseEnter: show,
            onFocus: show,
            onClick: show
          });
        })
      ),
      tipEl
    );

    const rightPanel =
      view === "line"
        ? h(
            "div",
            { className: "age-subpanel" },
            h("div", { className: "age-subpanel-title" }, payload.lineTitle),
            h("div", { className: "age-subpanel-colhead" }, payload.lineHeader),
            lineSvg,
            h(
              "div",
              { className: "age-legend" },
              ...series.map(sr =>
                h(
                  "span",
                  { key: `lg-${sr.key}`, className: "age-legend-item" },
                  h("span", { className: "age-swatch age-swatch--line", style: { background: sr.color } }),
                  sr.label
                )
              )
            )
          )
        : h(
            "div",
            { className: "age-subpanel" },
            h("div", { className: "age-subpanel-title" }, payload.boxTitle),
            h("div", { className: "age-subpanel-colhead" }, payload.boxHeader),
            boxSvg
          );

    return h(
      "div",
      { id, className: "age-viz-wrap" },
      h(
        "div",
        { className: "age-dual-grid" },
        // Left sub-panel: Stacked bar chart
        h(
          "div",
          { className: "age-subpanel" },
          h("div", { className: "age-subpanel-title" }, payload.stackedTitle),
          h(
            "div",
            { className: "age-subpanel-colhead" },
            payload.stackedSubtitle
          ),
          stackedSvg,
          h(
            "div",
            { className: "age-legend" },
            h(
              "span",
              { className: "age-legend-item" },
              h("span", { className: "age-swatch age-swatch--present" }),
              `${payload.factorLabel} (Present)`
            ),
            h(
              "span",
              { className: "age-legend-item" },
              h("span", { className: "age-swatch age-swatch--absent" }),
              `Other / Absent`
            )
          )
        ),
        // Right sub-panel: box plot or line plot, chosen by the Age view toggle
        rightPanel
      ),
      h("div", { className: "age-detail", "aria-live": "polite" }, activeDetail)
    );
  }
};