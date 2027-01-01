"""Apply the RP-024 schedule to the fixed VAT ledger in the F subprocess."""


def install(vat, schedule):
    original_rates = vat.rates
    original_sector = vat.sector_account
    original_tax = vat.tax_account

    def rates(year, settings):
        standard, food = original_rates(year, settings)
        if settings["rate"] and settings["food_zero_start"] <= year < settings["food_eight_start"]:
            food = settings.get("food_transition_rate", 0.0)
        return standard, food

    def sector(config, settings, entry, year, standard):
        if entry["kind"] == "SMALL_BUSINESS":
            settings = dict(settings, base_ramp=settings["small_base_ramp"])
        return original_sector(config, settings, entry, year, standard)

    def tax(config, settings, year, nominal):
        defaults = config["defaults"]
        settings = dict(defaults, **settings)
        settings = dict(settings, small_base_ramp=settings["base_ramp"]) | schedule
        ledger, sectors = original_tax(config, settings, year, nominal)
        for row in sectors:
            name = row["sector"]
            for field in ("coverage", "recovery_coverage", "new_input_credit_trn", "output_VAT_fixed_volume_trn"):
                ledger[f"{name}_{field}"] = row[field]
        reference = config["reference"]
        food_share = reference["HH_food_share"]
        basket = (1-food_share)*ledger["standard_rate"] + food_share*ledger["food_rate"]
        basket_2026 = (1-food_share)*.10 + food_share*.08
        ledger["statutory_fixed_basket_index_2026_100"] = 100*(1+basket)/(1+basket_2026)
        return ledger, sectors

    vat.rates = rates
    vat.sector_account = sector
    vat.tax_account = tax

def install_household(vat, policy):
    original = vat.load_dependencies

    def dependencies(*args):
        resolved = original(*args)
        namespace = resolved[1]
        accounts = namespace["annual_accounts"]

        def revised_accounts(c, settings, base, i, flows, p, pm, state, disabled=False):
            if not disabled:
                settings = dict(settings, **policy)
            return accounts(c, settings, base, i, flows, p, pm, state, disabled)

        namespace["annual_accounts"] = revised_accounts
        return resolved

    vat.load_dependencies = dependencies
