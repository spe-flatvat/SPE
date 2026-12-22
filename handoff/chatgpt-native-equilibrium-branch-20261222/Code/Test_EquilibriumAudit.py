from EquilibriumAudit import project, regime
assert [project(x,4) for x in (-7,0,2,4,9)] == [0,0,2,4,4]
for raw,due in ((float("nan"),4),(5,-1),(float("inf"),4)):
    try:
        project(raw,due)
    except ValueError:
        continue
    raise AssertionError((raw,due))
assert regime(10,10,13,5,1,1,7,9,10)=="DUE|LIQUIDITY|DEMAND"
assert regime(10,7,7,5,5,8,7,10,10)=="FUNDS|FULL|CAPACITY"
assert regime(10,10,11,0,0,8,0,10,10)=="DUE|NO_DEMAND|CAPACITY"
print("artificial checks 11/11")
