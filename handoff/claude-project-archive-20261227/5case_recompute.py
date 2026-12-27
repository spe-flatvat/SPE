#!/usr/bin/env python3
"""SPE 5案比較 再計算スクリプト（作業用・参考。正式な成果物ではない）

目的
  (A) シミュレーション条件仕様書 v5 (Project: claude/シミュレーション条件仕様書_v5.md) の式を
      そのままコード化し、§8 の2055年結果表（5案）を再現できるか確かめる。
  (B) GitHub spe-flatvat/spe main (a40f070e) の v6 エンジン関数 (engine/prototype.py,
      engine/m14_wage_anchor.py) を呼び出して、F施策を2026年を計算に含める形で走らせ、(A) と照合する。

使い方
  python3 spe_5case_recompute.py [path/to/spe/engine]
  引数省略時は /home/claude/spe-flatvat/spe/engine を使う。(B) はそのディレクトリが無ければ省略する。
  リポジトリへの書込みはしない。外部ライブラリ不要。

計算規約（v5 の再現に必要だった取り扱い。仕様書に明記されていないものは「仮定」）
  1. 2026年を1期間目として計算する（2026〜2055年の30期間）。2026年の石油ショック -3% を含む。
     初期値（実質GDP580、人口1.215億 ほか）は「2026年の期首値」として扱う。            [仮定]
     CAGR は 30期間で割る（v5 §8 の数値がこの割り方と一致）。
  2. 移民：Fは 2030年より前 0 / 2030-2034年 線形に増加（2030:1/5 ... 2034:5/5）/ 2035年以降 40万人。
     (v6仕様書 4.1.1 F施策の記載。増加の刻みは仮定)
     F以外は同じ形で定常 35.7万人。F以外の段階は仮定。                                   [仮定]
  3. 賃金アンカーは 2026年 400万円 → 2055年の値の2点を幾何補間（v6仕様書の複数アンカー年は値が未記載）。
  4. リスクショック：2027年 -5% / 2031年 -3% / 2029年起点3年毎 -1% / 2027年起点隔年 -0.5%。
     2026年は石油ショック -3% のみ（気候・災害は始まっていない）。インフレ上乗せは 2026年 +2pp, 2027年 +5pp。
  5. 税収：前年×(1+名目成長率×弾性値)、上限は名目GDPの30%、2031年は×0.90。
     歳出：前年×(1+歳出成長率)、国債発行=max(歳出-税収,0)。
  6. 弾性値の区切り（F: 〜2032年1.5 / 2033-2040年1.7 / 2041年〜2.0）は近似。
  [注意] 比較用の参考計算であり、予測ではない。パラメータの出所タグは v5 仕様書 §0-1 を参照。
"""
import sys
from pathlib import Path

ALPHA, PHI = 0.35, 0.15
SPEC = {  # v5 §8 (real GDP 兆円, CAGR %, population 万人)
    "F": (661.9, 0.44, 8458), "R4": (498.5, -0.50, 8275), "N3": (493.7, -0.54, 8334),
    "N": (421.9, -1.06, 8268), "S": (381.4, -1.39, 8298),
}
WAGE_2055 = {"F": 860, "N3": 720, "N": 335, "S": 472, "R4": 464}
LABEL = {"F": "F施策", "R4": "R4施策", "N3": "N3施策", "N": "Noble Shift", "S": "現状維持"}


def drag_pp(t):  # エイジングドラッグ (pp)  v5 §7
    return -0.0525 if t <= 2032 else -0.8123 if t <= 2043 else -0.3737 if t <= 2045 else -0.1683


def risk_pct(t):  # リスクによる実質GDPの押し下げ (%)  v5 §3
    s = 0.0
    if t == 2026: s += 3
    if t == 2027: s += 5
    if t == 2031: s += 3
    if t >= 2029 and (t - 2029) % 3 == 0: s += 1
    if t >= 2027 and (t - 2027) % 2 == 0: s += 0.5
    return s


def infl_extra(t):
    return {2026: 0.02, 2027: 0.05}.get(t, 0.0)


def migration(case, t):
    peak = 400_000 if case == "F" else 357_000
    if t < 2030: return 0
    if t >= 2035: return peak
    return peak * (t - 2029) / 5


def wage(case, t):
    return 400 * (WAGE_2055[case] / 400) ** ((t - 2026) / 29)


def growth_pct(case, t):  # 基調＋施策効果 (%)  v5 §4
    if case == "F":
        cons = 0.3 if t <= 2027 else 0.5 if t <= 2031 else 0.7
        inv = 0.3 if t <= 2029 else 0.5
        edu = 0.3 if t >= 2028 else 0.0
        return 1.0 + cons + inv + edu
    if case == "N3":
        inv = 0.3 if t <= 2029 else 0.5
        edu = 0.3 if t >= 2028 else 0.0
        tax_shock = 0.6 if t in (2030, 2032, 2034, 2038, 2040) else 0.0
        return 1.0 - 0.2 + inv + edu - tax_shock
    if case == "N":
        return 0.95
    if case == "S":
        return 1.0 if t <= 2034 else 0.6 if t <= 2044 else 0.3
    return 1.3 + (0.4 if t >= 2041 else 0.0)  # R4 (緊急是正条項は2041年発動で固定。発動判定自体は再計算していない)


# ---------------------------------------------------------------- (A) v5 式の独立実装（実質GDP・人口のみ）
def run_v5(case):
    real, pop, births, deaths = 580.0, 121_500_000.0, 640_000.0, 1_590_000.0
    w_prev = wage(case, 2026)
    for t in range(2026, 2056):
        w = wage(case, t)
        wg = w / w_prev - 1
        w_prev = w
        births *= 0.975 * (1 + PHI * wg)
        deaths *= 1.015
        new_pop = pop + births - deaths + migration(case, t)
        pg = new_pop / pop - 1
        pop = new_pop
        g = growth_pct(case, t) - risk_pct(t) + (1 - ALPHA) * (pg * 100 + drag_pp(t))
        real *= 1 + g / 100
    cagr = ((real / 580) ** (1 / 30) - 1) * 100
    return real, cagr, pop / 1e4


# ---------------------------------------------------------------- (B) v6エンジン関数でF施策を実行
def run_engine_F(engine_dir, include_2026=True):
    sys.path.insert(0, str(engine_dir))
    from prototype import SimulationState, transition_year, transition_year_demographics
    from m14_wage_anchor import wage_growth_rate

    first = 2026 if include_2026 else 2027
    st = SimulationState(year=first - 1, real_gdp=580.0, nominal_gdp=600.0, tax_revenue=80.0,
                         expenditure=108.0, population=121_500_000, deaths=1_590_000, births=640_000)
    anchors = {2026: 400.0, 2055: 860.0}
    max_ratio = 0.0
    for t in range(first, 2056):
        wg = 0.0 if t == 2026 else wage_growth_rate(anchors, t)
        m = migration("F", t)
        dem = transition_year_demographics(previous_state=st, death_rate_coefficient=1.015,
                                           birth_decline_coefficient=0.975, phi=PHI,
                                           real_wage_growth_rate=wg, net_migration=m)
        pg = dem.population / st.population - 1
        g = growth_pct("F", t) / 100
        # growth_pct は基調1.0を含むので、エンジンには base=0.01 と効果を分けて渡す
        cons = (0.3 if t <= 2027 else 0.5 if t <= 2031 else 0.7) / 100
        inv = (0.3 if t <= 2029 else 0.5) / 100
        edu = (0.3 if t >= 2028 else 0.0) / 100
        el = 1.5 if t <= 2032 else 1.7 if t <= 2040 else 2.0
        eg = 0.025 if t <= 2034 else 0.015 if t <= 2044 else 0.010
        r = transition_year(st, death_rate_coefficient=1.015, birth_decline_coefficient=0.975, phi=PHI,
                            real_wage_growth_rate=wg, net_migration=m, total_population_growth_rate=pg,
                            aging_drag=drag_pp(t) / 100, base_growth_rate=0.01,
                            consumption_stimulus_effect=cons, investment_promotion_effect=inv,
                            education_effect=edu, risk_shock=risk_pct(t) / 100, alpha=ALPHA,
                            base_inflation_rate=0.02, risk_event_inflation_impact=infl_extra(t),
                            consumption_tax_transitional_factor=0.0, tax_elasticity=el)
        real = st.real_gdp * (1 + r.real_gdp_growth_rate)
        nom = st.nominal_gdp * (1 + r.nominal_gdp_growth_rate)
        tax = r.tax_revenue_before_cap * (0.9 if t == 2031 else 1.0)
        tax = min(tax, nom * 0.30)
        exp = st.expenditure * (1 + eg)
        st = SimulationState(year=t, real_gdp=real, nominal_gdp=nom, tax_revenue=tax, expenditure=exp,
                             population=dem.population, deaths=dem.deaths, births=dem.births)
        max_ratio = max(max_ratio, tax / nom)
    n = 2055 - first + 1
    return {"real_gdp": st.real_gdp, "cagr": ((st.real_gdp / 580) ** (1 / n) - 1) * 100,
            "pop_man": st.population / 1e4, "tax_gdp_max_pct": max_ratio * 100,
            "bonds_2055": max(st.expenditure - st.tax_revenue, 0.0), "periods": n}


if __name__ == "__main__":
    print("=== (A) v5 式の独立再計算 vs v5 §8 ===")
    print(f"{'案':<12}{'実質GDP':>9}{'v5':>8}{'差%':>7}{'CAGR':>8}{'v5':>7}{'人口(万)':>10}{'v5':>7}{'差':>6}")
    for c in ["F", "R4", "N3", "N", "S"]:
        r, cg, p = run_v5(c)
        s = SPEC[c]
        print(f"{LABEL[c]:<10}{r:9.1f}{s[0]:8.1f}{(r / s[0] - 1) * 100:7.1f}{cg:8.2f}{s[1]:7.2f}{p:10.0f}{s[2]:7d}{p - s[2]:6.0f}")
    eng = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/claude/spe-flatvat/spe/engine")
    if (eng / "prototype.py").is_file():
        print("\n=== (B) v6エンジン関数でF施策（2026年を計算に含める / 含めない） ===")
        for inc in (True, False):
            o = run_engine_F(eng, inc)
            print(f"2026年{'含む' if inc else '含まない'}({o['periods']}期間): 実質GDP {o['real_gdp']:.1f} / CAGR {o['cagr']:+.2f}% / "
                  f"人口 {o['pop_man']:.0f}万 / 税収GDP比最大 {o['tax_gdp_max_pct']:.1f}% / 2055国債 {o['bonds_2055']:.1f}")
        print("v5 §8 F施策: 661.9 / +0.44% / 8458万 / 22.3% / 0")
    else:
        print("\n(B) エンジンディレクトリが見つからないため省略:", eng)
