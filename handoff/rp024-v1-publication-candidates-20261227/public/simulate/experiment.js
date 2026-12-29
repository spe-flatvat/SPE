"use strict";
const Experiment = (() => {
  const damaging = new Set(["TAIWAN","NANKAI","COMPOUND"]);
  function apply(item, launch, inputs={}) {
    const {growth="",share="",fRelief="",n3Corporate=""}=inputs;
    if(typeof growth!=="string" || (growth!=="" && !/^-?(?:0(?:\.\d{1,3})?|0?\.\d{1,3})$/.test(growth))) {
      throw Error("技術成長率は−0.5〜0.1の範囲で小数第3位まで入力してください。");
    }
    const rate=Number(growth);
    if(rate< -0.5||rate>0.1)throw Error("技術成長率の試験範囲は年−0.5〜0.1%です。");
    if(share!==""&&share!=="75")throw Error("公的復旧配分は標準または75%を選択してください。");
    if(share&&(!damaging.has(item.risk)||launch.env.SPE_RISK_RECON!=="FUNDED")){
      throw Error("公的復旧配分は、資金付き復旧を行うリスクケースで選択できます。");
    }
    const overrides={};
    if(growth!==""&&Number(launch.env.SPE_AC_GROWTH)!==rate/100)overrides.SPE_AC_GROWTH=(rate/100).toFixed(5);
    if(share&&launch.env.SPE_RISK_PUBLIC_SHARE!=="0.75")overrides.SPE_RISK_PUBLIC_SHARE="0.75";
    if (fRelief) {
      if (fRelief !== "T30" || item.policy !== "F" ||
          launch.env.SPE_F_PREMIUM_RELIEF !== "T40" || launch.env.SPE_F_PREMIUM_FUND !== "STATE") {
        throw Error("Fの保険料軽減は国庫負担のT40標準からT30へ変更できます。");
      }
      overrides.SPE_F_PREMIUM_RELIEF = fRelief;
    }
    if (n3Corporate) {
      if (!["DIRECT20", "STAT_RATIO"].includes(n3Corporate) || item.policy !== "N3" ||
          launch.env.SPE_CORPORATE_DIAGNOSTIC !== "COMMON" || launch.env.SPE_N3_CORP_RATE) {
        throw Error("N3の法人税率感度には共通法人税計算の標準設定が必要です。");
      }
      overrides.SPE_N3_CORP_RATE = n3Corporate;
    }
    const altered=Object.keys(overrides).length>0;
    return {launch:altered?{...launch,env:{...launch.env,...overrides}}:launch,overrides,altered};
  }
  return {apply};
})();
