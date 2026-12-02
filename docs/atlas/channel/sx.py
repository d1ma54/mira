# tiny s-expression parser: parse(text) -> nested lists of str
import re
TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
def parse(s):
    st = [[]]
    for m in TOK.finditer(s):
        t = m.group(0)
        if t == '(': st.append([])
        elif t == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0][0]
def find(node, head):
    return [c for c in node if isinstance(c, list) and c and c[0] == head]
