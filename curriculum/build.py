"""Authoring helper. Run only with trusted, bundled reference solutions."""

import json
import pathlib
import sys

from checkpoints import checkpoints
from formatting import format_python

course = []


def add(title, lesson, cost, q, a, examples, other, b, more=None):
    def problem(prompt, body, cases):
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
            "base": problem(q, a, examples),
            "variant": problem(other, b, more or examples),
        }
    )


p = "Foundations"
nums = [[4, 2, 4, 1], [3], [], [-4, -2], [1, 2, 3, 4, 5], [0, 0]]
add(
    "Linear scan",
    "Keep one running answer. After each item it must describe exactly the prefix already visited. A single pass doubles its work when the input doubles. Compare this with checking every pair, which takes quadratic time.",
    "O(n) time · O(1) extra space",
    "Return the largest number in a list, or None if empty. Avoid max and sorting.",
    """best=None
for v in x:
    if best is None or v>best: best=v
return best""",
    nums,
    "Temperatures arrive in order. Return the number of readings strictly higher than every earlier reading. Count the first.",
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
    "Define the smallest answer first. Every call must reduce the remaining work. Python holds each unfinished call on the stack, so a long chain can hit its recursion limit.",
    "O(n) time and stack",
    "Compute factorial of a nonnegative integer recursively.",
    "return 1 if x<2 else x*solve(x-1)",
    [4, 0, 1, 7, 9],
    "Count individual integers inside a nested list of integers and lists.",
    "return 1 if isinstance(x,int) else sum(solve(v) for v in x)",
    [[1, [2, [3]], 4], [], [[], []], [1], [[], 2]],
)
p = "Arrays & strings"
add(
    "Frequency counting",
    "Use a fixed array when the alphabet is small. Each slot accumulates occurrences of one symbol. ord gives the integer code of a character.",
    "O(n) time · O(1) space for fixed alphabet",
    "For lowercase English text return counts for a, b and c in that order.",
    """counts=[0]*3
for c in x:
    if c in 'abc': counts[ord(c)-97]+=1
return counts""",
    ["cabba", "abc", "zzz", "", "aabbcc"],
    "A label uses lowercase English letters. Can its letters be reordered into a palindrome?",
    """return sum(x.count(chr(i))%2 for i in range(97,123))<=1""",
    ["aabbc", "abc", "xyyx", "", "zzz"],
)
add(
    "Prefix sums",
    "Store totals at boundaries, beginning with zero. A half-open range [l,r) contributes total[r] minus total[l]. The same boundaries can split an array into two parts.",
    "O(n + queries) time · O(n) space",
    "Given [numbers, queries], return sums for each [l,r) query.",
    """a,queries=x
s=[0]
for v in a: s.append(s[-1]+v)
return [s[r]-s[l] for l,r in queries]""",
    [[[2, 4, 1], [[1, 3], [0, 2]]], [[], []], [[1], [[0, 0]]], [[-3, 2], [[0, 2]]]],
    "Return the first index with equal sums strictly to its left and right, or -1.",
    """s=[0]
for v in x:s.append(s[-1]+v)
return next((i for i in range(len(x)) if s[i]==s[-1]-s[i+1]),-1)""",
    nums + [[2, 4, 2]],
)
add(
    "In-place compaction",
    "Move accepted values into a growing prefix. The write index never passes the read index, so unread values survive. Python lists are mutable and aliases see edits.",
    "O(n) time · O(1) extra space",
    "Move zeros to the end of an integer list, preserving other values in order. Return the modified list.",
    """w=0
for i,v in enumerate(x):
    if v:
        x[w],x[i]=v,x[w]
        w+=1
return x""",
    nums + [[0, 3, 0, 2]],
    "Remove adjacent repetitions from a list, keeping one per run. Return the compacted list.",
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
    "Remember previously visited values. A set trades memory for expected constant-time membership. Check before inserting to avoid matching the same element twice.",
    "Expected O(n) time · O(n) space",
    "Return the first number encountered twice, or None.",
    """seen=set()
for v in x:
    if v in seen:return v
    seen.add(v)""",
    nums,
    "Do two distinct positions contain numbers summing to 6?",
    """seen=set()
for v in x:
    if 6-v in seen:return True
    seen.add(v)
return False""",
    nums + [[3, 3]],
)
add(
    "Hash tables",
    "Map a key to a bucket using its hash modulo capacity. Distinct keys can collide, so search the bucket before updating. Python dict handles collisions and resizing for you.",
    "Expected O(n) time with suitable capacity · O(n) space",
    "Build a chained table of 3 buckets for integer keys using key % 3. Return unique keys per bucket in insertion order.",
    """t=[[],[],[]]
for k in x:
    if k not in t[k%3]:t[k%3].append(k)
return t""",
    nums,
    "Given [key,value] updates with string keys, return the final values in order of first key appearance.",
    """d={}
for k,v in x:d[k]=v
return list(d.values())""",
    [[["a", 1], ["b", 2], ["a", 4]], [], [["x", 2]], [["y", 3], ["y", 0]]],
)
p = "Pointer patterns"
add(
    "Two pointers",
    "On sorted data compare the two ends. If the sum is too small, even the largest partner cannot rescue the left value. Discard it. Reverse the argument for a sum that is too large.",
    "O(n) time · O(1) extra space",
    "Does a sorted list have two distinct positions summing to 10?",
    """l,r=0,len(x)-1
while l<r:
    s=x[l]+x[r]
    if s==10:return True
    if s<10:l+=1
    else:r-=1
return False""",
    [[1, 3, 7, 11], [5], [5, 5], [], [-1, 11]],
    "Given sorted integers, return their squares in ascending order without sorting again.",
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
    "Maintain a contiguous region and update its state as boundaries move. Shrink from the left until valid. Each item enters and leaves at most once. Negative numbers can break monotonic sum rules.",
    "O(n) time · O(distinct) space",
    "Return the length of the longest substring without repeated characters.",
    """seen=set()
l=best=0
for r,c in enumerate(x):
    while c in seen:
        seen.remove(x[l]);l+=1
    seen.add(c)
    best=max(best,r-l+1)
return best""",
    ["abba", "", "aaaa", "dvdf", "pwwkew"],
    "A camera records zeros and ones. Find the longest continuous stretch with at most one zero.",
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
    "Follow the same successor chain at two speeds. Inside a cycle the faster pointer gains one position per round and must eventually meet the slower one. Stop before following a missing link.",
    "O(n) time · O(1) space",
    "Each entry points to the next index or -1 for stop. Starting at index 0, will the walk loop?",
    """s=f=0
while f!=-1 and x[f]!=-1:
    s=x[s];f=x[x[f]]
    if s==f:return True
return False""",
    links,
    "A sequence of redirects starts at page 0. Each page points to a page index or -1. Return the length of the repeating portion, or 0.",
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
    "Keep the first possible true position inside a shrinking interval. A monotone predicate allows half the candidates to be discarded every round. Python bisect_left finds this boundary.",
    "O(log n) time · O(1) space",
    "In a sorted list find the first index with value at least 5, or its length.",
    """l,r=0,len(x)
while l<r:
    m=(l+r)//2
    if x[m]<5:l=m+1
    else:r=m
return l""",
    [[1, 5, 5, 7], [], [2], [8], [1, 2, 4, 6]],
    "Find the smallest nonnegative integer whose square is at least the nonnegative input.",
    """l,r=0,x
while l<r:
    m=(l+r)//2
    if m*m<x:l=m+1
    else:r=m
return l""",
    [17, 0, 1, 9, 123],
)
for name, tip, body in [
    (
        "Insertion sort",
        "Extend a sorted prefix by shifting larger neighbours right. Nearly sorted inputs need few shifts.",
        """for i in range(1,len(x)):
    j=i
    while j and x[j-1]>x[j]:
        x[j-1],x[j]=x[j],x[j-1]
        j-=1""",
    ),
    (
        "Selection sort",
        "Find the minimum remaining value before swapping it into the next position. This limits swaps even when many comparisons are needed.",
        """for i in range(len(x)):
    j=min(range(i,len(x)),key=x.__getitem__)
    if i!=j:
        x[i],x[j]=x[j],x[i]""",
    ),
    (
        "Bubble sort",
        "Swap adjacent inverted pairs. Each full pass settles the largest remaining value at the right edge.",
        """for end in range(len(x)-1,0,-1):
    for i in range(end):
        if x[i]>x[i+1]:
            x[i],x[i+1]=x[i+1],x[i]""",
    ),
]:
    lines = body.splitlines()
    add(
        name,
        tip,
        "O(n²) worst time · O(1) space",
        "Sort numbers ascending using " + name.lower() + ".",
        body + "\nreturn x",
        nums,
        "Count swaps made by "
        + name.lower()
        + " ascending, using the first minimum for ties and skipping self-swaps.",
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
    "Split in halves until each half is trivial. Merge two sorted streams by consuming their smaller head. Taking the left on ties preserves original order.",
    "O(n log n) time · O(n) space",
    "Implement merge sort ascending.",
    merge,
    nums,
    "Combine two sorted feeds [a,b] into one sorted feed, preserving duplicates in linear time.",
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
    "Partition around a pivot into smaller, equal and larger groups. Recurse only on groups needed for the answer. Unbalanced splits can cause quadratic work.",
    "Average O(n log n) time · worst O(n²)",
    "Implement three-way quicksort ascending.",
    quick + "return solve(a)+b+solve(c)",
    nums,
    "Find the lower median of a nonempty list without fully sorting it. Use zero-based rank (n-1)//2.",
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
    "A node holds a value and a successor. Save the successor before pointing the current node backwards. The previous pointer heads the reversed prefix. A doubly linked node also stores its predecessor.",
    "O(n) time · O(1) working space after construction",
    "Build nodes [value,next] from values in order, reverse their links, return the new head (None for empty).",
    """head=None
for v in reversed(x):head=[v,head]
prev=None
while head:
    nxt=head[1]
    head[1]=prev
    prev,head=head,nxt
return prev""",
    nums,
    "For each train car in order return [previous value, next value], using None for missing neighbours.",
    """return [[x[i-1] if i else None,x[i+1] if i+1<len(x) else None] for i in range(len(x))]""",
)
add(
    "Merging linked lists",
    "A dummy node avoids special treatment for the first item. Append the smaller head to the tail and move only that input forward. Attach the leftover chain in one step.",
    "O(n + m) time · O(1) extra space",
    "Merge two sorted chains [a,b] represented by nested [value,next] ending in None. Return a sorted chain.",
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
    "Remove repeated neighbouring nodes from a sorted chain and return its head.",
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
    "A stack removes the newest unfinished item first. Use list.append and list.pop. Nested delimiters must close in reverse order of opening.",
    "O(n) time and space",
    "Is a string of () and [] balanced?",
    """s=[]
for c in x:
    if c in '([':s.append(c)
    elif not s or s.pop()!={')':'(',']':'['}[c]:return False
return not s""",
    ["([)]", "()[]", "", "]", "([])", "("],
    "Adjacent equal letters cancel each other repeatedly. Return the surviving text.",
    """s=[]
for c in x:
    if s and s[-1]==c:s.pop()
    else:s.append(c)
return ''.join(s)""",
    ["abbaca", "abc", "", "aaaa", "azxxzy"],
)
add(
    "Queue",
    "Serve the oldest pending item first. A moving front index avoids shifting an entire list. collections.deque supports efficient removal at either end.",
    "O(n) time and space",
    "Numbers join a line. Each None serves the front if present. Implement a queue and return served numbers in order.",
    """a=[]
i=0
for v in x:
    if v is not None:a.append(v)
    elif i<len(a):i+=1
return a[:i]""",
    [[1, 2, None, 3, None], [None], [], [2, None, None]],
    "Repeatedly serve the first person then move the next to the back if present. Return service order.",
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
    "Keep indices whose next larger value is unresolved. A larger arrival resolves smaller entries from the top. Each index is pushed and popped at most once.",
    "O(n) time and space",
    "Return the first strictly larger value to the right for each item, using None when absent.",
    """s=[]
a=[None]*len(x)
for i,v in enumerate(x):
    while s and x[s[-1]]<v:a[s.pop()]=v
    s.append(i)
return a""",
    nums,
    "For each day return days until a warmer day or zero.",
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
    "Keep candidate indices in decreasing value order. Expire old indices from the front and remove dominated values from the back. The front is the current maximum.",
    "O(n) time · O(window) working space",
    "Return each consecutive triple's maximum.",
    dq,
    nums + [[1, 4, 2, 3, 6, 1]],
    "Report the lowest reading for every complete four-day period.",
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
tree = " A tree is [value,left,right] or None."
add(
    "Tree traversal",
    "Treat each subtree as a smaller copy of the problem. Visit the root before its children for preorder, between them for inorder or after both for postorder.",
    "O(n) visits · O(height) stack",
    "Return preorder values." + tree,
    """out=[]
def walk(t):
    if t:
        out.append(t[0])
        walk(t[1]);walk(t[2])
walk(x)
return out""",
    trees,
    "Collect leaf values from left to right." + tree,
    """if not x:return []
if not x[1] and not x[2]:return [x[0]]
return solve(x[1])+solve(x[2])""",
)
add(
    "Tree height",
    "Combine answers from both children after visiting them. Height is one plus the taller child. Propagate a failure sentinel to avoid recomputing heights when checking balance.",
    "O(n) time · O(height) stack",
    "Return maximum depth in nodes." + tree,
    "return 0 if not x else 1+max(solve(x[1]),solve(x[2]))",
    trees,
    "Do child heights differ by at most one at every node?" + tree,
    """def depth(t):
    if not t:return 0
    l,r=depth(t[1]),depth(t[2])
    return -1 if min(l,r)<0 or abs(l-r)>1 else 1+max(l,r)
return depth(x)>=0""",
)
add(
    "Binary search tree",
    "All keys in the left subtree are smaller, all on the right larger. Pass ancestor bounds downward to validate this globally. Search descends one branch unless two target keys split here.",
    "O(n) validation · O(height) search",
    "Is this a strict binary search tree?" + tree,
    """def valid(t,l,r):
    if not t:return True
    v,a,b=t
    return l<v<r and valid(a,l,v) and valid(b,v,r)
return valid(x,-float('inf'),float('inf'))""",
    trees + [[4, [2, None, [5, None, None]], None]],
    "Given [search tree,a,b], return the lowest common ancestor value for two present keys."
    + tree,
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
    "A complete binary tree fits in an array. Parent index is (i-1)//2. Bubble a new smaller key upward until parent order holds. Negating numbers reverses min and max. Python heapq provides push and pop.",
    "O(log n) per push · O(n) storage",
    "Insert numbers one by one into a min heap without heapq. Return its array, leaving equal keys in place.",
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
    "Keep the three highest scores seen. Return them descending, retaining duplicates.",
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
    "Split the stream into a lower max heap and upper min heap. Keep the lower half equal in size or one larger. The two roots expose the central values.",
    "O(n log n) time · O(n) space",
    "Return the median after every arrival, averaging the middle pair for even counts.",
    median,
    nums,
    "After every bid report the lower of the two central values for even counts and the middle value otherwise.",
    median.replace(" if len(a)>len(b) else (b[0]-a[0])/2", ""),
    [[7, 1, 9, 2], [], [5], [2, 2, 3]],
)
p = "Backtracking"
add(
    "Subsets",
    "Make a binary choice at each position. Start with the empty choice. Extend existing choices without overwriting them. A recursive search can undo its last choice on return.",
    "O(n · 2ⁿ) including output",
    "Return all subsets of distinct items, keeping input order within each and sorting the outer list lexicographically.",
    """out=[[]]
for v in x:out+=[a+[v] for a in out]
return sorted(out)""",
    [[2, 1, 3], [], [4], [0, 1]],
    "Count combinations of distinct positive prices that total 6. Each entry may be used once.",
    """def visit(i,left):
    if left==0:return 1
    if i==len(x) or left<0:return 0
    return visit(i+1,left)+visit(i+1,left-x[i])
return visit(0,6)""",
    [[1, 2, 3, 6], [6], [], [4, 5], [1, 5]],
)
add(
    "Permutations",
    "At each depth choose an unused item. Recurse with it fixed, then release it. Reject partial orders that already violate a constraint to prune their descendants.",
    "O(n · n!) including output",
    "List all orders of distinct numbers lexicographically.",
    """if not x:return [[]]
return [[v]+p for v in sorted(x) for p in solve([a for a in x if a!=v])]""",
    [[2, 1, 3], [], [4], [0, 1]],
    "Count orders of distinct seats where consecutive numbers never sit adjacent.",
    """def go(a,last):
    if not a:return 1
    return sum(go(a-{v},v) for v in a if last is None or abs(v-last)!=1)
return go(set(x),None)""",
    [[1, 2, 3, 4], [1, 2], [1], [1, 3, 5]],
)
p = "Graphs"
graphs = [[[1, 2], [3], [3], []], [[]], [[1], [0], []], [[], [0]], [[0]]]
graph = " Input is a nonempty adjacency list indexed from zero."
bfs = """q=[0]
d=[-1]*len(x)
d[0]=0
for u in q:
    for v in x[u]:
        if d[v]<0:d[v]=d[u]+1;q.append(v)
"""
add(
    "Breadth-first search",
    "Store outgoing neighbours per vertex. A queue expands vertices in distance layers. Mark on enqueue so an unweighted vertex is scheduled only once.",
    "O(V + E) time · O(V) extra space",
    "Return edge distances from 0, using -1 if unreachable." + graph,
    bfs + "return d",
    graphs,
    "A rumour starts at person 0 and spreads along outgoing links each hour. When has everyone heard it? Return -1 if impossible."
    + graph,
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
    "Follow a branch until it ends before resuming its parent. Mark visited vertices before recursion to handle cycles. Restart from unseen vertices to count undirected components.",
    "O(V + E) time · O(V) extra space",
    "Return sorted indices reachable from 0 including itself." + graph,
    dfs + "visit(0)\nreturn sorted(seen)",
    graphs,
    "How many separate friendship groups exist? Links are undirected." + graph,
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
    "Count incoming dependencies. Queue all zero counts then release outgoing edges as tasks complete. Remaining vertices indicate a directed cycle.",
    "O(V + E) time · O(V) space",
    "Return a topological order or [] on cycle. Start with ascending ready indices and append newly ready tasks in neighbour order."
    + graph,
    topo + "return q if len(q)==len(x) else []",
    graphs,
    "Each task lists tasks it must precede. Can all tasks finish?" + graph,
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
    "Take the earliest finishing meeting. Swapping it for the first meeting in an optimal schedule cannot reduce remaining room. Choosing earliest start fails for one long meeting covering two short ones.",
    "O(n log n) time · O(n) sorting space",
    "Return maximum non-overlapping meeting count. Each [start,end] allows touching.",
    """end=-float('inf')
n=0
for a,b in sorted(x,key=lambda t:t[1]):
    if a>=end:end=b;n+=1
return n""",
    intervals,
    "Combine overlapping or touching recording times into sorted disjoint intervals.",
    """out=[]
for a,b in sorted(x):
    if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
    else:out.append([a,b])
return out""",
)
p = "Dynamic programming"
add(
    "Memoisation",
    "Cache results by the complete state needed for future choices. Compute each state once. Use functools.cache on a nested function so different inputs never share stale answers.",
    "O(n) time and space",
    "Return Fibonacci number n with F(0)=0 and F(1)=1. Use a cache.",
    """from functools import cache
@cache
def f(i):return i if i<2 else f(i-1)+f(i-2)
return f(x)""",
    [6, 0, 1, 10, 30],
    "How many ways can you climb n steps taking one or three at a time? Count the empty walk.",
    """from functools import cache
@cache
def ways(i):return int(i==0) if i<=0 else ways(i-1)+ways(i-3)
return ways(x)""",
    [5, 0, 1, 6, 15],
)
add(
    "Tabulation",
    "Fill smaller states before larger states. If only two earlier results matter, roll two variables. For a choose-or-skip decision compare the best without this item to its value plus the last compatible optimum.",
    "O(n) time · O(1) space",
    "Return the maximum sum of nonadjacent entries. You can choose none.",
    """a=b=0
for v in x:a,b=b,max(b,a+v)
return b""",
    nums,
    "You start at stair 0 or 1 and pay each visited stair. Jump one or two steps. Find minimum cost to reach index len(x).",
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
    "Index the best reward by capacity. Descending updates read the previous item layer, preventing reuse. Ascending updates allow the same item again.",
    "O(items × capacity) time · O(capacity) space",
    "Maximise value with capacity 6 and [positive weight,value] items used at most once.",
    bag,
    [[[2, 3], [3, 4], [4, 6]], [], [[7, 9]], [[3, 4]]],
    "Spend at most six tokens on unlimited [price,reward] offers with positive prices. Return maximum reward.",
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
    "Let each cell represent two prefixes. Matching final characters extend the diagonal. Otherwise skip one final character and keep the better neighbour. Unlike substrings, gaps are allowed.",
    "O(mn) time and space",
    "Return the longest common subsequence length for two strings [a,b].",
    lcs + "return d[-1][-1]",
    [["abc", "ac"], ["", "a"], ["abc", "xyz"], ["abb", "bab"]],
    "How many single-character deletions across two strings [a,b] make them identical at minimum?",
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
desc = " Input lists directed [from,to,weight] edges on vertices 0 to 4."
add(
    "Union-find",
    "Each set is a parent tree with a representative root. Link different roots to merge sets. Shorten paths as you follow them. Adding a link within one set closes a cycle.",
    "O(V) storage · near constant amortised with rank and compression",
    "Five users start apart. Given undirected pairs, return the remaining group count.",
    uf
    + """for u,v in x:parent[find(u)]=find(v)
return len({find(i) for i in range(5)})""",
    [[[0, 1], [1, 2]], [], [[1, 1]], [[0, 2], [2, 0]]],
    "Five cities start disconnected. Return the first proposed road [u,v] connecting already connected cities or None.",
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
    "Pop the cheapest tentative distance from a priority queue. Nonnegative weights ensure later paths cannot improve a settled vertex. Ignore obsolete entries and relax outgoing edges.",
    "O((V + E) log V) for simple graphs",
    "Return distances from 0 with None for unreachable vertices. Weights are nonnegative."
    + desc,
    dj + "return [None if v==float('inf') else v for v in d]",
    edges,
    "A signal starts at 0. Return time until every station receives it or -1 if impossible. Delays are positive."
    + desc,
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
    "Relax every edge repeatedly. After V-1 rounds every simple shortest path has been covered. A further improvement implies a reachable negative cycle.",
    "O(VE) time · O(V) space",
    "Return cheapest cost from 0 to 4 or None. Negative edges allowed, no negative cycles."
    + desc,
    bf + "return None if d[4]==float('inf') else d[4]",
    edges + [[[0, 2, 3], [2, 4, -5]]],
    "Can repeated trades reduce cost indefinitely starting from vertex 0?" + desc,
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
    "Kruskal processes edges by increasing weight. Join different components using the cheapest crossing edge. A connected tree stops at V-1 accepted edges.",
    "O(E log E) time · O(V + E) space",
    "Connect five cities at minimum cost using undirected [u,v,cost] roads. Return cost or -1.",
    mst + "return cost if n==4 else -1",
    edges,
    "Five sites have undirected [u,v,cost] cables. How much positive maintenance cost can be saved while preserving current connectivity?",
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
    "Share a path for every common prefix. A terminal marker separates full words from intermediate prefixes. Each child dictionary consumes one more character.",
    "O(total characters) time and space",
    "Build a nested dictionary trie from lowercase words with '#' mapped to True at word ends.",
    trie + "return root",
    [["an", "at"], [], ["a", "an"], ["", "a"]],
    "Count distinct nonempty prefixes among lowercase words.",
    trie
    + """def size(t):return sum(1+size(v) for k,v in t.items() if k!='#')
return size(root)""",
)
add(
    "Bit manipulation",
    "XOR cancels equal pairs because a ^ a is zero. For a positive integer, n & (n-1) clears its lowest set bit. Python int.bit_count counts set bits.",
    "O(n) fixed-width operations · O(1) storage",
    "Every integer appears twice except one. Return it using XOR.",
    """r=0
for v in x:r^=v
return r""",
    [[1, 2, 1], [0], [-1, 2, 2], [4, 3, 4]],
    "How many switches differ between two nonnegative bit masks [a,b]?",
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
    "KMP records the longest proper prefix that also ends at each position. On mismatch follow the previous border length instead of restarting. A unique separator permits pattern and text to share one table.",
    "O(n + m) time and space",
    "Return the KMP prefix-length table of a string.",
    kmp + "return d",
    ["ababa", "aaaa", "", "abc", "aabaa"],
    "Given [text,pattern] of lowercase letters with nonempty pattern, return all match start indices including overlaps.",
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
    "Each one-based cell covers a suffix of length i & -i. Add this low bit to propagate updates and subtract it to visit disjoint blocks of a prefix.",
    "O(log n) per update or query · O(n) space",
    "Construct a sum Fenwick array including the unused zero slot.",
    fen + "return t",
    nums,
    "Use a Fenwick tree to total the first floor(n/2) readings.",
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
    "Store leaves in the second half of an array. Each parent combines two child aggregates. Associative operations allow disjoint blocks to answer range queries. After an edit recompute only ancestors.",
    "O(n) build · O(log n) update",
    "Build the iterative sum tree of length 2n with leaves starting at n and unused index zero set to 0. Empty gives [].",
    seg + "return t",
    nums,
    "For nonempty readings, replace the middle reading at n//2 by 0 and return the updated iterative sum tree of length 2n.",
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
    "Rotations preserve inorder traversal while adjusting height. In an AVL tree heights differ by at most one at every node. A right rotation promotes the left child and transfers its right subtree to the old root.",
    "O(1) rotation · O(log n) balanced search",
    "Rotate the root right. Left child exists." + tree,
    """v,(u,a,b),c=x
return [u,a,[v,b,c]]""",
    [trees[0], trees[3], [5, [2, None, [3, None, None]], None]],
    "Build a height-balanced search tree from sorted unique keys, always picking index len//2."
    + tree,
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
        "title": f"How does {unit['title'].lower()} work?",
        "instructions": (
            "Explain when you’d use it, how each step preserves a useful guarantee "
            "(the invariant), and the time and space costs. You can answer generally, "
            "use your own example or use the example below."
        ),
        "example": "Optional example · " + unit["base"]["prompt"],
    }
    unit["recognition"] = question
    unit["checkpoint"] = checkpoints[unit["title"]]
pathlib.Path(__file__).with_name("course.json").write_text(
    json.dumps(course, indent=2), encoding="utf-8", newline="\n"
)
print(len(course))
