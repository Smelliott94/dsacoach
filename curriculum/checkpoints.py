"""Small, trusted Python experiments. Each stops at a conceptual checkpoint."""

from formatting import format_python


def checkpoint(inputs, body, target, question, hint, why):
    cases = []
    for value in inputs:
        code = format_python(f"x = {value!r}\n{body}")
        if not code:
            raise ValueError(question)
        scope = {}
        exec(code, scope)  # noqa: S102 - bundled snippets only
        cases.append({"code": code, "answer": scope[target]})
    return {"question": question, "hint": hint, "why": why, "cases": cases}


arrays = [[3, 7, 2, 9], [8, 1, 5, 2], [2, 4, 6, 1]]
trees = [[5, 3, 8], [7, 4, 9], [4, 1, 6]]
graphs = [[[1, 2], [3], [], []], [[2, 1], [], [3], []], [[3, 1], [2], [], [2]]]

checkpoints = {
    "Linear scan": checkpoint(
        arrays,
        """best = x[0]
for v in x[1:3]:
    if v > best:
        best = v""",
        "best",
        "What is best after scanning the first three values?",
        "The slice stops before index 3.",
        "Only a new record replaces best. It holds the largest value seen so far, even if a larger value comes later.",
    ),
    "Recursion": checkpoint(
        [4, 6, 3],
        """waiting = []
def descend(n):
    if n <= 1:
        return waiting.copy()
    waiting.append(n)
    snapshot = descend(n-1)
    waiting.pop()
    return snapshot
at_base = descend(x)""",
        "at_base",
        "Which calls are waiting when the base case runs? Give at_base as a list, oldest first.",
        "A call pops its number only after its child returns.",
        "Each call above 1 is still waiting for its child. The base case copies the stack before any call can pop, so the snapshot runs from x down to 2.",
    ),
    "Frequency counting": checkpoint(
        ["cabba", "abaca", "bbacc"],
        """counts = [0,0,0]
for c in x[:4]:
    counts["abc".index(c)] += 1""",
        "counts",
        "What does counts contain after the first four characters?",
        "The slots correspond to a, b and c in order.",
        "Each character increments just its own slot. The three counts must add up to four.",
    ),
    "Prefix sums": checkpoint(
        arrays,
        """prefix = [0]
for v in x:
    prefix.append(prefix[-1]+v)
middle = prefix[3] - prefix[1]""",
        "middle",
        "What sum remains in middle after subtracting the two prefixes?",
        "prefix[k] covers the first k elements.",
        "The first element cancels. Only indices 1 and 2 contribute to the difference.",
    ),
    "In-place compaction": checkpoint(
        [[0, 3, 0, 7], [2, 0, 4, 5], [0, 0, 8, 9]],
        """write = 0
for i in range(3):
    if x[i]:
        x[write] = x[i]
        write += 1
kept = x[:write]""",
        "kept",
        "After the loop, which nonzero values are in kept, in order?",
        "Advance write only for a nonzero value.",
        "The write pointer marks the next free slot. Everything before it is a retained value in original order.",
    ),
    "Hash sets": checkpoint(
        [[3, 1, 3, 2], [1, 2, 2, 1], [4, 4, 1, 1]],
        """seen = set()
for v in x:
    if v in seen:
        break
    seen.add(v)
size = len(seen)""",
        "size",
        "How many distinct values are in seen at the first repeat?",
        "Stop before processing any later items.",
        "The membership check catches the first duplicate. Only the distinct prefix has been inserted.",
    ),
    "Hash tables": checkpoint(
        [[1, 4, 2, 7], [3, 2, 5, 1], [7, 7, 4, 8]],
        """buckets = [[],[],[]]
for k in x:
    bucket = buckets[k%3]
    if k not in bucket:
        bucket.append(k)
chain = buckets[1]""",
        "chain",
        "Which keys are in chain, in insertion order?",
        "Look for remainder 1 after division by 3.",
        "Distinct keys with the same remainder share a bucket. Repeating an existing key adds nothing.",
    ),
    "Two pointers": checkpoint(
        [[1, 3, 7, 11], [2, 4, 5, 6], [1, 4, 7, 9]],
        """left, right = 0, len(x)-1
total = x[left]+x[right]
if total < 10:
    left += 1
elif total > 10:
    right -= 1
indices = [left,right]""",
        "indices",
        "What are the two indices after one comparison with 10?",
        "Compare the smallest and largest values first.",
        "In sorted order, a sum below 10 rules out the smallest value with every partner. A sum above 10 rules out the largest. Equality needs no move.",
    ),
    "Sliding window": checkpoint(
        ["abba", "abca", "abcb"],
        """left = 0
seen = set()
for c in x:
    while c in seen:
        seen.remove(x[left])
        left += 1
    seen.add(c)""",
        "left",
        "Where does left end up after restoring a duplicate-free window?",
        "Removing one character may leave the duplicate in the window.",
        "The window must start just past the previous occurrence of the repeated character. Each removal moves left by one.",
    ),
    "Fast and slow pointers": checkpoint(
        [[1, 2, 3, 1], [2, 3, 1, 0], [1, 2, 1]],
        """slow = fast = 0
for _ in range(2):
    slow = x[slow]
    fast = x[x[fast]]
positions = [slow,fast]""",
        "positions",
        "What are the slow and fast indices after two rounds?",
        "Each value is the index of the next node.",
        "Starting at 0, slow follows two links and fast follows four. A link can take either pointer back to an earlier node.",
    ),
    "Binary search": checkpoint(
        [[1, 3, 5, 5], [1, 2, 4, 6], [2, 6, 7, 9]],
        """lo, hi = 0,len(x)
mid = (lo+hi)//2
if x[mid] < 5:
    lo = mid+1
else:
    hi = mid
bounds = [lo,hi]""",
        "bounds",
        "What are [lo, hi] after one step toward the first value ≥ 5?",
        "Equality takes the same branch as a larger value.",
        "A value below 5 eliminates everything through mid. Otherwise mid remains a possible answer while the search checks for an earlier one.",
    ),
    "Insertion sort": checkpoint(
        [[2, 5, 1, 4], [1, 7, 3, 2], [3, 4, 4, 1]],
        """j = 2
while j and x[j-1] > x[j]:
    x[j-1],x[j] = x[j],x[j-1]
    j -= 1""",
        "x",
        "What is x after inserting the third value into the sorted prefix?",
        "Move the third value left across larger neighbours.",
        "The first three slots become sorted. The fourth slot stays untouched, and equal values retain their order.",
    ),
    "Selection sort": checkpoint(
        arrays,
        """j = min(range(len(x)), key=x.__getitem__)
x[0],x[j] = x[j],x[0]""",
        "x",
        "What is x after the first selection pass?",
        "Find the smallest value and its original index.",
        "One swap places the minimum first and moves the old first value into the minimum’s former slot.",
    ),
    "Bubble sort": checkpoint(
        arrays,
        """for i in range(len(x)-1):
    if x[i] > x[i+1]:
        x[i],x[i+1] = x[i+1],x[i]""",
        "x",
        "What is x after one left-to-right pass?",
        "Use the updated pair for each new comparison.",
        "Each comparison carries the larger value to the right. Only the last position is guaranteed to be final.",
    ),
    "Merge sort": checkpoint(
        [[[2, 6], [1, 5]], [[1, 3], [4, 7]], [[3, 5], [2, 3]]],
        """a,b = x
out = []
for _ in range(2):
    source = a if a[0] <= b[0] else b
    out.append(source.pop(0))""",
        "out",
        "Which two values enter out first?",
        "Compare the two current heads again after each removal.",
        "Each head is the smallest remaining item on its side. Taking the smaller head twice gives the two smallest values overall.",
    ),
    "Quicksort": checkpoint(
        [[4, 2, 4, 1], [1, 5, 3, 3], [7, 2, 1, 5]],
        """pivot = x[len(x)//2]
left = [v for v in x if v < pivot]""",
        "left",
        "Which values enter left before recursion?",
        "Use the middle index, then scan in original order.",
        "Partitioning keeps every value strictly below the pivot in encounter order. Sorting that partition happens later.",
    ),
    "Link reversal": checkpoint(
        arrays,
        """links = {x[0]:x[1], x[1]:x[2], x[2]:None}
prev, head = None,x[0]
for _ in range(2):
    nxt = links[head]
    links[head] = prev
    prev,head = head,nxt
heads = [prev,head]""",
        "heads",
        "Which nodes head the reversed and untouched parts? Give heads.",
        "Save the next node before redirecting a link.",
        "After two reversals the second node points back to the first. The saved third node starts the untouched part.",
    ),
    "Merging linked lists": checkpoint(
        [[[1, 4], [2, 5]], [[3, 6], [1, 2]], [[2, 3], [4, 5]]],
        """a,b = x
tail = None
for _ in range(2):
    if a[0] <= b[0]:
        tail = a.pop(0)
    else:
        tail = b.pop(0)""",
        "tail",
        "These lists model two chains. What value is at the merged tail after two links?",
        "Only the chosen chain advances.",
        "The smaller head becomes the new tail each time. Both chosen nodes can come from the same chain.",
    ),
    "Stack": checkpoint(
        ["ab-c", "abc--", "a-bc"],
        """stack = []
for c in x:
    if c == "-":
        stack.pop()
    else:
        stack.append(c)""",
        "stack",
        "What remains on the stack, bottom to top? Give a list.",
        "A dash removes the most recent item still present.",
        "Each pop removes the rightmost item. Earlier entries survive until everything above them has been removed.",
    ),
    "Queue": checkpoint(
        ["ab-c", "abc--", "a-bc"],
        """queue = []
for c in x:
    if c == "-":
        queue.pop(0)
    else:
        queue.append(c)""",
        "queue",
        "What remains in the queue, front to back? Give a list.",
        "A dash serves the earliest waiting arrival.",
        "Items join on the right and leave from the left. The remaining arrivals keep their order.",
    ),
    "Monotonic stack": checkpoint(
        arrays,
        """pending = []
for i,v in enumerate(x):
    while pending and x[pending[-1]] < v:
        pending.pop()
    pending.append(i)""",
        "pending",
        "Which indices are still waiting for a greater value? Give pending.",
        "Store indices, but compare their values.",
        "Each new value resolves smaller entries at the top. Surviving indices have no larger value to their right.",
    ),
    "Monotonic deque": checkpoint(
        arrays,
        """from collections import deque
q = deque()
for i,v in enumerate(x):
    while q and q[0] <= i-3:
        q.popleft()
    while q and x[q[-1]] <= v:
        q.pop()
    q.append(i)
indices = list(q)""",
        "indices",
        "Which candidate indices remain in the deque for the last window of three?",
        "Expire old indices at the front and remove weaker candidates at the back.",
        "A newer value at least as large outlasts the older one. The surviving indices increase while their values decrease.",
    ),
    "Tree traversal": checkpoint(
        trees,
        """root,left,right = x
children = {root:[left,right]}
order = []
def visit(node):
    for child in children.get(node,[]):
        visit(child)
    order.append(node)
visit(root)""",
        "order",
        "What does the list named order contain after visit(root) finishes?",
        "Look at where append sits relative to the recursive calls.",
        "This is postorder. Both children finish from left to right before their parent is recorded.",
    ),
    "Tree height": checkpoint(
        [[2, 1], [3, 3], [0, 4]],
        """left_height,right_height = x
height = 1+max(left_height,right_height)""",
        "height",
        "Given the two subtree heights in nodes, what height does their parent report?",
        "Follow the longer downward path.",
        "A longest path uses one subtree and the parent itself. Equal branches contribute only once.",
    ),
    "Binary search tree": checkpoint(
        [[8, 3, 9], [8, 3, 6], [8, 3, 3]],
        """root,left,candidate = x
low,high = left,root
valid = low < candidate < high""",
        "valid",
        "Can candidate be the right child of the root’s left child? Give True or False.",
        "Keep the upper bound inherited from the root.",
        "The candidate must exceed its parent and still lie below the root. Strict bounds also exclude duplicates.",
    ),
    "Binary heap": checkpoint(
        [[2, 5, 4, 1], [1, 4, 3, 2], [2, 3, 5, 6]],
        """i = len(x)-1
while i and x[i] < x[(i-1)//2]:
    p = (i-1)//2
    x[i],x[p] = x[p],x[i]
    i = p""",
        "x",
        "What is the min-heap array after the last item bubbles up?",
        "The parent of index 3 is 1, then 0.",
        "Only the path from the new leaf to the root can violate heap order. Stop when the parent is small enough.",
    ),
    "Running median": checkpoint(
        [[1, 5, 7], [2, 8, 3], [4, 9, 1]],
        """import heapq
a,b,v = x
lower,upper = [-a],[b]
heapq.heappush(upper,-heapq.heappushpop(lower,-v))
if len(upper)>len(lower):
    heapq.heappush(lower,-heapq.heappop(upper))
median = -lower[0]""",
        "median",
        "What is the median after inserting v and rebalancing?",
        "The negated lower heap exposes the largest value of the lower half.",
        "After balancing, lower contains the two smallest values with signs reversed. Its root represents the middle value.",
    ),
    "Subsets": checkpoint(
        [[2, 1, 3], [4, 5], [1, 2, 3, 4]],
        """subsets = [[]]
for v in x:
    added = [s+[v] for s in subsets]
    subsets += added
count = len(added)""",
        "count",
        "How many new subsets does the last iteration add?",
        "Start with one empty subset.",
        "Each existing subset gets one copy containing the new value. The final batch has as many entries as the entire previous collection.",
    ),
    "Permutations": checkpoint(
        arrays,
        """prefix = [x[1]]
remaining = [v for v in x if v not in prefix]
branches = [prefix+[v] for v in remaining]""",
        "branches",
        "Which two-item prefixes does this branch explore next? Give branches.",
        "Keep the first choice fixed and try each unused value in order.",
        "Each child extends the same prefix by one unused value. Sibling branches make independent choices.",
    ),
    "Breadth-first search": checkpoint(
        graphs,
        """queue = [0]
seen = {0}
for _ in range(2):
    u = queue.pop(0)
    for v in x[u]:
        if v not in seen:
            queue.append(v)
            seen.add(v)""",
        "queue",
        "What is in queue after expanding two vertices, front first?",
        "x[u] lists neighbours. New discoveries join the back.",
        "The second neighbour of 0 is still waiting when the first neighbour discovers a deeper vertex. That deeper vertex goes behind it.",
    ),
    "Depth-first search": checkpoint(
        graphs,
        """order = []
def visit(u):
    if u in order:
        return
    order.append(u)
    for v in x[u]:
        visit(v)
visit(0)""",
        "order",
        "What is the discovery order, following each neighbour list from left to right?",
        "Finish a recursive visit before taking the next sibling.",
        "The first neighbour’s descendants are visited before the second neighbour of 0. A later edge to a visited vertex adds nothing.",
    ),
    "Topological sort": checkpoint(
        [[1, 2, 1], [2, 1, 2], [1, 1, 2]],
        """indegree = [0]+x
ready = []
for v in [1,2,3]:
    indegree[v] -= 1
    if indegree[v] == 0:
        ready.append(v)""",
        "ready",
        "Removing vertex 0 clears one incoming edge per neighbour. Which vertices become ready?",
        "A vertex needs all its prerequisites cleared.",
        "Only vertices starting with one incoming edge reach zero. Others still depend on another vertex.",
    ),
    "Interval scheduling": checkpoint(
        [[[1, 4], [2, 3], [3, 5]], [[0, 2], [1, 4], [4, 6]], [[1, 5], [2, 4], [3, 6]]],
        """end = -1
starts = []
for a,b in sorted(x,key=lambda pair:pair[1]):
    if a >= end:
        starts.append(a)
        end = b""",
        "starts",
        "Which start times are selected, in order?",
        "Sort by finish time. Touching endpoints are allowed.",
        "The earliest compatible finish leaves the most room for future intervals. A rejected interval leaves end unchanged.",
    ),
    "Memoisation": checkpoint(
        [4, 5, 3],
        """from functools import cache
computed = []
@cache
def f(n):
    computed.append(n)
    if n < 2:
        return n
    return f(n-1)+f(n-2)
f(x)""",
        "computed",
        "Which arguments actually enter the function body, in order? Give computed.",
        "Python evaluates the left recursive call first. Cache hits skip the body.",
        "The first descent reaches 1, then f(2) also needs 0. Every later request for a smaller argument finds a cached result.",
    ),
    "Tabulation": checkpoint(
        arrays,
        """older = best = 0
for v in x[:3]:
    older,best = best,max(best,older+v)
state = [older,best]""",
        "state",
        "For a maximum sum with no adjacent picks, what is [older, best] after three items?",
        "Both expressions use the old values before assignment.",
        "Skipping keeps the previous best. Taking the new value uses the best from two steps back to avoid adjacent picks.",
    ),
    "Knapsack": checkpoint(
        [[2, 3], [3, 5], [1, 4]],
        """weight,value = x
dp = [0]*7
for capacity in range(6,weight-1,-1):
    dp[capacity] = max(dp[capacity],value+dp[capacity-weight])""",
        "dp",
        "What is the capacity table dp after processing this single item?",
        "The loop visits larger capacities first.",
        "Every smaller source cell still holds its old value. Each capacity that fits the item gains its value only once.",
    ),
    "Common subsequences": checkpoint(
        [["ab", "ac"], ["ab", "ba"], ["ab", "ab"]],
        """a,b = x
dp = [[0]*3 for _ in range(3)]
for i,u in enumerate(a,1):
    for j,v in enumerate(b,1):
        if u == v:
            dp[i][j] = 1+dp[i-1][j-1]
        else:
            dp[i][j] = max(dp[i-1][j],dp[i][j-1])
row = dp[2]""",
        "row",
        "What is the last row of the common subsequence table, including the empty prefix?",
        "Fill the first row of comparisons before the second.",
        "A match extends the diagonal by one. A mismatch keeps the better length from above or left, allowing either character to be skipped.",
    ),
    "Union-find": checkpoint(
        [[1, 2, 3, 3], [2, 1, 3, 3], [1, 3, 2, 3]],
        """i = 0
while i != x[i]:
    x[i] = x[x[i]]
    i = x[i]""",
        "x",
        "What is the parent array x after finding the root of 0 with path halving?",
        "Jump to the updated parent after each rewrite.",
        "Each visited node points to its grandparent. Skipped nodes keep their original parent, so a single find can leave some paths partly compressed.",
    ),
    "Dijkstra": checkpoint(
        [[3, 8, 2], [4, 5, 3], [2, 7, 1]],
        """cost,direct,weight = x
import heapq
q = [(direct,2)]
best = direct
if cost+weight < best:
    best = cost+weight
    heapq.heappush(q,(best,2))
next_cost,node = heapq.heappop(q)""",
        "next_cost",
        "A vertex at distance cost offers another route to node 2. Which distance comes off the heap first?",
        "Compare the direct distance with the cost through this vertex.",
        "The smaller tentative distance wins. If a better route was pushed, the older entry stays in the heap until it can be discarded.",
    ),
    "Bellman-Ford": checkpoint(
        [[[1, 2, 3], [0, 1, 2]], [[0, 1, 2], [1, 2, 3]], [[0, 1, 4], [1, 2, -2]]],
        """d = [0,99,99]
for u,v,w in x:
    if d[u] != 99:
        d[v] = min(d[v],d[u]+w)""",
        "d",
        "What is d after just one pass over these edges? 99 means unreachable so far.",
        "Use the listed edge order. Each update is immediately available.",
        "An edge can propagate a distance only once its source is reachable. An edge passed too early must wait until the next pass.",
    ),
    "Minimum spanning tree": checkpoint(
        [[0, 0, 0, 3], [0, 0, 2, 3], [0, 1, 2, 1]],
        """component = x
chosen = []
for u,v in [[0,2],[1,3],[2,3]]:
    if component[u] != component[v]:
        chosen = [u,v]
        break""",
        "chosen",
        "Edges are ordered by weight. Which edge does Kruskal accept next? Give [u, v].",
        "Equal labels mean the endpoints are already connected.",
        "An edge inside a component would create a cycle. The first edge joining different components is the cheapest eligible one.",
    ),
    "Trie": checkpoint(
        [["an", "at"], ["an", "and"], ["at", "as", "an"]],
        """root = {}
for word in x:
    node = root
    for c in word:
        node = node.setdefault(c,{})
    node["#"] = True
keys = sorted(root["a"])""",
        "keys",
        "Which keys are directly under the shared prefix a? Give keys in sorted order.",
        "Follow only one more character from a.",
        "Words with the same next letter share a branch. The end marker appears only at a complete word, and none of these words ends at a.",
    ),
    "Bit manipulation": checkpoint(
        [[5, 3, 5, 3], [2, 7, 7, 2], [6, 6, 1, 1]],
        """bits = 0
for v in x[:3]:
    bits ^= v""",
        "bits",
        "What decimal value is in bits before the fourth XOR?",
        "Two copies of the same value cancel under XOR.",
        "XOR can be regrouped. The repeated pair contributes zero, leaving the unpaired value from the first three.",
    ),
    "String matching": checkpoint(
        ["ababa", "ababc", "abaa"],
        """prefix = [0]*len(x)
for i in range(1,len(x)):
    j = prefix[i-1]
    while j and x[i] != x[j]:
        j = prefix[j-1]
    prefix[i] = j + (x[i] == x[j])""",
        "prefix",
        "What is the prefix table after scanning this string?",
        "For each ending position, look for the longest proper prefix that also ends there.",
        "On a mismatch the previous border suggests a shorter candidate. A matching character extends the surviving candidate by one.",
    ),
    "Fenwick tree": checkpoint(
        [3, 5, 2],
        """visited = []
i = x
while i <= 8:
    visited.append(i)
    i += i & -i""",
        "visited",
        "Which one-based indices receive this update, in order?",
        "i & -i isolates the lowest set bit.",
        "Adding the lowest set bit moves to the next larger range containing the updated position. The path stops after index 8.",
    ),
    "Segment tree": checkpoint(
        arrays,
        """t = [0]*4+x
for i in [3,2,1]:
    t[i] = t[2*i]+t[2*i+1]
internal = t[1:4]""",
        "internal",
        "What sums are stored in internal, starting at the root?",
        "Compute the two child sums before the root.",
        "Index 2 covers the first pair and index 3 covers the second. Index 1 combines both pairs.",
    ),
    "Balanced trees": checkpoint(
        [[8, 4, 6], [7, 3, 5], [9, 2, 4]],
        """root,left,middle = x
right_child = {left:middle}
left_child = {root:left}
left_child[root] = right_child[left]
right_child[left] = root
new_root = left
nodes = [new_root,left_child[root]]""",
        "nodes",
        "After this right rotation, what are [new root, old root’s new left child]?",
        "Track the subtree between the two rotating keys.",
        "The left child rises. Its former right subtree moves under the old root on the left, preserving the sorted order.",
    ),
}
