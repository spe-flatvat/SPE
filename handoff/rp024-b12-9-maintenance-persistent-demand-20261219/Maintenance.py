"""B12-9 decision arithmetic. All inputs precede the investment decision."""
def desired_parts(frame, neutral, wear, prior_demand_bound, growth, level, weak, a, b,
                  reserve=.10, slowdown=.35):
    uplift=max(0.,min(frame,wear)-neutral) if a and not prior_demand_bound else 0.
    signal=max(growth,level) if b else growth
    deduction=frame*min(slowdown,2.*weak)
    addition=min(max(0.,frame-neutral-uplift),frame*min(reserve,2.*signal))
    return uplift,signal,deduction,addition


def unmet_at_capacity(desired,output,capacity):
    return 1.-output/desired if desired>output and output>=capacity else 0.
