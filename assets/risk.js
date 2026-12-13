// Dash supplies React. Each row is drawn directly with SVG primitives.
window.risk_chart = {
  RiskGaps: function RiskGaps({id, rows}) {
    const h = React.createElement;
    const [selected, select] = React.useState(null);
    if (!rows.length) return h("div", {id});
    const active = rows.find(r => r.label === selected) || rows[0];
    const pct = x => x.toFixed(1) + "%";
    const counts = x => x.count.toLocaleString("en-US") + " of " + x.total.toLocaleString("en-US");
    const detail = r => r.label + " · Without: " + counts(r.no) + "  |  With: " + counts(r.yes);
    const ticks = [0,25,50,75,100];
    return h("div", {id},
      h("div", {className:"rg-line rg-head"}, h("span",null,"Factor"),
        h("div",{className:"rg-axis"}, ...ticks.map(t=>h("span",{key:t,style:{left:t+"%"}},t+"%"))),
        h("span",{className:"rg-no"},"● Without"), h("span",{className:"rg-yes"},"◆ With"),h("span",null,"Gap (pp)")),
      ...rows.map(r=>{
        const a = pct(r.no.pct), b = pct(r.yes.pct);
        const gap = (r.gap>0?"+":"") + r.gap.toFixed(1);
        return h("button",{key:r.label,type:"button",className:"rg-line rg-row",
          "aria-label":detail(r)+", "+a+" versus "+b+", gap "+gap+" percentage points",
          "aria-pressed":active===r, onFocus:()=>select(r.label), onClick:()=>select(r.label),
          onMouseEnter:()=>select(r.label)},
          h("span",null,r.label),
          h("svg",{width:"100%",height:36,"aria-hidden":true,style:{overflow:"visible"}},
            ...ticks.map(t=>h("line",{key:t,x1:t+"%",x2:t+"%",y1:0,y2:36,stroke:"#dbe3ec"})),
            h("line",{x1:a,x2:b,y1:18,y2:18,stroke:"#889cb1",strokeWidth:3}),
            h("circle",{cx:a,cy:18,r:6,fill:"#2a78d6"}),
            h("svg",{x:b,y:18,overflow:"visible",width:1,height:1},
              h("path",{d:"M0 -7L7 0L0 7L-7 0Z",fill:"#d9541e",stroke:"white"}))),
          h("span",{className:"rg-no"},a),h("span",{className:"rg-yes"},b),h("strong",null,gap));
      }),
      h("div",{className:"rg-detail","aria-live":"polite"},detail(active)),
      h("div",{className:"rg-note"},"With and without refer to heart disease. Gap = with − without in percentage points. Hover or tap for counts. Only factors with valid data in both groups appear.")
    );
  }
};
