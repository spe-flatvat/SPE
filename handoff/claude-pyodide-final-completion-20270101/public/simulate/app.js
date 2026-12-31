"use strict";
(() => {
  const ENGINE = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74";
  const get = id => document.getElementById(id);
  const run = get("run"), stop = get("stop"), status = get("execution"), link = get("export"), record = get("record");
  const POLICY = {SQ: "現行制度（SQ）", F: "F", N3: "N3"};
  const GROWTH = {"0": "0%", "-0.005": "−0.5%"};
  let worker, timer, busy = false, urls = [], cases = [], reference, selected, formal = [], computed = [];

  const nameOf = item => POLICY[item.policy] + "・非労働成長" + GROWTH[item.growth];
  const amount = v => v === 0 ? "0" : v < 0.001 ? v.toExponential(1) : v.toFixed(5);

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
  function note(item) {
    const seen = item.observed;
    if (!seen) return "この条件は試験環境で未検証です。";
    const files = "内部CSV " + seen.csv_identical + "/" + seen.csv_total + " 一致";
    if (seen.csv_identical === seen.csv_total) return "試験環境の実測: 正式値と一致（" + files + "）。";
    const gap = "30年の最大差 GDP " + amount(seen.max_gap_gdp) + "兆円・所得 " + amount(seen.max_gap_income) + "兆円";
    if (Math.max(seen.max_gap_gdp, seen.max_gap_income) <= 1e-6) {
      return "試験環境の実測: 年次値は正式値と一致（" + gap + "）。" + files + "（残りは数値の末尾などに差）。";
    }
    const oku = v => (v * 10000).toFixed(1) + "億円";
    return "試験環境の実測: 正式値と差があります。30年の最大差は GDP 約" + oku(seen.max_gap_gdp) + "、所得 約" +
      oku(seen.max_gap_income) + "。" + files + "。この端末の結果は正式値ではなく参考値です。";
  }
  function clearResult() {
    urls.forEach(u => URL.revokeObjectURL(u)); urls = [];
    for (const a of [link, record]) { a.hidden = true; a.removeAttribute("href"); }
    get("observed").textContent = ""; computed = []; render();
  }
  function select() {
    selected = cases.find(c => c.policy === get("policy").value && c.growth === get("growth").value);
    formal = reference.cases[selected.id].rows.map(([year, real, disposable]) => ({year, real, disposable}));
    get("note").textContent = note(selected);
    run.textContent = nameOf(selected) + "を実計算";
    clearResult();
  }
  function lock(on) { busy = on; run.disabled = on; get("policy").disabled = on; get("growth").disabled = on; }
  function finish(message) {
    worker?.terminate(); worker = undefined; clearInterval(timer);
    lock(false); stop.disabled = true; status.textContent = message;
  }
  stop.onclick = () => { finish("中断しました。最初から再実行できます。"); clearResult(); };
  get("policy").onchange = get("growth").onchange = () => { select(); status.textContent = "待機中"; };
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
  function offer(anchor, name, text, type) {
    const href = URL.createObjectURL(new Blob([text], {type}));
    urls.push(href); anchor.href = href; anchor.download = name; anchor.hidden = false;
  }
  async function compare(item, data) {
    const expected = reference.cases[item.id].csv, differ = [], missing = new Set(Object.keys(expected));
    let identical = 0;
    for (const [path, bytes] of Object.entries(data.files)) {
      const name = path.slice(path.lastIndexOf("/") + 1);
      missing.delete(name);
      if (expected[name] === await SPERelease.digest(bytes)) identical++; else differ.push(name);
    }
    return {csv_total: Object.keys(expected).length, csv_identical: identical,
      csv_differ: differ.sort(), csv_missing: [...missing].sort()};
  }
  async function show(item, data, seconds) {
    const rows = data.result.rows;
    computed = rows.map(row => ({year: row.year, real: Number(row.real), disposable: Number(row.disposable)}));
    render();
    const gap = column => Math.max(...formal.map((row, i) => Math.abs(row[column] - computed[i][column])));
    const gdp = gap("real"), income = gap("disposable"), files = await compare(item, data);
    const last = computed.at(-1);
    get("observed").textContent = "この端末の結果: 2055年度の実質GDP " + last.real.toFixed(3) + "兆円、実質家計可処分所得 " +
      last.disposable.toFixed(3) + "兆円。正式値との30年の最大差: GDP " + gdp.toExponential(2) +
      "兆円、所得 " + income.toExponential(2) + "兆円。内部CSV " + files.csv_identical + "/" + files.csv_total + " 一致。";
    const csv = ["year,real_gdp,household_income_real", ...rows.map(row => [row.year, row.real, row.disposable].join(","))].join("\n") + "\n";
    offer(link, "SPE_" + item.id + "_browser_annual.csv", csv, "text/csv");
    offer(record, "SPE_" + item.id + "_verification.json", JSON.stringify({
      schema: 1, case: item.id, release: data.release, engine: data.engine, finished_at: new Date().toISOString(),
      user_agent: navigator.userAgent, seconds, max_gap_gdp: gdp, max_gap_income: income, ...files,
      wasm_heap_bytes: data.memory?.after_computation ?? null, formal_source: reference.source,
      columns: ["year", "real_gdp", "household_income_real"],
      rows: computed.map(row => [row.year, row.real, row.disposable])
    }, null, 1) + "\n", "application/json");
  }
  run.onclick = async () => {
    if (busy) return;
    const item = selected;
    lock(true); clearResult();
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
      worker.onmessage = async ({data}) => {
        if (worker !== active) return;
        if (data.type === "progress") { status.textContent = data.message; return; }
        if (data.type === "error") { finish("実行停止（" + data.stage + "）。再試行できます。 " + data.message); return; }
        if (data.type !== "result") return;
        const result = data.result;
        if (!result.complete) { finish("STOP " + (result.stop || result.error || "年次出力不足")); return; }
        stop.disabled = true; status.textContent = "正式値と照合中";
        try {
          await show(item, data, Math.round((performance.now() - started) / 1000));
          finish("30年の実計算が完了しました（" + nameOf(item) + "）");
        } catch (error) { finish("実行停止（照合）。再試行できます。 " + error.message); }
      };
      worker.postMessage({type: "run", caseId: item.id, releaseId: release.id});
    } catch (error) { finish("実行停止。再試行できます。 " + error.message); }
  };
  (async () => {
    const release = await SPERelease.open();
    const [listed, table] = await Promise.all([
      SPERelease.json(release, "cases.json"), SPERelease.json(release, "reference.json")]);
    if (release.engine !== ENGINE || listed.engine !== ENGINE || table.engine !== ENGINE) {
      throw Error("Engine v7.0の固定版が一致しません");
    }
    cases = listed.cases; reference = table;
    select();
    lock(false); status.textContent = "待機中";
  })().catch(error => { status.textContent = "配信情報を取得できません。ページを再読込してください。 " + error.message; });
})();
