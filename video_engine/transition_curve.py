"""Deterministic eased scene transition weights."""
def transition_weight(t,start,duration,curve="smooth"):
    if duration<=0:raise ValueError("Invalid duration")
    x=max(0,min(1,(t-start)/duration))
    if curve=="linear":return x
    if curve=="smooth":return x*x*(3-2*x)
    if curve=="ease_in":return x*x
    if curve=="ease_out":return 1-(1-x)**2
    raise ValueError("Unknown curve")
