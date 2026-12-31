"use strict";
(() => {
  const ENGINE = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74";
  const get = id => document.getElementById(id);
  const run = get("run"), stop = get("stop"), status = get("execution"), link = get("export");
  let worker, resultURL, timer, busy = false, formal = [], computed = [];

  function draw(id, column) {
    const canvas = get(id), width = canvas.clientWidth, height = canvas.clientHeight, scale = devicePixelRatio || 1;
    canvas.width = width * scale; canvas.height = height * scale;
    const ctx = canvas.getContext("2d");
    ctx.scale(scale, scale); ctx.font = "11px system-ui";
    const values = [...formal, ...computed].map(row => row[column]).filter(Number.isFinite);
    if (!values.length) return;
    const lower = Math.floor(Math.min(...values) / 25) * 25, upper = Math.ceil(Math.max(...values) / 25) * 25;
    const x = year => 44 + (year - 2026) * (width - 57) / 29;
    const y = value => height - 24 - (value - lower) * (height - 50) / (upper - lower || 1);
    ctx.fillStyle = "#17364e"; ctx.fillText("兆円（固定価格）", 4, 12);
    for (let step = 0; step <= 4; step++) {
      const tick = lower + (upper - lower) * step / 4;
      ctx.fillStyle = "#17364e"; ctx.fillText(tick.toFixed(0), 4, y(tick) + 4);
      ctx.strokeStyle = "#d6e2e8"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(44, y(tick)); ctx.lineTo(width - 13, y(tick)); ctx.stroke();
    }
    ctx.fillText("2026", 44, height - 8); ctx.fillText("2055", width - 36, height - 8);
    function line(rows, color, dash, thickness) {
      ctx.strokeStyle = color; ctx.lineWidth = thickness; ctx.setLineDash(dash); ctx.beginPath();
      rows.forEach((row, i) => i ? ctx.lineTo(x(row.year), y(row[column])) : ctx.moveTo(x(row.year), y(row[column])));
      ctx.stroke(); ctx.setLineDash([]);
    }
    line(computed, "#164b70", [], 3);
    line(formal, "#aa4e21", [6, 5], 2);
  }
  function render() {
    draw("gdp", "real"); draw("income", "disposable");
    const text = v => Number.isFinite(v) ? v.toFixed(2) : "—";
    const by = new Map(computed.map(row => [row.year, row]));
    get("table").innerHTML = "<tr><th>年度</th><th>GDP 公開値</th><th>GDP 実計算</th><th>所得 公開値</th><th>所得 実計算</th></tr>" +
      formal.map(row => "<tr><td>" + [row.year, text(row.real), text(by.get(row.year)?.real),
        text(row.disposable), text(by.get(row.year)?.disposable)].join("</td><td>") + "</td></tr>").join("");
  }
  function clearResult() {
    if (resultURL) URL.revokeObjectURL(resultURL);
    resultURL = undefined; link.hidden = true; link.removeAttribute("href"); get("observed").textContent = "";
    computed = []; render();
  }
  function finish(message) {
    worker?.terminate(); worker = undefined; clearInterval(timer);
    busy = false; stop.disabled = true; run.disabled = false; status.textContent = message;
  }
  stop.onclick = () => { finish("中断しました。最初から再実行できます。"); clearResult(); };
  addEventListener("pagehide", () => { if (worker) finish("終了"); });
  addEventListener("resize", render);

  async function controlled() {
    if (!navigator.serviceWorker) throw Error("HTTPSまたはlocalhostで開いてください");
    await navigator.serviceWorker.register("verified-runtime.js", {updateViaCache: "none"});
    await navigator.serviceWorker.ready;
    if (navigator.serviceWorker.controller) return;
    await new Promise((resolve, reject) => {
      const done = () => { if (navigator.serviceWorker.controller) { clearTimeout(timeout); navigator.serviceWorker.removeEventListener("controllerchange", done); resolve(); } };
      const timeout = setTimeout(() => { navigator.serviceWorker.removeEventListener("controllerchange", done); reject(Error("配信初期化がタイムアウトしました。再読込してください")); }, 15000);
      navigator.serviceWorker.addEventListener("controllerchange", done); done();
    });
  }
  function show(result) {
    computed = result.rows.map(row => ({year: row.year, real: Number(row.real), disposable: Number(row.disposable)}));
    render();
    const gap = column => Math.max(...formal.map((row, i) => Math.abs(row[column] - computed[i][column])));
    const last = computed.at(-1);
    get("observed").textContent = "2055年度、実質GDP " + last.real.toFixed(3) + "兆円、実質家計可処分所得 " +
      last.disposable.toFixed(3) + "兆円。固定公開値との30年の最大差: GDP " + gap("real").toExponential(2) +
      "兆円、所得 " + gap("disposable").toExponential(2) + "兆円。";
    const csv = ["year,real_gdp,household_income_real", ...result.rows.map(row => [row.year, row.real, row.disposable].join(","))].join("\n") + "\n";
    resultURL = URL.createObjectURL(new Blob([csv], {type: "text/csv"}));
    link.href = resultURL; link.download = "SPE_SQ_browser_annual.csv"; link.hidden = false;
  }
  run.onclick = async () => {
    if (busy) return;
    busy = true; run.disabled = true; clearResult();
    const started = performance.now();
    status.textContent = "固定資産の取得を準備中";
    try {
      const release = await SPERelease.open();
      if (release.engine !== ENGINE) throw Error("Engine v7.0の固定版が一致しません");
      await controlled();
      worker = new Worker("worker.js?release=" + release.id);
      const active = worker;
      stop.disabled = false;
      timer = setInterval(() => { get("elapsed").textContent = "経過 " + Math.floor((performance.now() - started) / 1000) + "秒"; }, 500);
      worker.onerror = event => finish("Worker開始エラー。再試行できます。 " + event.message);
      worker.onmessage = ({data}) => {
        if (worker !== active) return;
        if (data.type === "progress") { status.textContent = data.message; return; }
        if (data.type === "error") { finish("実行停止（" + data.stage + "）。再試行できます。 " + data.message); return; }
        if (data.type !== "result") return;
        const result = data.result;
        if (!result.complete) { finish("STOP " + (result.stop || result.error || "年次出力不足")); return; }
        show(result);
        finish("標準SQの30年実計算が完了しました");
      };
      worker.postMessage({type: "run", caseId: "G0_CP_FINAL50_SQ", releaseId: release.id});
    } catch (error) { finish("実行停止。再試行できます。 " + error.message); }
  };
  (async () => {
    const release = await SPERelease.open();
    const reference = await SPERelease.json(release, "reference-sq.json");
    if (release.engine !== ENGINE || reference.engine !== ENGINE) throw Error("Engine v7.0の固定版が一致しません");
    formal = reference.rows.map(([year, real, disposable]) => ({year, real, disposable}));
    render();
    run.disabled = false; status.textContent = "待機中";
  })().catch(error => { status.textContent = "配信情報を取得できません。ページを再読込してください。 " + error.message; });
})();
