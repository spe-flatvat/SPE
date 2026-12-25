"""Extract the observed inputs. Requires openpyxl and Poppler pdftotext."""
import csv
import re
import subprocess
from decimal import Decimal
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "Original"
DATA = ROOT / "Data"
DATA.mkdir(exist_ok=True)
rows = {f"N{i}": [] for i in range(1, 7)}


def add(lane, period, scope, metric, value, unit, source, location, boundary):
    rows[lane].append((period, scope, metric, value, unit, source, location,
                       boundary, "NO"))


def pdf(name):
    return subprocess.check_output(["pdftotext", "-layout", RAW / name, "-"],
                                   text=True, encoding="utf-8")


def numbers(line):
    return [int(value.replace(",", "")) for value in re.findall(r"[0-9][0-9,]*", line)]


source = "mext2025.pdf"
for year, imperial in ((2023, "５"), (2025, "７")):
    page = pdf(source).split("\f")[0]
    section = page.split("２．私立大学短期大学部")[0]
    line = next(line for line in section.splitlines() if f"令和{imperial}年度" in line and
                re.search(r"[0-9],[0-9]{3}", line))
    amounts = numbers(line)
    for metric, value in zip(("tuition", "admission_fee", "facility_fee"), amounts[::3]):
        add("N1", f"FY{year}", "private_undergrad_new_entrant", metric, value,
            "JPY_per_entrant", source, "p1/1(1)/trend",
            "admission-quota-weighted schedule; no national receipts or counts")

source = "mext_school2023.pdf"
school_text = pdf(source)
for index, institution in enumerate(("kindergarten", "elementary", "junior_high", "full_time_high"), 1):
    table = re.search(rf"表４－{str(index).translate(str.maketrans('1234','１２３４'))}\s+[^\n]*支出構成", school_text)
    segment = school_text[table.end():].split("\f")[0]
    for label, metric in (("授業料", "tuition"), ("入学金等", "admission_expenses")):
        line = re.search(rf"^\s*{label}\s+(.*)$", segment, re.M).group(1)
        entries = re.findall(r"([0-9][0-9,]*|…)\s+\([0-9.…]+\)", line)
        assert len(entries) == 2, (institution, line)
        for ownership, entry in zip(("public", "private"), entries):
            value = entry.replace(",", "") if entry != "…" else ""
            add("N1", "FY2023", f"{ownership}_{institution}", metric, value,
                "JPY_per_student_year", source, f"table 4-{index}/{label}",
                "survey per student; blank is undisclosed; admission expenses bundle multiple fees")

source = "census6.xlsx"
sheet = openpyxl.load_workbook(RAW / source, read_only=True, data_only=True)["g_006"]
for index, line in enumerate(sheet.iter_rows(min_row=8, max_row=55, values_only=True), 8):
    assert line[3] == "823_学習塾"
    add("N2", "CY2020", line[0], "cram_school_sales", line[6],
        "million_JPY", source, f"g_006!G{index}",
        "excludes individual proprietors; industry gross sales; transaction overlap unmeasured")
assert rows["N2"][0][3] == 844626 and len(rows["N2"]) == 48

source = "housing2023.pdf"
table = pdf(source).split("１か月当たり家賃（円）")[1]
values = numbers(next(line for line in table.splitlines() if re.match(r"\s*2023年\s", line)))[1:]
assert len(values) == 6 and values[0] == 59656
for tenure, value in zip(("all", "public", "UR_public_corporation",
                          "private_wood", "private_nonwood", "employer"), values):
    add("N3", "2023-10-01", tenure, "monthly_residential_rent", value,
        "JPY_per_rental_dwelling_month", source, "Table 7/2023/monthly",
        "residential-only rental dwellings; no annual national cash or business rent")

source = "land.html"
html = (RAW / source).read_text()
counts = [int(value.replace(",", "")) for value in re.findall(r">([\d,]+)件</td>", html)]
assert len(counts) == 6 and sum(counts[:-1]) == counts[-1]
for scope, value in zip(("land_only", "land_with_building", "used_condo_etc",
                         "farm_land", "forest_land", "all"), counts):
    add("N4", "through_2026-03-31", scope, "published_survey_record_count", value,
        "records", source, "提供件数（累計）", "survey publication coverage; never a gross transfer amount")

source = "health_detail.pdf"
medical = next(page for page in pdf(source).split("\f") if "補てん状況把握結果①" in page)
for year, block in zip((2024, 2023), re.split(r"令和[６５]年度", medical)[1:]):
    lines = {key: next(line for line in block.splitlines() if label in line)
             for key, label in (("fee_addon", "報酬上乗せ分"), ("burden", "５％相当負担額"),
                                ("revenue", "医業・介護収益（C）"))}
    columns = [re.findall(r"([\d,]+)千円", line) for line in lines.values()]
    assert all(len(column) == 5 for column in columns)
    rates = re.findall(r"(\d+\.\d+)%", next(line for line in block.splitlines() if "補てん率" in line))
    assert len(rates) == 5
    for scope, amounts, rate in zip(("medical_all", "hospital", "clinic", "dental", "pharmacy"),
                                    zip(*columns), rates):
        amounts = [int(amount.replace(",", "")) for amount in amounts]
        assert abs(Decimal(amounts[0]) * 100 / amounts[1] - Decimal(rate)) < Decimal("0.2")
        for metric, value in zip(lines, amounts):
            add("N5", f"FY{year}", scope, metric, value, "thousand_JPY_per_facility_year",
                source, "p6/結果①", "weighted survey mean; hospital and clinic overlap medical_all")
        add("N5", f"FY{year}", scope, "compensation_rate", rate, "percent",
            source, "p6/結果①", "as published; sample ratio, not national tax exposure")

source = "sna.xlsx"
sheet = openpyxl.load_workbook(RAW / source, data_only=True)["年度"]
for year, column in ((2023, "AE"), (2024, "AF")):
    for lane, row, metric in (("N1", 17, "education_consumption"), ("N3", 11, "housing_and_utilities"),
                               ("N3", 24, "owner_imputed_rent"), ("N5", 13, "health_consumption"),
                               ("N6", 19, "insurance_and_financial_consumption")):
        cell = f"{column}{row}"
        add(lane, f"FY{year}", "domestic_household", metric, sheet[cell].value,
            "billion_JPY", source, f"年度!{cell}", "broad SNA aggregate; not a tax base")
    add("N1", f"FY{year}", "domestic_household", "household_consumption",
        sheet[f"{column}22"].value, "billion_JPY", source, f"年度!{column}22",
        "reference denominator before excluding owner imputed rent")

source = "io_domestic.xlsx"
domestic = openpyxl.load_workbook(RAW / source, read_only=True, data_only=True).active
product_rows = {
    3185: ("N6", "public_FISIM"), 3186: ("N6", "private_FISIM"),
    3187: ("N6", "public_fees"), 3188: ("N6", "private_fees"),
    3189: ("N6", "life_insurance"), 3190: ("N6", "nonlife_insurance"),
    3191: ("N4", "brokerage_etc"), 3192: ("N4", "property_management"),
    3193: ("N3", "real_estate_leasing_industry"), 3195: ("N3", "residential_rent"),
    3196: ("N3", "owner_imputed_rent"), 3644: ("N2", "cram_and_prep_school"),
    3668: ("N3", "household_consumption_reference"),
}
for index, items in enumerate(domestic.iter_rows(min_row=3185, max_row=3668, values_only=True), 3185):
    if 3391 <= index <= 3415:
        add("N1", "CY2020", f"JP/{items[6]}", "domestic_education_output", items[11],
            "billion_JPY", source, f"{domestic.title}!L{index}",
            f"{items[7]}; industry output including non-market activity where applicable")
    if index in product_rows:
        lane, metric = product_rows[index]
        add(lane, "CY2020", "JP", metric, items[11], "billion_JPY",
            source, f"{domestic.title}!L{index}",
            f"{items[7]}; domestic output by product, household line is a reference only")

source = "io2020.xlsx"
output = openpyxl.load_workbook(RAW / source, read_only=True, data_only=True).active
household_codes = {
    "5311011": ("N6", "public_FISIM"), "5311012": ("N6", "private_FISIM"),
    "5311013": ("N6", "public_fees"), "5311014": ("N6", "private_fees"),
    "5312011": ("N6", "life_insurance"), "5312021": ("N6", "nonlife_insurance"),
    "5511011": ("N4", "brokerage_and_management"), "5511021": ("N3", "real_estate_leasing_industry"),
    "5521011": ("N3", "residential_rent"), "5531011": ("N3", "owner_imputed_rent"),
    "6311011": ("N1", "public_school_education"), "6311021": ("N1", "private_school_education"),
    "6799031": ("N2", "personal_instruction_including_cram_schools"),
}
household_values = {}
for index, items in enumerate(output.iter_rows(min_row=3, max_col=16, values_only=True), 3):
    code = items[0]
    if items[1] != "721100" or code not in household_codes:
        continue
    assert code not in household_values and not items[2].strip()
    lane, metric = household_codes[code]
    household_values[code] = Decimal(str(items[15]))
    add(lane, "CY2020", "JP/domestic_household_IO", metric, items[15], "billion_JPY",
        source, f"Sheet1!P{index}; row_code={code}; demand_code=721100",
        "purchaser price household allocation; absent cells are not treated as zeros")
assert household_values["5521011"] == Decimal("14898.4")
assert household_values["5531011"] == Decimal("52214.3")
assert household_values["5311014"] == Decimal("3506.6")

header = ("period", "scope", "metric", "value", "unit", "original", "location",
          "boundary", "eligible_for_OBSERVED_BASE")
for lane, entries in rows.items():
    assert len(set((row[0], row[1], row[2]) for row in entries)) == len(entries)
    with (DATA / f"{lane}.csv").open("w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([header, *entries])
    print(f"{lane}: {len(entries)} rows")

diagnostics = ROOT / "Diagnostics"
diagnostics.mkdir(exist_ok=True)
education = Decimal(str(sheet["AF17"].value)) / 1000
market_reference = (Decimal(str(sheet["AF22"].value)) -
                    Decimal(str(sheet["AF24"].value))) / 1000
assert education == Decimal("7.0073") and market_reference == Decimal("276.7896")
with (diagnostics / "M24c_EDU_Upper_Bound.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(("category", "numerator_trn", "numerator_source", "denominator_trn",
                     "denominator_source", "period", "unit", "status", "overlap_removed", "scope_note"))
    writer.writerow(("EDU", education, "Original/sna.xlsx 年度!AF17", market_reference,
                     "Original/sna.xlsx 年度!AF22 minus AF24", "FY2024", "trn_nominal",
                     "UPPER_BOUND_DIAGNOSTIC", "NOT_SEPARATED",
                     "Dom. household education consumption incl. previously taxed services. Existing M24c upper bound only."))
