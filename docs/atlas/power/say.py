"""One place for every step of the Power atlas: walks_*.py say it once, here it becomes what the engine of docs/atlas/afe wants.

step(name, wires, what goes there, what next, l=under the name in the list, b=the way here, z=what it is for, w=[(parts, what they do here, why these)],
     k=[(group, words, parts)], own=1: only the parts of the step are bright, road=[(source, net, name, parts or "" = all of the step, parts it goes through)],
     local=1: every small part is a goal of the way, apart=1: two ways one above the other)
wires: 'U101.3' or 'D302.1+U303.8' = the net of these pins, the pins are its source; 'GND@' = the ground. {U101} in the texts becomes a button."""
import collections

NEED = ("l", "b", "z", "w")


def step(t, spec, what, then, k=(), own=0, road=(), local=0, apart=0, **say):
    assert set(say) == set(NEED), (t, set(say) ^ set(NEED)); return dict(t=t, spec=spec, what=what, then=then, k=list(k), own=own, road=[(*r, *("", "")[len(r) - 3:]) for r in road], local=local, apart=apart, **say)


def walk(short, title, about, *groups):
    """groups: (name, how this part works, steps)"""
    return dict(short=short, title=title, about=list(about), groups=groups)


def load():
    import walks_in, walks_aon, walks_dig, walks_p18, walks_n18, walks_sup, walks_fan
    return collections.OrderedDict((k, m.WALK) for k, m in (("in", walks_in), ("aon", walks_aon), ("dig", walks_dig), ("p18", walks_p18), ("n18", walks_n18), ("sup", walks_sup), ("fan", walks_fan)))


def partly():
    """steps that show only a part of what hangs on their net"""
    import walks_fan
    return walks_fan.PARTLY
