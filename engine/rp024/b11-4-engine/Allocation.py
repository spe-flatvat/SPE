"""Conservative switching of matched domestic demand within realized output."""


def allocate(output, fill, available, ordinary, wear, consumption_increment, repair_work):
    delivered = available * fill
    delivered_ordinary = min(available, ordinary) * fill
    # Preserve executed reconstruction and all policy-investment deliveries.
    room = max(0., output - delivered - repair_work)
    donor = min(max(0., consumption_increment) * fill, room)
    ordinary_order = min(available, ordinary)
    shift = min(donor, max(0., ordinary_order-delivered_ordinary),
                max(0., wear-delivered))
    return shift, donor, delivered_ordinary
