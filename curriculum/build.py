"""Authoring helper. Run only with trusted, bundled reference solutions."""

import json
import pathlib
import sys

from checkpoints import checkpoints
from formatting import format_python
from lessons import lessons

course = []


def add(title, cost, base_code, base_cases, transfer_code, transfer_cases=None):
    lesson, implementation, transfer = lessons[title]

    def problem(task, body, checks):
        prompt, worked = task
        cases = [value for value, _ in worked]
        for value in checks:
            if value not in cases:
                cases.append(value)
        code = "def solve(x):\n    " + body.replace("\n", "\n    ")
        code = format_python(code)
        if not code:
            raise ValueError(f"Invalid reference solution for {title}")
        calls = format_python("".join(f"solve({x!r})\n" for x in cases)).splitlines()
        if len(calls) != len(cases):
            raise ValueError(f"Example call wraps for {title}")
        space = {}
        exec(code, space)  # noqa: S102 - trusted bundled solutions only
        import copy

        tests = [[x, space["solve"](copy.deepcopy(x))] for x in cases]
        frames = []

        def trace(frame, event, arg):
            if (
                frame.f_code.co_filename == "<string>"
                and event in ("line", "return")
                and len(frames) < 2000
            ):
                state = {
                    k: repr(v)[:100]
                    for k, v in frame.f_locals.items()
                    if isinstance(v, (list, str, int, float, set, dict, type(None)))
                }
                if event == "return":
                    state["return"] = repr(arg)
                cells = {
                    k: [str(i) for i in v]
                    for k, v in frame.f_locals.items()
                    if isinstance(v, (str, list))
                    and 0 < len(v) <= 12
                    and all(isinstance(i, (int, str, type(None))) for i in v)
                }
                frames.append({"line": frame.f_lineno, "state": state, "cells": cells})
            return trace

        sys.settrace(trace)
        try:
            space["solve"](copy.deepcopy(cases[0]))
        finally:
            sys.settrace(None)
        return {
            "prompt": prompt,
            "exampleNotes": [note for _, note in worked],
            "code": code,
            "tests": tests,
            "frames": frames,
            "calls": calls,
        }

    course.append(
        {
            "phase": p,
            "title": title,
            "lesson": lesson,
            "cost": cost,
            "base": problem(implementation, base_code, base_cases),
            "variant": problem(transfer, transfer_code, transfer_cases or base_cases),
        }
    )


p = "Foundations"
nums = [[4, 2, 4, 1], [3], [], [-4, -2], [1, 2, 3, 4, 5], [0, 0]]
add(
    "Linear scan",
    "O(n) time · O(1) extra space",
    """best=None
for v in x:
    if best is None or v>best: best=v
return best""",
    nums,
    """best=None
count=0
for v in x:
    if best is None or v>best:
        count+=1
        best=v
return count""",
)
add(
    "Recursion",
    "O(n) time and stack",
    "return 1 if x<2 else x*solve(x-1)",
    [4, 0, 1, 7, 9],
    "return 1 if isinstance(x,int) else sum(solve(v) for v in x)",
    [[1, [2, [3]], 4], [], [[], []], [1], [[], 2]],
)
p = "Arrays & strings"
add(
    "Frequency counting",
    "O(n) time · O(1) space for fixed alphabet",
    """counts=[0]*3
for c in x:
    if c in 'abc': counts[ord(c)-97]+=1
return counts""",
    ["cabba", "abc", "zzz", "", "aabbcc"],
    """return sum(x.count(chr(i))%2 for i in range(97,123))<=1""",
    ["aabbc", "abc", "xyyx", "", "zzz"],
)
add(
    "Prefix sums",
    "O(n + queries) time · O(n) space",
    """a,queries=x
s=[0]
for v in a: s.append(s[-1]+v)
return [s[r]-s[l] for l,r in queries]""",
    [[[2, 4, 1], [[1, 3], [0, 2]]], [[], []], [[1], [[0, 0]]], [[-3, 2], [[0, 2]]]],
    """s=[0]
for v in x:s.append(s[-1]+v)
return next((i for i in range(len(x)) if s[i]==s[-1]-s[i+1]),-1)""",
    [[1, 2, 9, 3], [4, 0, 0, 4], [1, 2, 4]] + nums + [[2, 4, 2]],
)
add(
    "In-place compaction",
    "O(n) time · O(1) extra space",
    """w=0
for i,v in enumerate(x):
    if v:
        x[w],x[i]=v,x[w]
        w+=1
return x""",
    nums + [[0, 3, 0, 2]],
    """w=0
for v in x:
    if not w or x[w-1]!=v:
        x[w]=v
        w+=1
del x[w:]
return x""",
    nums + [[1, 1, 2, 2, 1]],
)
p = "Hashing"
add(
    "Hash sets",
    "Expected O(n) time · O(n) space",
    """seen=set()
for v in x:
    if v in seen:return v
    seen.add(v)""",
    nums,
    """seen=set()
for v in x:
    if 6-v in seen:return True
    seen.add(v)
return False""",
    nums + [[3, 3]],
)
add(
    "Hash tables",
    "Expected O(n) time with suitable capacity · O(n) space",
    """t=[[],[],[]]
for k in x:
    if k not in t[k%3]:t[k%3].append(k)
return t""",
    nums,
    """d={}
for k,v in x:d[k]=v
return list(d.values())""",
    [[["a", 1], ["b", 2], ["a", 4]], [], [["x", 2]], [["y", 3], ["y", 0]]],
)
p = "Pointer patterns"
add(
    "Two pointers",
    "O(n) time · O(1) extra space",
    """l,r=0,len(x)-1
while l<r:
    s=x[l]+x[r]
    if s==10:return True
    if s<10:l+=1
    else:r-=1
return False""",
    [[1, 3, 7, 11], [5], [5, 5], [], [-1, 11]],
    """l,r=0,len(x)-1
out=[]
while l<=r:
    if abs(x[l])>abs(x[r]):out.append(x[l]**2);l+=1
    else:out.append(x[r]**2);r-=1
return out[::-1]""",
    [[-5, -1, 2], [], [1], [-3, -2], [0, 4]],
)
add(
    "Sliding window",
    "O(n) time · O(distinct) space",
    """seen=set()
l=best=0
for r,c in enumerate(x):
    while c in seen:
        seen.remove(x[l]);l+=1
    seen.add(c)
    best=max(best,r-l+1)
return best""",
    ["abba", "", "aaaa", "dvdf", "pwwkew"],
    """l=z=best=0
for r,v in enumerate(x):
    z+=v==0
    while z>1:
        z-=x[l]==0;l+=1
    best=max(best,r-l+1)
return best""",
    [[1, 0, 1, 0], [], [0, 0], [1, 1], [0, 1, 1, 1, 0]],
)
links = [[1, 2, 1], [1, 2, -1], [-1], [0], [1, 2, 3, 2]]
add(
    "Fast and slow pointers",
    "O(n) time · O(1) space",
    """s=f=0
while f!=-1 and x[f]!=-1:
    s=x[s];f=x[x[f]]
    if s==f:return True
return False""",
    links,
    """s=f=0
while f!=-1 and x[f]!=-1:
    s=x[s];f=x[x[f]]
    if s==f:
        n=1
        f=x[f]
        while f!=s:n+=1;f=x[f]
        return n
return 0""",
)
p = "Search & sorting"
add(
    "Binary search",
    "O(log n) time · O(1) space",
    """l,r=0,len(x)
while l<r:
    m=(l+r)//2
    if x[m]<5:l=m+1
    else:r=m
return l""",
    [[1, 5, 5, 7], [], [2], [8], [1, 2, 4, 6]],
    """l,r=0,x
while l<r:
    m=(l+r)//2
    if m*m<x:l=m+1
    else:r=m
return l""",
    [17, 0, 1, 9, 123],
)
for name, body in [
    (
        "Insertion sort",
        """for i in range(1,len(x)):
    j=i
    while j and x[j-1]>x[j]:
        x[j-1],x[j]=x[j],x[j-1]
        j-=1""",
    ),
    (
        "Selection sort",
        """for i in range(len(x)):
    j=min(range(i,len(x)),key=x.__getitem__)
    if i!=j:
        x[i],x[j]=x[j],x[i]""",
    ),
    (
        "Bubble sort",
        """for end in range(len(x)-1,0,-1):
    for i in range(end):
        if x[i]>x[i+1]:
            x[i],x[i+1]=x[i+1],x[i]""",
    ),
]:
    add(
        name,
        "O(n²) worst time · O(1) space",
        body + "\nreturn x",
        nums,
        "count=0\n"
        + body.replace("x[i],x[j]=", "count+=1; x[i],x[j]=")
        .replace("x[j-1],x[j]=", "count+=1; x[j-1],x[j]=")
        .replace("x[i],x[i+1]=", "count+=1; x[i],x[i+1]=")
        + "\nreturn count",
        [[3, 1, 2], [2, 2, 1], [], [4, 3, 2, 1]],
    )
merge = """if len(x)<2:return x
m=len(x)//2
a,b=solve(x[:m]),solve(x[m:])
i=j=0
out=[]
while i<len(a) and j<len(b):
    if a[i]<=b[j]:out.append(a[i]);i+=1
    else:out.append(b[j]);j+=1
return out+a[i:]+b[j:]"""
add(
    "Merge sort",
    "O(n log n) time · O(n) space",
    merge,
    nums,
    "a,b=x\n" + merge[merge.index("i=j") :],
    [[[1, 4], [2, 3]], [[], [1]], [[2], [2]], [[], []]],
)
quick = """if not x:return []
p=x[len(x)//2]
a=[v for v in x if v<p]
b=[v for v in x if v==p]
c=[v for v in x if v>p]
"""
add(
    "Quicksort",
    "Average O(n log n) time · worst O(n²)",
    quick + "return solve(a)+b+solve(c)",
    nums,
    """def select(x,k):
    p=x[0]
    a=[v for v in x if v<p]
    c=[v for v in x if v>p]
    if k<len(a):return select(a,k)
    if k>=len(x)-len(c):return select(c,k-len(x)+len(c))
    return p
return select(x,(len(x)-1)//2)""",
    [[3, 1, 4, 2], [3], [2, 2, 1], [4, 2, 5, 1, 3]],
)
p = "Linked lists"
add(
    "Link reversal",
    "O(n) time · O(1) working space after construction",
    """head=None
for v in reversed(x):head=[v,head]
prev=None
while head:
    nxt=head[1]
    head[1]=prev
    prev,head=head,nxt
return prev""",
    nums,
    """return [[x[i-1] if i else None,x[i+1] if i+1<len(x) else None] for i in range(len(x))]""",
)
add(
    "Merging linked lists",
    "O(n + m) time · O(1) extra space",
    """a,b=x
tail=dummy=[None,None]
while a and b:
    if a[0]<=b[0]:tail[1],a=a,a[1]
    else:tail[1],b=b,b[1]
    tail=tail[1]
tail[1]=a or b
return dummy[1]""",
    [
        [[1, [4, None]], [2, None]],
        [None, None],
        [None, [1, None]],
        [[1, None], [1, None]],
    ],
    """node=x
while node and node[1]:
    if node[0]==node[1][0]:node[1]=node[1][1]
    else:node=node[1]
return x""",
    [[1, [1, [2, None]]], None, [1, None], [2, [2, None]]],
)
p = "Stacks & queues"
add(
    "Stack",
    "O(n) time and space",
    """s=[]
for c in x:
    if c in '([':s.append(c)
    elif not s or s.pop()!={')':'(',']':'['}[c]:return False
return not s""",
    ["([)]", "()[]", "", "]", "([])", "("],
    """s=[]
for c in x:
    if s and s[-1]==c:s.pop()
    else:s.append(c)
return ''.join(s)""",
    ["abbaca", "abc", "", "aaaa", "azxxzy"],
)
add(
    "Queue",
    "O(n) time and space",
    """a=[]
i=0
for v in x:
    if v is not None:a.append(v)
    elif i<len(a):i+=1
return a[:i]""",
    [[1, 2, None, 3, None], [None], [], [2, None, None]],
    """from collections import deque
q=deque(x)
a=[]
while q:
    a.append(q.popleft())
    if q:q.append(q.popleft())
return a""",
    nums,
)
add(
    "Monotonic stack",
    "O(n) time and space",
    """s=[]
a=[None]*len(x)
for i,v in enumerate(x):
    while s and x[s[-1]]<v:a[s.pop()]=v
    s.append(i)
return a""",
    nums,
    """s=[]
a=[0]*len(x)
for i,v in enumerate(x):
    while s and x[s[-1]]<v:
        j=s.pop()
        a[j]=i-j
    s.append(i)
return a""",
    [[2, 1, 1, 3], [5, 4], [], [3, 3, 4]],
)
dq = """from collections import deque
q=deque()
out=[]
for i,v in enumerate(x):
    while q and q[0]<=i-3:q.popleft()
    while q and x[q[-1]]<=v:q.pop()
    q.append(i)
    if i>=2:out.append(x[q[0]])
return out"""
add(
    "Monotonic deque",
    "O(n) time · O(window) working space",
    dq,
    nums + [[1, 4, 2, 3, 6, 1]],
    dq.replace("i-3", "i-4").replace("]]<=", "]] >=").replace("i>=2", "i>=3"),
    [[4, 1, 2, 3, 4, 5], [], [1, 2], [9, 8, 7, 6]],
)
p = "Trees"
trees = [
    [2, [1, None, None], [3, None, None]],
    None,
    [0, None, None],
    [1, [2, [3, None, None], None], None],
]
add(
    "Tree traversal",
    "O(n) visits · O(height) stack",
    """out=[]
def walk(t):
    if t:
        out.append(t[0])
        walk(t[1]);walk(t[2])
walk(x)
return out""",
    trees,
    """if not x:return []
if not x[1] and not x[2]:return [x[0]]
return solve(x[1])+solve(x[2])""",
)
add(
    "Tree height",
    "O(n) time · O(height) stack",
    "return 0 if not x else 1+max(solve(x[1]),solve(x[2]))",
    trees,
    """def depth(t):
    if not t:return 0
    l,r=depth(t[1]),depth(t[2])
    return -1 if min(l,r)<0 or abs(l-r)>1 else 1+max(l,r)
return depth(x)>=0""",
)
add(
    "Binary search tree",
    "O(n) validation · O(height) search",
    """def valid(t,l,r):
    if not t:return True
    v,a,b=t
    return l<v<r and valid(a,l,v) and valid(b,v,r)
return valid(x,-float('inf'),float('inf'))""",
    trees + [[4, [2, None, [5, None, None]], None]],
    """t,a,b=x
while t:
    if max(a,b)<t[0]:t=t[1]
    elif min(a,b)>t[0]:t=t[2]
    else:return t[0]""",
    [[trees[0], 1, 3], [trees[0], 1, 1], [trees[0], 2, 3], [trees[0], 3, 3]],
)
p = "Heaps"
add(
    "Binary heap",
    "O(log n) per push · O(n) storage",
    """h=[]
for v in x:
    i=len(h)
    h.append(v)
    while i and h[(i-1)//2]>v:
        h[i]=h[(i-1)//2]
        i=(i-1)//2
    h[i]=v
return h""",
    nums,
    """import heapq
h=[]
for v in x:
    heapq.heappush(h,v)
    if len(h)>3:heapq.heappop(h)
return sorted(h,reverse=True)""",
)
median = """import heapq as h
a,b,out=[],[],[]
for v in x:
    h.heappush(b,-h.heappushpop(a,-v))
    if len(b)>len(a):h.heappush(a,-h.heappop(b))
    out.append(-a[0] if len(a)>len(b) else (b[0]-a[0])/2)
return out"""
add(
    "Running median",
    "O(n log n) time · O(n) space",
    median,
    nums,
    median.replace(" if len(a)>len(b) else (b[0]-a[0])/2", ""),
    [[7, 1, 9, 2], [], [5], [2, 2, 3]],
)
p = "Backtracking"
add(
    "Subsets",
    "O(n · 2ⁿ) including output",
    """out=[[]]
for v in x:out+=[a+[v] for a in out]
return sorted(out)""",
    [[2, 1, 3], [], [4], [0, 1]],
    """def visit(i,left):
    if left==0:return 1
    if i==len(x) or left<0:return 0
    return visit(i+1,left)+visit(i+1,left-x[i])
return visit(0,6)""",
    [[1, 2, 3, 6], [6], [], [4, 5], [1, 5]],
)
add(
    "Permutations",
    "O(n · n!) including output",
    """if not x:return [[]]
return [[v]+p for v in sorted(x) for p in solve([a for a in x if a!=v])]""",
    [[2, 1, 3], [], [4], [0, 1]],
    """def go(a,last):
    if not a:return 1
    return sum(go(a-{v},v) for v in a if last is None or abs(v-last)!=1)
return go(set(x),None)""",
    [[1, 2, 3, 4], [1, 2], [1], [1, 3, 5]],
)
p = "Graphs"
graphs = [[[1, 2], [3], [3], []], [[]], [[1], [0], []], [[], [0]], [[0]]]
bfs = """q=[0]
d=[-1]*len(x)
d[0]=0
for u in q:
    for v in x[u]:
        if d[v]<0:d[v]=d[u]+1;q.append(v)
"""
add(
    "Breadth-first search",
    "O(V + E) time · O(V) extra space",
    bfs + "return d",
    graphs,
    bfs + "return -1 if -1 in d else max(d)",
    graphs + [[[1], [2], []]],
)
dfs = """seen=set()
def visit(u):
    if u in seen:return
    seen.add(u)
    for v in x[u]:visit(v)
"""
add(
    "Depth-first search",
    "O(V + E) time · O(V) extra space",
    dfs + "visit(0)\nreturn sorted(seen)",
    graphs,
    dfs
    + """count=0
for i in range(len(x)):
    if i not in seen:visit(i);count+=1
return count""",
    [[[1], [0], []], [[]], [[], [], []], [[1], [0, 2], [1]]],
)
topo = """d=[0]*len(x)
for row in x:
    for v in row:d[v]+=1
q=[i for i,v in enumerate(d) if v==0]
for u in q:
    for v in x[u]:
        d[v]-=1
        if d[v]==0:q.append(v)
"""
add(
    "Topological sort",
    "O(V + E) time · O(V) space",
    topo + "return q if len(q)==len(x) else []",
    graphs,
    topo + "return len(q)==len(x)",
    graphs + [[[2], [2], []]],
)
p = "Greedy choices"
intervals = [
    [[1, 4], [2, 3], [3, 5]],
    [],
    [[0, 1]],
    [[2, 5], [1, 2]],
    [[1, 6], [2, 4], [3, 5]],
]
add(
    "Interval scheduling",
    "O(n log n) time · O(n) sorting space",
    """end=-float('inf')
n=0
for a,b in sorted(x,key=lambda t:t[1]):
    if a>=end:end=b;n+=1
return n""",
    intervals,
    """out=[]
for a,b in sorted(x):
    if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
    else:out.append([a,b])
return out""",
)
p = "Dynamic programming"
add(
    "Memoisation",
    "O(n) time and space",
    """from functools import cache
@cache
def f(i):return i if i<2 else f(i-1)+f(i-2)
return f(x)""",
    [6, 0, 1, 10, 30],
    """from functools import cache
@cache
def ways(i):return int(i==0) if i<=0 else ways(i-1)+ways(i-3)
return ways(x)""",
    [5, 0, 1, 6, 15],
)
add(
    "Tabulation",
    "O(n) time · O(1) space",
    """a=b=0
for v in x:a,b=b,max(b,a+v)
return b""",
    nums,
    """a=b=0
for v in x:a,b=b,min(a,b)+v
return min(a,b)""",
    [[10, 15, 20], [], [5], [1, 9, 1, 9, 1]],
)
bag = """d=[0]*7
for w,v in x:
    for i in range(6,w-1,-1):d[i]=max(d[i],v+d[i-w])
return d[6]"""
add(
    "Knapsack",
    "O(items × capacity) time · O(capacity) space",
    bag,
    [[[2, 3], [3, 4], [4, 6]], [], [[7, 9]], [[3, 4]]],
    bag.replace("6,w-1,-1", "w,7"),
    [[[2, 3], [3, 4]], [[1, 2]], [], [[7, 8]]],
)
lcs = """a,b=x
d=[[0]*(len(b)+1) for _ in range(len(a)+1)]
for i,u in enumerate(a,1):
    for j,v in enumerate(b,1):
        d[i][j]=1+d[i-1][j-1] if u==v else max(d[i-1][j],d[i][j-1])
"""
add(
    "Common subsequences",
    "O(mn) time and space",
    lcs + "return d[-1][-1]",
    [["abc", "ac"], ["", "a"], ["abc", "xyz"], ["abb", "bab"]],
    lcs + "return len(a)+len(b)-2*d[-1][-1]",
)
p = "Advanced graphs"
uf = """parent=list(range(5))
def find(i):
    while i!=parent[i]:
        parent[i]=parent[parent[i]]
        i=parent[i]
    return i
"""
edges = [
    [[0, 1, 3], [1, 2, 2], [0, 2, 8], [2, 3, 1], [3, 4, 1]],
    [],
    [[0, 4, 2]],
    [[0, 1, 5], [0, 2, 2], [2, 1, 1], [1, 4, 1]],
]
add(
    "Union-find",
    "O(V) storage · near constant amortised with rank and compression",
    uf
    + """for u,v in x:parent[find(u)]=find(v)
return len({find(i) for i in range(5)})""",
    [[[0, 1], [1, 2]], [], [[1, 1]], [[0, 2], [2, 0]]],
    uf
    + """for u,v in x:
    if find(u)==find(v):return [u,v]
    parent[find(u)]=find(v)""",
    [[[0, 1], [1, 2], [2, 0]], [], [[1, 2]], [[4, 4]]],
)
dist = """d=[0]+[float('inf')]*4
"""
dj = (
    dist
    + """import heapq
g=[[] for _ in d]
for u,v,w in x:g[u].append((v,w))
q=[(0,0)]
while q:
    cost,u=heapq.heappop(q)
    if cost!=d[u]:continue
    for v,w in g[u]:
        if cost+w<d[v]:
            d[v]=cost+w
            heapq.heappush(q,(d[v],v))
"""
)
add(
    "Dijkstra",
    "O((V + E) log V) for simple graphs",
    dj + "return [None if v==float('inf') else v for v in d]",
    edges,
    dj + "return -1 if max(d)==float('inf') else max(d)",
)
bf = (
    dist
    + """for _ in range(4):
    for u,v,w in x:d[v]=min(d[v],d[u]+w)
"""
)
add(
    "Bellman-Ford",
    "O(VE) time · O(V) space",
    bf + "return None if d[4]==float('inf') else d[4]",
    edges + [[[0, 2, 3], [2, 4, -5]]],
    bf + "return any(d[u]+w<d[v] for u,v,w in x)",
    edges + [[[0, 1, 1], [1, 0, -2]], [[2, 3, -1], [3, 2, 0]]],
)
mst = (
    uf
    + """cost=n=0
for u,v,w in sorted(x,key=lambda t:t[2]):
    if find(u)!=find(v):
        parent[find(u)]=find(v)
        n+=1;cost+=w
"""
)
add(
    "Minimum spanning tree",
    "O(E log E) time · O(V + E) space",
    mst + "return cost if n==4 else -1",
    edges,
    mst + "return sum(w for u,v,w in x)-cost",
)
p = "Specialist topics"
trie = """root={}
for word in x:
    t=root
    for c in word:t=t.setdefault(c,{})
    t['#']=True
"""
add(
    "Trie",
    "O(total characters) time and space",
    trie + "return root",
    [["an", "at"], [], ["a", "an"], ["", "a"]],
    trie
    + """def size(t):return sum(1+size(v) for k,v in t.items() if k!='#')
return size(root)""",
)
add(
    "Bit manipulation",
    "O(n) fixed-width operations · O(1) storage",
    """r=0
for v in x:r^=v
return r""",
    [[1, 2, 1], [0], [-1, 2, 2], [4, 3, 4]],
    """v=x[0]^x[1]
n=0
while v:v&=v-1;n+=1
return n""",
    [[3, 5], [0, 0], [1, 0], [15, 0]],
)
kmp = """d=[0]*len(x)
for i in range(1,len(x)):
    j=d[i-1]
    while j and x[i]!=x[j]:j=d[j-1]
    d[i]=j+(x[i]==x[j])
"""
add(
    "String matching",
    "O(n + m) time and space",
    kmp + "return d",
    ["ababa", "aaaa", "", "abc", "aabaa"],
    'text,p=x\nx=p+"#"+text\n'
    + kmp
    + "return [i-2*len(p) for i,v in enumerate(d) if v==len(p)]",
    [["aaaa", "aa"], ["abc", "z"], ["", "a"], ["abcabc", "abc"]],
)
fen = """t=[0]*(len(x)+1)
for i,v in enumerate(x,1):
    while i<len(t):
        t[i]+=v
        i+=i&-i
"""
add(
    "Fenwick tree",
    "O(log n) per update or query · O(n) space",
    fen + "return t",
    nums,
    fen
    + """i=len(x)//2
s=0
while i:
    s+=t[i]
    i-=i&-i
return s""",
)
seg = """n=len(x)
t=[0]*n+x
for i in range(n-1,0,-1):t[i]=t[2*i]+t[2*i+1]
"""
add(
    "Segment tree",
    "O(n) build · O(log n) update",
    seg + "return t",
    nums,
    seg
    + """i=n+n//2
t[i]=0
while i>1:
    i//=2
    t[i]=t[2*i]+t[2*i+1]
return t""",
    [[1, 2, 3], [3], [2, 4, 6, 8], [0, 2]],
)
add(
    "Balanced trees",
    "O(1) rotation · O(log n) balanced search",
    """v,(u,a,b),c=x
return [u,a,[v,b,c]]""",
    [trees[0], trees[3], [5, [2, None, [3, None, None]], None]],
    """if not x:return None
m=len(x)//2
return [x[m],solve(x[:m]),solve(x[m+1:])]""",
    [[1, 2, 3, 4], [], [1], [1, 2]],
)
prompts = (
    pathlib.Path(__file__)
    .with_name("recognition.txt")
    .read_text(encoding="utf-8")
    .splitlines()
)
for unit, question in zip(course, prompts, strict=True):
    unit["explain"] = {
        "title": f"Explain {unit['title']} in your own words",
        "instructions": (
            "When would you use this approach? Describe how it works, what stays true "
            "at each step and how much time and space it needs. Use an example if it helps."
        ),
        "example": unit["base"]["prompt"]
        + "\n"
        + f"{unit['base']['calls'][0]} → {unit['base']['tests'][0][1]!r}\n"
        + unit["base"]["exampleNotes"][0],
    }
    unit["recognition"] = question
    unit["checkpoint"] = checkpoints[unit["title"]]
pathlib.Path(__file__).with_name("course.json").write_text(
    json.dumps(course, indent=2), encoding="utf-8", newline="\n"
)
print(len(course))
