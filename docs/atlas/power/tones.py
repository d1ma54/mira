"""The colour of a net: every supply of the card has its own, the same on all pictures; everything else is a signal"""
RAW, FET, FUSE, AIN = "Net-(D101-A1)", "Net-(Q101-D)", "Net-(D102-K)", "Net-(D104-K)"
P5, P3, ISP, ISN, NIN, NEG, FAN = "Net-(D205-K)", "Net-(D206-K)", "Net-(U301-ISP)", "Net-(U301-ISN)", "Net-(U303-VIN)", "Net-(D302-A)", "Net-(U104-OUT)"
M5, M3 = "Net-(U202-IN-)", "Net-(U204-IN-)"                                       # behind the shunt, before the limiter
SW5, SW3, SW1, SW2, SWN = "Net-(C206-Pad2)", "Net-(C220-Pad2)", "Net-(Q301A-S)", "Net-(C302-Pad1)", "Net-(D302-K)"
TONE = {**dict.fromkeys((RAW, FET, FUSE, AIN, "+24V", NIN, FAN, "Net-(D104-A)"), "v24"), "+3V3_AON": "aon", P5: "v5", M5: "v5", "+5V": "v5", P3: "v3", M3: "v3", "+3V3": "v3", **dict.fromkeys((ISP, ISN, "+18V"), "p18"), NEG: "n18", "-18V": "n18", "GND": "gnd", **dict.fromkeys((SW5, SW3, SW1, SW2, SWN, "Net-(U103-SW)"), "sw")}


def tone(net):
    """sw: the point between the two switches of a converter, there the voltage jumps"""
    return TONE.get(net, "sig")
