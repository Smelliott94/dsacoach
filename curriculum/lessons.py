"""Each lesson has a short introduction and two tasks with annotated inputs.

The first input drives the walkthrough. build.py runs every example against
the reference implementation and keeps additional grading cases out of the UI.
"""

lessons = {
    "Linear scan": (
        (
            "Imagine reading scores one at a time. Keep the highest score you’ve seen "
            "and replace it only when a higher one arrives. After each step, you know "
            "the winner so far."
        ),
        (
            (
                "Find the largest number in the list in one pass. Return None for an "
                "empty list. Don’t use max or sort the list."
            ),
            [
                ([3, 8, 2, 5], "8 takes the lead from 3. Neither 2 nor 5 beats it."),
                (
                    [-6, -2, -9],
                    "−2 is closest to zero. Starting with 0 would give a score nobody earned.",
                ),
                (
                    [4, 7, 7, 1],
                    "The second 7 ties the first, so the best score stays 7.",
                ),
            ],
        ),
        (
            (
                "Count how many temperatures set a new record high. The first reading "
                "counts, and tying a record doesn’t count again."
            ),
            [
                (
                    [12, 15, 13, 17],
                    "12, 15 and 17 set records. The dip to 13 adds nothing.",
                ),
                (
                    [8, 8, 7, 8],
                    "Only the first 8 counts. Getting back to 8 never beats it.",
                ),
                ([-5, -3, -4, -2], "The record rises from −5 to −3 and then to −2."),
            ],
        ),
    ),
    "Recursion": (
        (
            "To work out 4 factorial, multiply 4 by the answer for 3 factorial. Keep "
            "asking a smaller question until you reach a case you can answer directly. "
            "Each waiting call then finishes its multiplication."
        ),
        (
            (
                "Write a recursive function for n factorial, the product of the whole "
                "numbers from 1 to n. The input is nonnegative and 0 factorial is 1."
            ),
            [
                (4, "4 × 3 × 2 × 1 gives 24."),
                (5, "Reuse the answer for 4. One more multiplication gives 5 × 24."),
                (
                    0,
                    "There are no factors left. Returning 1 lets the waiting multiplications finish.",
                ),
            ],
        ),
        (
            (
                "Count every integer in a list, including integers inside lists nested "
                "at any depth. Count repeated values separately."
            ),
            [
                (
                    [1, [2, [3]], 4],
                    "Open both inner lists and you’ll find four integers in total.",
                ),
                (
                    [[7, 7], [], [7]],
                    "All three copies of 7 count. The empty list contributes nothing.",
                ),
                ([[[10]], 20], "The extra brackets around 10 don’t change the count."),
            ],
        ),
    ),
    "Frequency counting": (
        (
            "Give each letter its own tally. Reading “cabba” adds one mark for c, two "
            "for a and two for b. The order you read the letters in doesn’t change "
            "their counts."
        ),
        (
            (
                "Count the letters a, b and c in a lowercase English string. Return "
                "their counts in that order and ignore other letters."
            ),
            [
                (
                    "cabba",
                    "There are two a’s, two b’s and one c. Report a first even though c appears first.",
                ),
                (
                    "banana",
                    "Three a’s and one b count. Ignore both n’s and leave the c count at zero.",
                ),
                ("cccc", "Only the third tally changes."),
            ],
        ),
        (
            (
                "Can you rearrange all the lowercase letters to make a word that reads "
                "the same forwards and backwards? Return True or False."
            ),
            [
                (
                    "aabbc",
                    "One arrangement is “abcba”. The single c sits in the middle.",
                ),
                (
                    "aabc",
                    "Both b and c need the middle spot, but there’s only room for one.",
                ),
                ("bbaa", "“abba” works because every letter has a partner."),
            ],
        ),
    ),
    "Prefix sums": (
        (
            "A prefix is the first part of a list. If you walk 2, 4 and 1 km, your "
            "cumulative distances are 0, 2, 6 and 7 km, starting before day one. To "
            "find the last two days’ distance, subtract the first day’s 2 km from 7 km."
        ),
        (
            (
                "Given [numbers, queries], return one sum per query in order. Each "
                "[start, end] includes the start index and stops just before end. Count"
                " from 0."
            ),
            [
                (
                    [[2, 4, 1], [[1, 3], [0, 2]]],
                    "The first range picks 4 + 1. The second picks 2 + 4. That gives [5, 6].",
                ),
                (
                    [[5, -2, 3], [[0, 3], [1, 2]]],
                    "The whole list adds to 6. The second range contains only −2.",
                ),
                (
                    [[6, 8], [[1, 1], [1, 2]]],
                    "Equal endpoints select nothing, so the first sum is 0. Extending the end by one includes 8.",
                ),
            ],
        ),
        (
            (
                "Find the first index where the totals on either side match. Leave out "
                "the number at that index. An empty side counts as 0. Return the "
                "zero-based index or −1 if none works."
            ),
            [
                (
                    [1, 2, 9, 3],
                    "Skip the 9 at index 2. The left side adds to 1 + 2, exactly the 3 on the right.",
                ),
                ([4, 0, 0, 4], "Either zero balances the list. Index 1 comes first."),
                (
                    [1, 2, 4],
                    "The left and right totals are 0 and 6, then 1 and 4, then 3 and 0. They never match.",
                ),
            ],
        ),
    ),
    "In-place compaction": (
        (
            "Think of zeros as empty seats. Scan from left to right, moving each "
            "nonzero number into the next available seat. The write position never gets"
            " ahead of the scan, so you can reuse the same list without losing unread "
            "numbers."
        ),
        (
            (
                "Move every zero to the end of the original list. Keep the other "
                "numbers in their original order and return the same list."
            ),
            [
                (
                    [0, 3, 0, 2],
                    "3 fills the first gap and 2 fills the next. The two zeros end up at the back.",
                ),
                ([5, 0, 0, -2, 4], "Keep −2 between 5 and 4 as you close both gaps."),
                (
                    [0, 7, 7, 0],
                    "Both 7s stay. Moving zeros shouldn’t remove repeated numbers.",
                ),
            ],
        ),
        (
            (
                "In the original list, shorten each group of equal neighbours to one "
                "value. Keep separate groups in order and return the shortened list."
            ),
            [
                (
                    [1, 1, 2, 2, 1],
                    "The first two 1s become one. The final 1 stays because 2 separates the groups.",
                ),
                (
                    [4, 4, 4, 4],
                    "All four entries belong to one group, so keep a single 4.",
                ),
                ([3, 2, 3, 2], "No two neighbours match, so every entry stays."),
            ],
        ),
    ),
    "Hash sets": (
        (
            "A set lets you ask “Have I seen this before?” Check each number before "
            "adding it. The first successful lookup tells you exactly when a repeat "
            "occurs."
        ),
        (
            (
                "Read the numbers from left to right. Return the first value you "
                "encounter for a second time, or None if every value is different."
            ),
            [
                (
                    [4, 2, 2, 4],
                    "2 repeats before 4 does, even though 4 appeared first.",
                ),
                ([0, 5, 0], "Zero is a valid repeated value."),
                ([5, 1, 3], "Each value appears once, so there’s no repeat to return."),
            ],
        ),
        (
            (
                "Can you pick two different positions whose values add up to 6? Return "
                "True or False."
            ),
            [
                ([5, 8, 1], "5 and 1 make 6 even though they aren’t neighbours."),
                ([3, 4], "One 3 can’t be used twice. There’s no 2 to go with 4."),
                (
                    [3, 3],
                    "These 3s occupy different positions, so they make a valid pair.",
                ),
            ],
        ),
    ),
    "Hash tables": (
        (
            "A hash table uses a key to choose where to look. With three buckets, 1 and"
            " 4 both leave remainder 1 when divided by 3. Store both keys in that "
            "bucket and compare them when searching."
        ),
        (
            (
                "Return three lists for buckets 0, 1 and 2. Put each integer key in "
                "bucket key % 3, keeping only its first appearance and preserving "
                "arrival order within each bucket."
            ),
            [
                (
                    [4, 1, 3, 2],
                    "3 goes in bucket 0. Both 4 and 1 go in bucket 1, in that order. 2 goes in bucket 2.",
                ),
                (
                    [2, 5, 2, 8],
                    "All three distinct keys share bucket 2. Ignore the second 2.",
                ),
                ([-1, 0, 1], "In Python, −1 % 3 is 2, so −1 goes in the last bucket."),
            ],
        ),
        (
            (
                "Each [name, value] sets or replaces a value. Return the latest value "
                "for each name, ordered by when the name first appeared."
            ),
            [
                (
                    [["a", 1], ["b", 2], ["a", 4]],
                    "Updating a changes its value to 4 and keeps it ahead of b.",
                ),
                ([["z", 5], ["a", 7]], "z arrived before a, so 5 comes first."),
                (
                    [["x", 8], ["x", 0], ["x", 3]],
                    "Three updates to one name leave just the latest value, 3.",
                ),
            ],
        ),
    ),
    "Two pointers": (
        (
            "Start at both ends of a sorted list. If the pair’s sum is too small, even "
            "the largest partner is too small for the left number. Move the left pointer one step right. If the sum is "
            "too large, move the right pointer one step left."
        ),
        (
            (
                "Given a list sorted from smallest to largest, can two different "
                "positions add up to 10? Return True or False."
            ),
            [
                (
                    [1, 3, 7, 11],
                    "The outer pair makes 12. Looking inward reveals 3 + 7.",
                ),
                (
                    [2, 5, 9],
                    "The only 5 can’t pair with itself, and neither 8 nor 1 is present.",
                ),
                ([1, 5, 5, 8], "The two 5s are at different positions, so they count."),
            ],
        ),
        (
            (
                "Square every number in this sorted list. Return the squares from "
                "smallest to largest without sorting again."
            ),
            [
                (
                    [-5, -1, 2],
                    "Squaring turns −5 into 25, so the first number produces the largest square.",
                ),
                (
                    [-4, -2, -1],
                    "All numbers are negative. Their squares come out in reverse order.",
                ),
                ([-3, 0, 3], "Both ends produce 9. Keep both copies after the zero."),
            ],
        ),
    ),
    "Sliding window": (
        (
            "Imagine a frame around consecutive letters. Extend it one letter at a "
            "time. When a letter repeats inside the frame, slide the left edge past its"
            " earlier copy. Remember the widest valid frame you’ve seen."
        ),
        (
            (
                "Return the length of the longest continuous stretch of text with no "
                "repeated letters. You can’t skip letters."
            ),
            [
                ("abba", "“ab” and “ba” both work. Every longer stretch repeats b."),
                (
                    "dvdf",
                    "After the second d arrives, keep the v. That gives “vdf”, length 3.",
                ),
                (
                    "aaaa",
                    "Any two neighbours repeat a, so one letter is the best you can do.",
                ),
            ],
        ),
        (
            (
                "A camera records 1 for a clear frame and 0 for a dropped frame. Return"
                " the longest run of consecutive frames containing at most one 0."
            ),
            [
                (
                    [1, 1, 0, 1, 0, 1],
                    "The first four frames contain one drop. Including the fifth would add a second.",
                ),
                ([0, 1, 1, 1], "One dropped frame is allowed, so all four count."),
                ([0, 0, 0], "A single frame fits the rule. Any pair has two drops."),
            ],
        ),
    ),
    "Fast and slow pointers": (
        (
            "Follow the same chain with two markers. Move one marker one link at a time"
            " and the other two links. If the faster marker catches the slower one "
            "after they start, the path loops. If it reaches the end, the path stops."
        ),
        (
            (
                "Start at index 0. Each number tells you the next index to visit, and "
                "−1 means stop. Return True if you’ll keep looping."
            ),
            [
                (
                    [1, 2, 1],
                    "The path is 0 → 1 → 2 → 1. From here, 1 and 2 repeat forever.",
                ),
                (
                    [2, 1, -1],
                    "Go straight from 0 to 2 and stop. The loop at 1 is never reached.",
                ),
                ([0], "Index 0 sends you straight back to itself."),
            ],
        ),
        (
            (
                "Starting at page 0, follow the next page numbers until you stop at −1 "
                "or enter a loop. Return the number of pages in the loop, or 0 if the "
                "path stops."
            ),
            [
                (
                    [1, 2, 3, 1],
                    "Page 0 leads into the loop. Only pages 1, 2 and 3 repeat.",
                ),
                ([1, 1], "Page 1 sends you back to itself, so the loop has length 1."),
                ([2, 0, -1], "Page 0 leads to 2, where the path ends."),
            ],
        ),
    ),
    "Binary search": (
        (
            "In a sorted list, one comparison can rule out half the remaining "
            "positions. To find the first value that reaches a threshold, keep the "
            "middle position as a candidate when it qualifies and check whether an "
            "earlier one works."
        ),
        (
            (
                "Return the first zero-based index whose value is at least 5 in a "
                "sorted list. If no value qualifies, return the list length."
            ),
            [
                ([1, 5, 5, 7], "Both 5s qualify. The first one is at index 1."),
                ([1, 2, 4, 6], "There’s no 5, but 6 clears the threshold at index 3."),
                ([1, 4], "Neither entry reaches 5, so return the length, 2."),
            ],
        ),
        (
            (
                "Given a nonnegative integer, find the smallest whole number whose "
                "square is at least that large."
            ),
            [
                (17, "4² is only 16. The next square, 5², reaches 25."),
                (16, "4² matches the target exactly, so there’s no need to round up."),
                (2, "1² falls short and 2² is enough."),
            ],
        ),
    ),
    "Insertion sort": (
        (
            "Think of sorting cards in your hand. Take the next card and slide it left "
            "past larger cards until it fits. Everything up to that card is now sorted."
            " A nearly sorted hand needs very few moves."
        ),
        (
            (
                "Use insertion sort to order the numbers from smallest to largest. "
                "Return the sorted list."
            ),
            [
                ([3, 1, 2], "Slide 1 ahead of 3. Then tuck 2 between 1 and 3."),
                ([1, 2, 5, 4], "Only 4 needs to move, one place to the left."),
                ([2, -1, 2], "Move −1 to the front. Both copies of 2 stay in order."),
            ],
        ),
        (
            (
                "How many neighbouring swaps does insertion sort make? Move each new "
                "number left past larger values and stop when it fits. Equal values "
                "stay in place."
            ),
            [
                ([3, 1, 2], "1 passes 3 once, then 2 passes 3 once. That’s two swaps."),
                ([3, 2, 1], "2 moves one place and 1 moves two more, for three swaps."),
                ([1, 2, 2], "The equal 2s are already in order, so nothing moves."),
            ],
        ),
    ),
    "Selection sort": (
        (
            "Find the smallest number and swap it into the first position. Leave that "
            "position alone and repeat with the remaining numbers. Each round fixes one"
            " position with at most one swap."
        ),
        (
            (
                "Use selection sort to put the numbers in ascending order. Return the "
                "sorted list."
            ),
            [
                (
                    [4, 2, 1, 3],
                    "Swap 1 with 4 to get [1, 2, 4, 3]. One more swap puts 3 before 4.",
                ),
                ([3, 2, 1], "Swapping the two ends puts all three numbers in order."),
                ([2, -1, -1], "Both −1s belong before 2. Keep both copies."),
            ],
        ),
        (
            (
                "Count the swaps selection sort makes. Each round, choose the first "
                "occurrence of the smallest remaining number. Count a swap only if it "
                "changes positions."
            ),
            [
                (
                    [3, 2, 1],
                    "Swap 3 and 1 once. The middle number is already in place.",
                ),
                (
                    [2, 1, 1],
                    "Take the first 1 to get [1, 2, 1]. The other 1 needs a second swap.",
                ),
                (
                    [1, 2, 3],
                    "Each minimum is already in position, so the count is zero.",
                ),
            ],
        ),
    ),
    "Bubble sort": (
        (
            "Compare neighbouring numbers from left to right. Swap them whenever the "
            "larger one is on the left. Each pass carries the largest remaining number "
            "to its final position at the right."
        ),
        (
            (
                "Use bubble sort to put the numbers in ascending order. Return the "
                "sorted list."
            ),
            [
                ([3, 1, 2], "3 moves past 1 and then 2 in a single pass."),
                (
                    [2, 3, 1],
                    "The first pass gives [2, 1, 3]. A second pass moves 1 to the front.",
                ),
                ([2, 2, -1], "The two 2s stay in order while −1 moves left."),
            ],
        ),
        (
            (
                "Count every swap bubble sort makes as it orders the list. Only swap "
                "neighbouring numbers when the left one is larger."
            ),
            [
                ([2, 3, 1], "Swap 3 with 1, then 2 with 1 on the next pass."),
                (
                    [3, 2, 1],
                    "Moving 3 to the end takes two swaps. Putting 1 before 2 takes one more.",
                ),
                (
                    [1, 1, 3],
                    "Equal neighbours don’t need swapping. The count stays at zero.",
                ),
            ],
        ),
    ),
    "Merge sort": (
        (
            "Split the list in half until each piece has at most one number. To join "
            "two sorted pieces, repeatedly take the smaller front number. Once one "
            "piece runs out, copy the rest of the other."
        ),
        (
            "Use merge sort to return the numbers in ascending order.",
            [
                (
                    [4, 1, 3, 2],
                    "Sort the halves into [1, 4] and [2, 3]. Taking the smaller front each time gives 1, 2, 3, 4.",
                ),
                (
                    [3, -1, 2],
                    "The halves can have different lengths. −1 still comes first.",
                ),
                (
                    [2, 1, 2, 1],
                    "Both halves contain a 1 and a 2. The merge keeps all four entries.",
                ),
            ],
        ),
        (
            (
                "Given two sorted lists [a, b], combine them into one sorted list in "
                "linear time. Keep all duplicates."
            ),
            [
                (
                    [[1, 4], [2, 3]],
                    "Take 1 from the left list, then 2 and 3 from the right, then 4.",
                ),
                ([[1, 3], [1, 2, 3]], "Both lists contribute a 1 and a 3."),
                (
                    [[2], [3, 5, 7]],
                    "After 2 comes out, the rest of the second list is already in order.",
                ),
            ],
        ),
    ),
    "Quicksort": (
        (
            "Choose a number called the pivot. Group values below it, equal to it and "
            "above it. The middle group is already in place. Sort the two outside "
            "groups the same way."
        ),
        (
            (
                "Use three-way quicksort to return the numbers in ascending order. "
                "Group all copies of the pivot together."
            ),
            [
                (
                    [4, 2, 3, 3, 1],
                    "Using 3 as the pivot gives [2, 1], [3, 3] and [4]. Only the first group still needs sorting.",
                ),
                (
                    [7, 7, 7],
                    "All three values land in the middle group. There’s nothing left to split.",
                ),
                ([0, -2, 5, -1], "The two negatives belong before 0, with −2 first."),
            ],
        ),
        (
            (
                "Find the lower median of a nonempty list without sorting the entire "
                "list. For an even count, take the smaller of the two middle values."
            ),
            [
                ([3, 1, 4, 2], "In order, the middle pair would be 2 and 3. Choose 2."),
                ([8, 1, 5, 3, 7], "Two values lie below 5 and two above it."),
                (
                    [2, 2, 1, 9],
                    "Both middle positions hold 2. Repeated values still take up positions.",
                ),
            ],
        ),
    ),
    "Link reversal": (
        (
            "A linked list is a chain of nodes, each pointing to the next one. Before "
            "turning a link around, save where it used to point. That way you can keep "
            "walking forward while the chain behind you grows in reverse."
        ),
        (
            (
                "Build a chain from the input values, then reverse its links. Return "
                "the new first node as [value, next], with None at the end. An empty "
                "list gives None."
            ),
            [
                (
                    [1, 2, 3],
                    "The chain 1 → 2 → 3 becomes 3 → 2 → 1. The last link points to None.",
                ),
                ([5, 9], "9 becomes the first node and 5 becomes the last."),
                ([7], "The only node is both first and last. Its next link is None."),
            ],
        ),
        (
            (
                "For each train car, return [previous car, next car] in the original "
                "order. Use None wherever there’s no neighbour."
            ),
            [
                (
                    [4, 7, 9],
                    "The middle car 7 sits between 4 and 9. The two end cars each have one missing neighbour.",
                ),
                (
                    [3, 8],
                    "The first car sees only 8 ahead. The second sees only 3 behind.",
                ),
                ([6], "A lone car has no neighbours on either side."),
            ],
        ),
    ),
    "Merging linked lists": (
        (
            "Look at the first node of each sorted chain. Attach the smaller one to the"
            " result, then advance only that chain. Once a chain runs out, attach the "
            "entire remaining tail."
        ),
        (
            (
                "Merge two sorted chains [a, b] into one sorted chain. Each node is "
                "[value, next] and None marks the end. Return the first node and keep "
                "duplicates."
            ),
            [
                (
                    [[1, [4, None]], [2, None]],
                    "Take 1, then 2, then attach the remaining 4. The chain reads 1 → 2 → 4.",
                ),
                (
                    [[3, None], [1, [3, None]]],
                    "1 comes first. Both nodes holding 3 must remain.",
                ),
                (
                    [None, [2, [5, None]]],
                    "The first chain is empty, so the second chain is the whole answer.",
                ),
            ],
        ),
        (
            (
                "In a sorted chain, keep just one node from each group of equal values."
                " Each node is [value, next] and None ends the chain. Return the first "
                "remaining node."
            ),
            [
                (
                    [1, [1, [2, None]]],
                    "Skip the second 1 so the first links straight to 2.",
                ),
                (
                    [1, [3, [3, None]]],
                    "The repeated value is at the end. The first 3 becomes the last node.",
                ),
                (
                    [5, [5, [5, None]]],
                    "All three values match, so only one node remains.",
                ),
            ],
        ),
    ),
    "Stack": (
        (
            "Think of a stack of plates. The last plate you put down is the first one "
            "you pick up. For brackets, each closing symbol must match the most recent "
            "opening symbol still waiting."
        ),
        (
            (
                "Check whether every ( or [ has a matching closing bracket in the right"
                " order. Return True for properly nested pairs and False otherwise. The"
                " input contains only () and []."
            ),
            [
                (
                    "([])",
                    "The square brackets close first, then the outer parentheses close.",
                ),
                ("([)]", "The ) tries to close the outer pair while [ is still open."),
                (
                    "()[]",
                    "Both pairs close in order. They don’t have to sit inside one another.",
                ),
            ],
        ),
        (
            (
                "Remove two identical neighbouring letters at a time until no such pair"
                " remains. Return the text that survives."
            ),
            [
                (
                    "abbaca",
                    "Removing bb leaves “aaca”. The newly adjacent aa disappear too, leaving “ca”.",
                ),
                ("abba", "Once bb disappears, the two a’s cancel. Nothing remains."),
                ("abca", "The a’s are separated, so no pair can be removed."),
            ],
        ),
    ),
    "Queue": (
        (
            "Picture a line at a shop. New arrivals join the back and the person "
            "waiting longest leaves first. In Python, a deque lets you add at one end "
            "and remove from the other efficiently."
        ),
        (
            (
                "Each number joins the back of a queue. Each None serves the person at "
                "the front, if anyone is waiting. Return only the numbers served, in "
                "order."
            ),
            [
                (
                    [4, 7, None, 2, None],
                    "Serve 4 first. The next turn goes to 7 because 2 joined later. 2 is still waiting.",
                ),
                (
                    [None, 5, None],
                    "The first call finds an empty line. The second serves 5.",
                ),
                (
                    [8, 3, 1],
                    "Everyone joins and nobody is called, so the result is empty.",
                ),
            ],
        ),
        (
            (
                "Serve the first person, then move the next person to the back if "
                "anyone remains. Repeat until the line is empty. Return the order of "
                "service."
            ),
            [
                (
                    [1, 2, 3, 4],
                    "Serve 1 and move 2 back. The line is now [3, 4, 2], so 3 goes next.",
                ),
                ([5, 6, 7], "After 5 leaves, 6 moves behind 7. That puts 6 last."),
                (
                    [2, 9],
                    "After 2 leaves, moving the only remaining person changes nothing.",
                ),
            ],
        ),
    ),
    "Monotonic stack": (
        (
            "Keep a stack of positions still waiting for a larger value. When a new "
            "value beats the top, it answers that position’s question. Keep popping "
            "until the top is at least as large, then add the new position."
        ),
        (
            (
                "For each number, find the first strictly larger number to its right. "
                "Return those values in order, using None wherever there’s no larger "
                "number."
            ),
            [
                (
                    [2, 5, 3, 7],
                    "2 stops at 5, even though 7 is larger. Both 5 and 3 find 7.",
                ),
                ([4, 4, 6], "Equal values don’t qualify, so both 4s wait for 6."),
                (
                    [6, 3, 1],
                    "Every later number is smaller. None of the three positions finds a match.",
                ),
            ],
        ),
        (
            (
                "For each daily temperature, return how many days you must wait for a "
                "strictly warmer day. Use 0 if no warmer day follows."
            ),
            [
                (
                    [20, 18, 19, 22],
                    "20 waits three days for 22. Both 18 and 19 wait just one day.",
                ),
                (
                    [5, 5, 6],
                    "The second 5 isn’t warmer. The first day waits two days and the second waits one.",
                ),
                ([9, 7, 4], "Temperatures keep falling, so every wait is 0."),
            ],
        ),
    ),
    "Monotonic deque": (
        (
            "To track a moving maximum, keep promising positions in a double-ended "
            "queue. Drop expired positions from the front. At the back, discard smaller"
            " readings because the newer, larger reading will stay in the window "
            "longer."
        ),
        (
            (
                "Slide a window of three numbers one place at a time. Return the "
                "largest value in each complete window, in order."
            ),
            [
                (
                    [4, 1, 2, 5, 3],
                    "The first three peak at 4. The next two windows both contain 5.",
                ),
                ([9, 3, 2, 1], "When 9 leaves the window, 3 becomes the maximum."),
                ([-5, -2, -7], "There’s one full window. Its largest value is −2."),
            ],
        ),
        (
            (
                "Return the lowest reading in each stretch of four consecutive days. "
                "Move forward one day after each result."
            ),
            [
                (
                    [1, 5, 4, 3, 6, 2],
                    "The minimum rises from 1 to 3 when day one leaves, then falls to 2.",
                ),
                ([5, 2, 2, 8, 7], "Each window contains a 2, so both minima are 2."),
                ([6, 1, 4], "Three days don’t make a complete four-day window."),
            ],
        ),
    ),
    "Tree traversal": (
        (
            "Imagine reading a folder tree. You can name the folder before opening its "
            "contents, between its two branches, or after both. Those choices give "
            "preorder, inorder and postorder. Use the same rule in every branch."
        ),
        (
            (
                "List the values in preorder. Visit the root, then its entire left "
                "branch, then its right branch. A node is [value, left, right] and None"
                " means no node."
            ),
            [
                (
                    [4, [2, [1, None, None], None], [6, None, None]],
                    "Visit 4 first. Finish the left side, 2 then 1, before crossing to 6.",
                ),
                (
                    [3, None, [5, None, None]],
                    "With no left child, go straight from 3 to 5.",
                ),
                (
                    [2, [3, None, None], [1, None, None]],
                    "Follow the branches as given. The left child 3 comes before the right child 1.",
                ),
            ],
        ),
        (
            (
                "Return the leaf values from left to right. A leaf has no children. "
                "Each node is [value, left, right] and None marks a missing child."
            ),
            [
                (
                    [4, [2, [1, None, None], None], [6, None, None]],
                    "Only 1 and 6 have no children. Node 2 has a child, so leave it out.",
                ),
                ([7, None, [8, None, None]], "7 has one child. Only 8 is a leaf."),
                ([5, None, None], "A root with no children is itself a leaf."),
            ],
        ),
    ),
    "Tree height": (
        (
            "Ask each child how many nodes lie on its longest path down. Follow the "
            "taller side and add one for the current node. An empty branch contributes "
            "zero. Comparing the two heights also tells you whether the node is "
            "balanced."
        ),
        (
            (
                "Count the nodes on the longest path from the root to a leaf. An empty "
                "tree has depth 0. A node is [value, left, right] and None means no "
                "node."
            ),
            [
                (
                    [4, [2, [1, None, None], None], [6, None, None]],
                    "The path 4 → 2 → 1 has three nodes. The path through 6 has only two.",
                ),
                (
                    [2, [1, None, None], [3, None, None]],
                    "Both paths have two nodes. Count one path, even though the tree contains three nodes.",
                ),
                ([9, None, None], "A single root counts as one node."),
            ],
        ),
        (
            (
                "At every node, compare the heights of the left and right branches. "
                "Return True only if each difference is at most one. A tree is [value, "
                "left, right] or None."
            ),
            [
                (
                    [3, [2, [1, None, None], None], None],
                    "The root has two levels on the left and none on the right. The gap is too large.",
                ),
                (
                    [3, [2, [1, None, None], None], [4, None, None]],
                    "Adding 4 brings the root’s height difference down to one. Both branches also pass.",
                ),
                (
                    [
                        1,
                        [2, [3, [4, None, None], None], None],
                        [5, [6, None, None], None],
                    ],
                    "The root passes, but node 2 has a two-level gap. One failure makes the whole tree unbalanced.",
                ),
            ],
        ),
    ),
    "Binary search tree": (
        (
            "In a search tree, every value to the left must be smaller than the root "
            "and every value to the right must be larger. Carry those limits down the "
            "tree. A child can satisfy its parent and still break a grandparent’s rule."
        ),
        (
            (
                "Return True if the tree obeys the strict search-tree rule at every "
                "node. Left descendants must be smaller and right descendants larger. A"
                " node is [value, left, right] or None."
            ),
            [
                (
                    [5, [2, None, [4, None, None]], [8, None, None]],
                    "4 is greater than 2 and still below 5, so it fits both limits.",
                ),
                (
                    [5, [2, None, [7, None, None]], [8, None, None]],
                    "7 fits to the right of 2, but the entire left branch must stay below 5.",
                ),
                (
                    [5, None, [5, None, None]],
                    "The right child equals its parent. The rule requires a larger value.",
                ),
            ],
        ),
        (
            (
                "Given [tree, a, b], find the deepest node whose branch contains both "
                "keys, counting the node itself. Return its value. Both keys exist in "
                "the search tree. Nodes are [value, left, right] or None."
            ),
            [
                (
                    [[5, [2, [1, None, None], [3, None, None]], None], 1, 3],
                    "Both keys sit below 2. Their paths split there, so 2 is closer than 5.",
                ),
                (
                    [[5, [2, None, None], [8, None, None]], 2, 8],
                    "One key is on each side of 5. Their paths split at the root.",
                ),
                (
                    [[5, [2, None, None], None], 5, 2],
                    "5 is itself one of the keys and contains 2 below it.",
                ),
            ],
        ),
    ),
    "Binary heap": (
        (
            "A min-heap keeps the smallest value at the top. Add a new value at the "
            "end, then swap it with its parent while it’s smaller. Each parent only "
            "needs to beat or tie its own children, so the whole list needn’t be "
            "sorted."
        ),
        (
            (
                "Insert the numbers one at a time into a min-heap without heapq. Return"
                " the heap as a list in level order. Swap with a parent only when the "
                "new value is smaller."
            ),
            [
                (
                    [5, 2, 8, 1],
                    "1 climbs past 5 and then 2. The final list starts with 1, while 8 stays ahead of 5.",
                ),
                ([3, 7, 2], "2 swaps with 3 at the root. Its sibling 7 stays put."),
                (
                    [4, 4, 1],
                    "The first two 4s tie. The incoming 1 takes the root and both 4s remain.",
                ),
            ],
        ),
        (
            (
                "Return the three highest scores in descending order. Ties count as "
                "separate scores. If fewer than three arrive, return all of them."
            ),
            [
                (
                    [7, 2, 9, 4, 8],
                    "8 knocks 4 out of the top three. The winners are 9, 8 and 7.",
                ),
                ([6, 9, 9, 1], "Both 9s earn a place, followed by 6."),
                ([3, 8], "Only two scores arrived. Return the higher one first."),
            ],
        ),
    ),
    "Running median": (
        (
            "Keep the smaller half of the readings in one heap and the larger half in "
            "another. After each arrival, rebalance so their sizes differ by at most "
            "one. The middle values are now at the tops of the heaps."
        ),
        (
            (
                "Return the median after each number arrives. For an even number of "
                "readings, average the two middle values in sorted order."
            ),
            [
                (
                    [7, 1, 9, 2],
                    "After 7 and 1 the median is 4. With all four readings, the middle pair is 2 and 7, giving 4.5.",
                ),
                (
                    [2, 8, 3],
                    "The median goes from 2 to 5 and then to 3, even though 8 is still present.",
                ),
                (
                    [-4, -1, 3],
                    "The first two average to −2.5. Once 3 arrives, −1 sits in the middle.",
                ),
            ],
        ),
        (
            (
                "Report the middle bid after each arrival. When there are two middle "
                "bids, return the lower one. Every answer must be a bid you’ve seen."
            ),
            [
                (
                    [7, 1, 9, 2],
                    "The first pair gives 1. With four bids the middle pair is 2 and 7, so choose 2.",
                ),
                (
                    [2, 8, 3],
                    "After two bids take 2. The third bid, 3, becomes the middle one.",
                ),
                (
                    [5, 5, 1, 9],
                    "Both 5s count, so even with 1 and 9 present the middle bids are both 5.",
                ),
            ],
        ),
    ),
    "Subsets": (
        (
            "Imagine choosing toppings. For each topping you can include it or leave it"
            " out. Every choice doubles the number of possible sets, including the "
            "option to take nothing. Changing the order of the same toppings adds no "
            "new set."
        ),
        (
            (
                "List every subset of the distinct input numbers, including the empty "
                "subset. Keep the original order inside each subset, then sort the list"
                " of subsets as Python would."
            ),
            [
                (
                    [2, 1],
                    "The pair stays [2, 1] because 2 came first. The singletons appear in sorted order.",
                ),
                (
                    [1, 2, 3],
                    "Each of three numbers can be in or out, giving eight subsets.",
                ),
                ([4], "You can leave 4 out or take it. Both choices count."),
            ],
        ),
        (
            (
                "How many different selections of these distinct positive prices total "
                "exactly 6? Use each price at most once. Changing the order doesn’t "
                "create another selection."
            ),
            [
                (
                    [1, 2, 3, 6],
                    "Take 6 alone or take 1 + 2 + 3. That gives two selections.",
                ),
                ([1, 2, 4, 5], "The pairs 1 + 5 and 2 + 4 both work."),
                ([2, 3], "You can’t reuse 3, and taking both prices only reaches 5."),
            ],
        ),
    ),
    "Permutations": (
        (
            "Now imagine arranging people in seats. Choose someone for the first seat, "
            "arrange everyone left, then try a different first person. Here order "
            "matters. If two neighbours already break a rule, stop exploring that "
            "arrangement."
        ),
        (
            (
                "Return all possible orders of the distinct numbers. Sort the results "
                "as Python sorts lists, comparing the first position where two orders "
                "differ."
            ),
            [
                ([2, 1], "There are two orders. The one starting with 1 comes first."),
                (
                    [3, 1, 2],
                    "Each of three first choices leaves two ways to fill the other places. That makes six orders.",
                ),
                ([7], "There’s exactly one way to arrange one number."),
            ],
        ),
        (
            (
                "Arrange all the distinct numbers in a row. Count the orders where no "
                "two neighbours differ by exactly 1. A reversed order counts separately"
                " if it’s different."
            ),
            [
                (
                    [1, 2, 3, 4],
                    "Only [2, 4, 1, 3] and its reverse avoid consecutive neighbours.",
                ),
                (
                    [1, 3, 5],
                    "Every pair differs by at least 2, so all six orders work.",
                ),
                ([1, 2, 3], "Wherever 2 goes, it must sit next to 1 or 3."),
            ],
        ),
    ),
    "Breadth-first search": (
        (
            "Picture a message spreading one hop at a time. Visit everyone one hop away"
            " before anyone two hops away. A queue keeps that order. Mark each person "
            "when they join the queue so the first distance you record is the shortest."
        ),
        (
            (
                "Each list at index i names the nodes you can reach directly from i. "
                "Starting at 0, return the fewest hops to each node in index order. Use"
                " −1 for unreachable nodes."
            ),
            [
                (
                    [[1, 2], [3], [3], []],
                    "1 and 2 are one hop away. Either can take you to 3 in a second hop.",
                ),
                (
                    [[1], [0], []],
                    "You can go back and forth between 0 and 1, but there’s no path to 2.",
                ),
                (
                    [[2], [], [1]],
                    "Visit 2 before 1. Report distances in node order, so the answer is [0, 2, 1].",
                ),
            ],
        ),
        (
            (
                "Person 0 starts a rumour. Each hour, everyone who knows it tells the "
                "people in their list. How many hours until everyone knows? Return −1 "
                "if anyone is unreachable."
            ),
            [
                (
                    [[1, 2], [3], [3], []],
                    "1 and 2 hear it together after one hour. Either can tell 3 in hour two.",
                ),
                (
                    [[1], [2], [3], []],
                    "The rumour has to pass through three links in sequence.",
                ),
                (
                    [[1], [], [0]],
                    "2 can tell 0, but nobody can tell 2. The direction matters.",
                ),
            ],
        ),
    ),
    "Depth-first search": (
        (
            "Explore one path until there’s nowhere new to go, then return to the last "
            "fork. Mark each place when you enter it so a loop can’t trap you. Starting"
            " again from an unseen place lets you find another group."
        ),
        (
            (
                "Each list at index i gives the nodes you can visit directly from i. "
                "Return all nodes reachable from 0, including 0 itself, in ascending "
                "order."
            ),
            [
                (
                    [[2], [], [1, 3], [0]],
                    "0 leads to 2, which reaches 1 and 3. The link back to 0 adds nothing new.",
                ),
                (
                    [[1], [0], [3], [2]],
                    "Only 0 and 1 belong to the part you can reach from 0.",
                ),
                ([[], [0], [1]], "Other nodes can reach 0, but 0 has no way out."),
            ],
        ),
        (
            (
                "Person i lists their friends at index i. Friendships go both ways and "
                "friends of friends belong to the same group. Count the groups, "
                "including people with no friends."
            ),
            [
                (
                    [[1], [0, 2], [1], [4], [3]],
                    "0, 1 and 2 form one group through 1. The pair 3 and 4 forms another.",
                ),
                (
                    [[1], [0], [], []],
                    "One pair and two people on their own make three groups.",
                ),
                (
                    [[1, 2], [0, 2], [0, 1]],
                    "All three people are connected. Multiple paths still describe one group.",
                ),
            ],
        ),
    ),
    "Topological sort": (
        (
            "A task is ready when all its prerequisites are finished. Count how many "
            "each task still needs. Finishing a task reduces those counts for its "
            "followers. If work remains but nothing is ready, there’s a cycle."
        ),
        (
            (
                "Task i lists the tasks that must come after it. Queue the initially "
                "ready tasks in ascending order. Take from the front and append newly "
                "ready tasks in the order listed. Return the full order or [] if "
                "there’s a cycle."
            ),
            [
                (
                    [[2, 1], [3], [3], []],
                    "0 releases 2 before 1. Task 3 has to wait for both.",
                ),
                (
                    [[2], [], [3], []],
                    "0 and 1 start ready. When 0 releases 2, it joins the queue behind 1.",
                ),
                ([[1], [0]], "Each task waits for the other, so neither can start."),
            ],
        ),
        (
            (
                "Each list at index i names the tasks that can only start after task i finishes. Return True if you can "
                "finish every task while respecting all these requirements."
            ),
            [
                (
                    [[1, 2], [3], [3], []],
                    "Do 0 first, then 1 and 2 in either order, then 3.",
                ),
                (
                    [[1], [2], [1]],
                    "Task 0 can finish, but 1 and 2 are waiting for each other.",
                ),
                (
                    [[], [0]],
                    "Do task 1 before task 0. Task numbers don’t dictate execution order.",
                ),
            ],
        ),
    ),
    "Interval scheduling": (
        (
            "To fit as many meetings as possible into one room, choose the one that "
            "finishes first. That leaves the most time for later meetings. Skip any "
            "meeting that starts before your last choice ends."
        ),
        (
            (
                "Each meeting is [start, end]. Return the largest number you can attend"
                " without overlap. You may start a meeting exactly when the last one "
                "ends."
            ),
            [
                (
                    [[1, 4], [2, 3], [3, 5]],
                    "Choose [2, 3] and [3, 5]. Taking [1, 4] would block both.",
                ),
                (
                    [[0, 6], [1, 2], [2, 3], [4, 5]],
                    "Skipping the long meeting lets you attend three short ones.",
                ),
                (
                    [[1, 5], [2, 6], [3, 4]],
                    "Every pair overlaps, so you can attend only one.",
                ),
            ],
        ),
        (
            (
                "Each recording covers [start, end]. Merge recordings that overlap or "
                "touch and return the combined time ranges in start order."
            ),
            [
                (
                    [[1, 4], [3, 6], [8, 9]],
                    "The first two cover 1 through 6 continuously. The gap before 8 keeps the last one separate.",
                ),
                (
                    [[5, 7], [1, 3], [3, 5]],
                    "The middle range [3, 5] bridges the others, giving one recording from 1 to 7.",
                ),
                (
                    [[1, 8], [2, 3]],
                    "The shorter recording is already inside the longer one. The end stays at 8.",
                ),
            ],
        ),
    ),
    "Memoisation": (
        (
            "When you calculate Fibonacci numbers recursively, several branches ask for"
            " the same answers. Save each result under its input the first time you "
            "compute it. The next call with that input can return the saved value "
            "immediately."
        ),
        (
            (
                "Find the Fibonacci number at index n. Start with 0 and 1, then add the"
                " last two values to get the next. Use a cache to avoid recalculating "
                "earlier answers."
            ),
            [
                (
                    6,
                    "Counting from index 0, the sequence goes 0, 1, 1, 2, 3, 5, 8. Index 6 holds 8.",
                ),
                (7, "Add the values at indices 5 and 6 to get 5 + 8 = 13."),
                (2, "The first addition is 0 + 1, giving 1 again."),
            ],
        ),
        (
            (
                "How many ways can you climb exactly n steps if each move climbs 1 or "
                "3? Different move orders count separately. Staying still counts as one"
                " way to climb 0 steps."
            ),
            [
                (4, "You can climb 1 + 1 + 1 + 1, 1 + 3 or 3 + 1."),
                (
                    6,
                    "Use six 1s, two 3s, or one 3 and three 1s in four different orders. That gives six routes.",
                ),
                (2, "A three-step move would overshoot, so only 1 + 1 works."),
            ],
        ),
    ),
    "Tabulation": (
        (
            "Build answers from left to right. For each new score, decide whether to "
            "skip it or take it and skip its neighbour. Compare the best total so far "
            "with the new score plus the best total from two places back."
        ),
        (
            (
                "Pick numbers with the largest possible total, without taking "
                "neighbouring positions. Return the total. You may pick nothing."
            ),
            [
                ([4, 2, 4, 1], "Take both 4s. Skipping the 2 between them gives 8."),
                ([5, 11, 5], "The middle 11 beats the two ends combined."),
                (
                    [-4, -2, -8],
                    "Picking nothing scores 0, which beats every negative total.",
                ),
            ],
        ),
        (
            (
                "Each number is the cost to stand on that stair. Start at index 0 or 1 "
                "and move up one or two stairs at a time. Return the least you can pay "
                "to reach the free landing just beyond the list."
            ),
            [
                (
                    [10, 15, 20],
                    "Start on the 15 and jump two places straight to the landing.",
                ),
                (
                    [1, 9, 1, 9],
                    "Pay 1 at index 0 and 1 at index 2. Both jumps skip an expensive stair.",
                ),
                (
                    [5, 2],
                    "Start on the cheaper second stair, then step onto the landing.",
                ),
            ],
        ),
    ),
    "Knapsack": (
        (
            "Imagine packing a bag with a weight limit. For each item, compare leaving "
            "it out with taking its value plus the best you can fit in the remaining "
            "space. When you can take an item only once, update larger capacities first"
            " to avoid counting it twice."
        ),
        (
            (
                "Your bag holds 6 units of weight. Each item is [weight, value] with a "
                "positive weight. Return the greatest total value you can carry, using "
                "each item at most once."
            ),
            [
                (
                    [[2, 3], [3, 4], [4, 6]],
                    "Weights 2 and 4 fill the bag exactly. Their values add to 9.",
                ),
                (
                    [[6, 8], [3, 5], [3, 5]],
                    "Two separate 3-unit items earn 10 together, beating the single item worth 8.",
                ),
                (
                    [[4, 7], [7, 20]],
                    "The item worth 20 is too heavy. Take the 4-unit item and leave space unused.",
                ),
            ],
        ),
        (
            (
                "You have 6 tokens. Each offer is [price, reward] with a positive "
                "price. You can buy the same offer repeatedly. Return the largest "
                "reward within budget."
            ),
            [
                (
                    [[2, 3], [3, 4]],
                    "Buy the first offer three times for 9 points. Two of the second would give only 8.",
                ),
                (
                    [[4, 9], [2, 4]],
                    "One of each costs exactly 6 and earns 13, beating three smaller purchases.",
                ),
                (
                    [[4, 7], [5, 9]],
                    "Spend 5 for 9 points. The leftover token can’t buy anything.",
                ),
            ],
        ),
    ),
    "Common subsequences": (
        (
            "A subsequence keeps letters in order but allows gaps. Compare the ends of "
            "two words. Matching letters extend a shared sequence by one. If they "
            "differ, try dropping the last letter from either word and keep the better "
            "result."
        ),
        (
            (
                "Given two strings [a, b], return the length of the longest sequence of"
                " letters that appears in both in the same order. You may skip letters "
                "in either string."
            ),
            [
                (
                    ["abcde", "ace"],
                    "Skip b and d in the first word. That leaves “ace”, length 3.",
                ),
                (
                    ["abc", "cba"],
                    "Both words contain the same letters, but no two appear in the same order.",
                ),
                (["stone", "fork"], "The only shared letter is o."),
            ],
        ),
        (
            (
                "Given [a, b], delete one letter at a time from either string until the"
                " strings match. Return the fewest deletions in total. You can’t move "
                "or replace letters."
            ),
            [
                (
                    ["sea", "eat"],
                    "Delete s from “sea” and t from “eat”. Both now read “ea”.",
                ),
                (["abc", "ac"], "Deleting just b from the first string is enough."),
                (
                    ["ab", "xy"],
                    "No letters match. Delete all four to leave two empty strings.",
                ),
            ],
        ),
    ),
    "Union-find": (
        (
            "Give each person their own group to start. Follow the parent links to find"
            " a group’s representative. Joining two different representatives merges "
            "the groups. If both people already have the same representative, the group"
            " count stays put."
        ),
        (
            (
                "Five people numbered 0 to 4 start in separate groups. Each [a, b] "
                "joins their groups. Return the number of groups left, counting anyone "
                "still alone."
            ),
            [
                (
                    [[0, 1], [1, 2], [3, 4]],
                    "0, 1 and 2 end up together. The pair 3 and 4 forms the other group.",
                ),
                (
                    [[0, 1], [1, 2], [2, 0]],
                    "The last link stays inside the first group. People 3 and 4 are still separate.",
                ),
                (
                    [[0, 1], [2, 3], [1, 2], [3, 4]],
                    "The third link joins the two pairs. The last one brings in person 4.",
                ),
            ],
        ),
        (
            (
                "Five cities numbered 0 to 4 start with no roads. Add two-way roads in "
                "order. Return the first [a, b] whose cities already have a route "
                "between them, or None if every road is needed."
            ),
            [
                (
                    [[0, 1], [1, 2], [2, 0]],
                    "Before adding [2, 0], you can already drive from 2 to 0 through 1.",
                ),
                (
                    [[1, 3], [3, 1]],
                    "Reversing the endpoints doesn’t create a new connection on a two-way road.",
                ),
                (
                    [[0, 1], [2, 3], [1, 2]],
                    "The last road connects two previously separate pairs, so it’s needed too.",
                ),
            ],
        ),
    ),
    "Dijkstra": (
        (
            "Track the cheapest route found so far to each place. Visit the nearest "
            "unfinished place and see whether travelling through it improves a "
            "neighbour’s route. With no negative costs, the nearest place’s distance is"
            " now final."
        ),
        (
            (
                "There are five stops numbered 0 to 4. Each [from, to, cost] is a "
                "one-way trip with a nonnegative cost. Return the cheapest costs from 0"
                " in stop order, using None for unreachable stops."
            ),
            [
                (
                    [[0, 1, 3], [1, 2, 2], [0, 2, 8], [2, 3, 1], [3, 4, 1]],
                    "Going through 1 brings the cost to 2 down from 8 to 5. One more unit each gets you to 3 and 4.",
                ),
                (
                    [[0, 2, 0], [2, 4, 3]],
                    "The trip to 2 is free. Reaching 4 costs 3, while 1 and 3 are unreachable.",
                ),
                (
                    [[1, 0, 2], [0, 3, 4]],
                    "The first trip goes towards 0. From 0 you can reach only 3 and the start itself.",
                ),
            ],
        ),
        (
            (
                "A signal starts at station 0. Five stations are numbered 0 to 4. Each "
                "[from, to, delay] carries it one way with a positive delay. When does "
                "the last station receive it? Return −1 if any station is unreachable."
            ),
            [
                (
                    [[0, 1, 2], [0, 2, 3], [1, 3, 2], [2, 4, 3]],
                    "The two branches run at the same time. Station 3 hears at time 4 and station 4 at time 6.",
                ),
                (
                    [[0, 1, 5], [0, 2, 1], [2, 1, 1], [1, 3, 1], [1, 4, 1]],
                    "Station 1 hears via 2 at time 2, beating the direct signal. Both remaining stations hear at time 3.",
                ),
                (
                    [[0, 1, 2], [1, 2, 2], [2, 3, 2]],
                    "Nothing reaches station 4, so there’s no time when all five have the signal.",
                ),
            ],
        ),
    ),
    "Bellman-Ford": (
        (
            "When a trip can refund money, a route that looked expensive may still win."
            " Try every edge repeatedly, keeping any cheaper route. After enough passes"
            " to visit every stop once, another improvement signals a reachable loop "
            "that keeps cutting the cost."
        ),
        (
            (
                "Find the cheapest cost from stop 0 to stop 4, or None if no route "
                "exists. Each [from, to, cost] is a one-way trip between stops 0 to 4. "
                "Negative costs are allowed, but there are no negative-cost cycles."
            ),
            [
                (
                    [[0, 4, 5], [0, 1, 7], [1, 4, -4]],
                    "The direct trip costs 5. Going through 1 costs 7 − 4 = 3.",
                ),
                (
                    [[2, 4, 1], [1, 2, -3], [0, 1, 2]],
                    "Follow 0 → 1 → 2 → 4 for a total of 2 − 3 + 1 = 0. The trips are listed in reverse order.",
                ),
                (
                    [[0, 1, 2], [3, 4, -5]],
                    "There’s a cheap trip from 3 to 4, but you can’t get to 3.",
                ),
            ],
        ),
        (
            (
                "Starting at 0, can you repeat a loop of trades to reduce your total "
                "cost forever? Each [from, to, cost] is a one-way trade between points "
                "0 to 4. Return True or False."
            ),
            [
                (
                    [[0, 1, 3], [1, 2, -4], [2, 1, 1]],
                    "You can reach 1, then repeat 1 → 2 → 1. Each lap saves 3.",
                ),
                (
                    [[0, 1, -3], [1, 0, 3]],
                    "The first trade saves 3 but returning costs 3. Each lap breaks even.",
                ),
                (
                    [[0, 1, 2], [3, 4, -5], [4, 3, 1]],
                    "The loop between 3 and 4 saves money, but you can’t reach it from 0.",
                ),
            ],
        ),
    ),
    "Minimum spanning tree": (
        (
            "To connect a set of towns cheaply, consider roads from cheapest to most "
            "expensive. Buy a road only when it joins two groups that can’t already "
            "reach each other. Once every town is connected, any extra road is "
            "optional."
        ),
        (
            (
                "Connect all five towns numbered 0 to 4 using two-way roads [a, b, "
                "cost]. Return the lowest total construction cost, or −1 if you can’t "
                "connect everyone."
            ),
            [
                (
                    [[0, 1, 1], [1, 2, 2], [0, 2, 8], [2, 3, 3], [3, 4, 4]],
                    "Skip the road costing 8. The other four form a chain costing 1 + 2 + 3 + 4.",
                ),
                (
                    [[0, 1, 2], [0, 2, 2], [0, 3, 2], [0, 4, 2]],
                    "Four roads from town 0 reach every other town for 8 in total.",
                ),
                (
                    [[0, 1, 1], [1, 2, 1], [3, 4, 1]],
                    "No road joins the first three towns to the last two.",
                ),
            ],
        ),
        (
            (
                "Five sites numbered 0 to 4 have two-way cables [a, b, cost] with "
                "positive upkeep costs. How much can you save by removing cables while "
                "keeping every currently connected pair linked?"
            ),
            [
                (
                    [[0, 1, 1], [1, 2, 2], [0, 2, 8], [2, 3, 3], [3, 4, 4]],
                    "Remove the cable costing 8. Sites 0 and 2 can still communicate through 1.",
                ),
                (
                    [[0, 1, 2], [1, 2, 3], [0, 2, 6], [3, 4, 4]],
                    "The two groups can stay separate. Save 6 in the first group and keep the only cable in the second.",
                ),
                (
                    [[0, 1, 3], [1, 2, 4], [2, 3, 2], [3, 4, 1]],
                    "Every cable is the only link across part of the chain. Removing any one would disconnect sites.",
                ),
            ],
        ),
    ),
    "Trie": (
        (
            "Picture words as paths of letters. “an” and “at” both start down the a "
            "path, then split. Mark where a complete word ends so you can tell whether "
            "a path represents a word, the beginning of a longer word, or both."
        ),
        (
            (
                "Store lowercase words in nested dictionaries, one letter per level. "
                'Share common beginnings and put "#" mapped to True wherever a word '
                "ends. Return the outer dictionary."
            ),
            [
                (
                    ["an", "at"],
                    "Both words share one a entry. Under it, n and t each end a word.",
                ),
                (["a", "an"], "Mark a as a word even though the path continues to n."),
                (
                    ["go", "go"],
                    "The second “go” follows the same path. It adds no new keys.",
                ),
            ],
        ),
        (
            (
                "Count the different nonempty beginnings of the lowercase words. A "
                "whole word counts as one of its own prefixes. Count each prefix once "
                "across all words."
            ),
            [
                (
                    ["cat", "car"],
                    "The four prefixes are c, ca, cat and car. Both words share c and ca.",
                ),
                (
                    ["a", "an", "ant"],
                    "Following the longest word gives all three prefixes. The shorter words add nothing new.",
                ),
                (
                    ["go", "up"],
                    "The words share no first letter. Count g, go, u and up.",
                ),
            ],
        ),
    ),
    "Bit manipulation": (
        (
            "XOR compares two numbers one binary digit at a time. A bit is 1 wherever "
            "the digits differ. A number XOR itself gives 0, so equal pairs cancel even"
            " when their copies are far apart."
        ),
        (
            (
                "Every integer in the list occurs twice except one. Use XOR to return "
                "the number that occurs once."
            ),
            [
                (
                    [4, 2, 7, 4, 2],
                    "The two 4s cancel and the two 2s cancel. Only 7 remains.",
                ),
                ([3, 0, 3], "The 3s cancel, leaving 0 as the single value."),
                (
                    [-5, 8, 8],
                    "The matching 8s cancel even when the remaining value is negative.",
                ),
            ],
        ),
        (
            (
                "Two nonnegative integers [a, b] describe rows of on/off switches in "
                "binary. How many positions differ? Line up the bits on the right and "
                "fill missing positions with zeros."
            ),
            [
                (
                    [3, 5],
                    "In binary, 011 and 101 differ in the first two places. The final 1 matches.",
                ),
                ([8, 7], "1000 and 0111 differ in all four positions."),
                ([6, 6], "Both rows read 110, so no switch needs changing."),
            ],
        ),
    ),
    "String matching": (
        (
            "After matching part of a word, a mismatch doesn’t always send you back to "
            "the beginning. For example, “ababa” starts and ends with “aba”. The KMP "
            "table records how many letters you can reuse at each step."
        ),
        (
            (
                "Build the KMP prefix table. For each position, look at the text up to "
                "and including it. Record the length of the longest shorter string that"
                " is both its beginning and its ending. Use 0 if none matches."
            ),
            [
                (
                    "ababa",
                    "“aba” starts and ends with a. The full “ababa” starts and ends with “aba”, so the final entry is 3.",
                ),
                (
                    "aaaa",
                    "The beginning and ending may overlap. Each extra a extends the match by one.",
                ),
                (
                    "abac",
                    "The third letter gives a match of length 1. The final c breaks it, so the last entry returns to 0.",
                ),
            ],
        ),
        (
            (
                "Given [text, pattern] in lowercase letters, return every zero-based "
                "position where the nonempty pattern begins. Include overlapping "
                "matches, in order."
            ),
            [
                (
                    ["ababa", "aba"],
                    "Matches start at 0 and 2. The middle a belongs to both.",
                ),
                (["aaaa", "aa"], "Each of the first three letters can start a pair."),
                (
                    ["abc", "ac"],
                    "The a and c have a b between them, so there’s no continuous match.",
                ),
            ],
        ),
    ),
    "Fenwick tree": (
        (
            "Instead of saving every running total, save sums of overlapping blocks. At"
            " position i, the lowest set bit of i tells you the block size. To total a "
            "prefix, add the block ending there and jump back by its size until you "
            "reach 0."
        ),
        (
            (
                "Build a Fenwick tree for sums. Return a list starting with an unused "
                "0. At each position i from 1 to n, store the sum of the last i & -i "
                "values among the first i inputs."
            ),
            [
                (
                    [2, 3, 4, 1],
                    "Slot 2 stores 2 + 3, slot 3 stores 4 alone and slot 4 stores all four values, totalling 10.",
                ),
                (
                    [1, 2, 3, 4, 5, 6],
                    "Slot 4 totals the first four values. Slot 6 stores only 5 + 6, so those two slots together cover all six.",
                ),
                (
                    [5, -2, 1],
                    "Slot 2 includes the negative value, giving 3. Slot 3 holds the final 1.",
                ),
            ],
        ),
        (
            (
                "Use a Fenwick tree to add up the first half of the readings. If the "
                "count is odd, leave out the middle reading. Return the sum."
            ),
            [
                (
                    [2, 3, 4, 9, 8, 7],
                    "Take the first three readings. Slot 3 contributes 4 and slot 2 contributes 5, totalling 9.",
                ),
                (
                    [6, 1, 20, 2, 3],
                    "Five readings give two in the first half. Leave out the middle 20 and add 6 + 1.",
                ),
                ([4, -6, 8, 2], "Only the first two values count, so the total is −2."),
            ],
        ),
    ),
    "Segment tree": (
        (
            "Store the readings at the bottom of a tree. Each parent holds the sum of "
            "its two children. If a reading changes, only its ancestors need new "
            "totals. You can answer a range query by adding whole blocks that fit "
            "inside it."
        ),
        (
            (
                "For n readings, return a sum tree as a list of length 2n. Leave slot 0"
                " at zero and copy the readings into slots n onwards. Each parent i "
                "stores the sum at slots 2i and 2i + 1. Return [] for no readings."
            ),
            [
                (
                    [2, 3, 4, 1],
                    "The two pairs each total 5. Their parent at slot 1 stores 10, followed by both 5s and the original readings.",
                ),
                (
                    [2, 5, 7],
                    "The readings start at slot 3. Slot 2 adds 5 + 7, and slot 1 adds that 12 to 2.",
                ),
                ([4, -1], "The two leaves add to 3. Slot 0 stays unused."),
            ],
        ),
        (
            (
                "Set the reading at index n // 2 to zero, choosing the right middle for"
                " even n. Return the updated sum tree of length 2n. Slot 0 is unused, "
                "readings start at n and each parent adds its two children."
            ),
            [
                (
                    [2, 3, 4, 1],
                    "Zero the 4. The right pair drops from 5 to 1, so the root drops from 10 to 6.",
                ),
                (
                    [1, 2, 3],
                    "The middle reading is 2. After the change the leaves are 1, 0 and 3, totalling 4.",
                ),
                ([5, -3, 1], "Replacing −3 with zero raises the total from 3 to 6."),
            ],
        ),
    ),
    "Balanced trees": (
        (
            "If a search tree grows into a long chain, finding a key can take a full "
            "scan. A rotation moves a child up and its parent down while keeping the "
            "keys in order. Choosing middle keys when building a tree helps keep the "
            "two sides close in height."
        ),
        (
            (
                "Rotate the root to the right. Its left child becomes the new root and "
                "the old root becomes its right child. Keep every subtree in sorted "
                "order. Nodes are [value, left, right] or None. The left child exists."
            ),
            [
                (
                    [4, [2, None, [3, None, None]], [5, None, None]],
                    "2 moves up and 4 moves down. The 3 belongs between them, so it becomes the left child of 4.",
                ),
                (
                    [3, [2, [1, None, None], None], None],
                    "The chain 3 → 2 → 1 becomes a tree with 2 between its children 1 and 3.",
                ),
                (
                    [8, [4, None, None], None],
                    "4 takes the root position and 8 becomes its right child.",
                ),
            ],
        ),
        (
            (
                "Build a balanced search tree from sorted, distinct keys. In every "
                "slice, choose the key at index len(slice) // 2 as the root. Return "
                "[value, left, right] for each node and None for an empty branch."
            ),
            [
                (
                    [1, 2, 3, 4],
                    "Pick 3 as the upper middle. On the left, 2 has child 1. On the right, 4 stands alone.",
                ),
                (
                    [2, 5, 9],
                    "The middle key 5 becomes the root, with 2 on the left and 9 on the right.",
                ),
                (
                    [3, 8],
                    "For two keys, index 1 wins. The root is 8 and its left child is 3.",
                ),
            ],
        ),
    ),
}
