<script module lang="ts">
  // Permanent concept IDs, independent of the order of lessons in a release.
  export const mascots = [
    "Lion", // Linear scan
    "Rabbit", // Recursion
    "Fox", // Frequency counting
    "Parrot", // Prefix sums
    "Caterpillar", // In-place compaction
    "Hedgehog", // Hash sets
    "Hamster", // Hash tables
    "Two-hump camel", // Two pointers
    "Snake", // Sliding window
    "Frog", // Fast and slow pointers
    "Bat", // Binary search
    "Iguana", // Insertion sort
    "Seal", // Selection sort
    "Blowfish", // Bubble sort
    "Monkey", // Merge sort
    "Quarter horse", // Quicksort
    "Leopard", // Link reversal
    "Macaque", // Merging linked lists
    "Snail", // Stack
    "Queen bee", // Queue
    "Moose", // Monotonic stack
    "Mouse", // Monotonic deque
    "Turtle", // Tree traversal
    "T-Rex", // Tree height
    "Bear", // Binary search tree
    "Beaver", // Binary heap
    "Raccoon", // Running median
    "Spider", // Subsets
    "Penguin", // Permutations
    "Bird", // Breadth-first search
    "Dolphin", // Depth-first search
    "Turkey", // Topological sort
    "Ice bear", // Interval scheduling
    "Mammoth", // Memoisation
    "Tropical fish", // Tabulation
    "Kangaroo", // Knapsack
    "Crab", // Common subsequences
    "Unicorn", // Union-find
    "Dragon", // Dijkstra
    "Bison", // Bellman-Ford
    "Mosquito", // Minimum spanning tree
    "Tiger", // Trie
    "Butterfly", // Bit manipulation
    "Shark", // String matching
    "Flamingo", // Fenwick tree
    "Squid", // Segment tree
    "Badger", // Balanced trees
  ];

  // Fluent Emoji uses broader names for some of the illustrations.
  const artwork: Record<string, string> = {
    Caterpillar: "Bug",
    Iguana: "lizard",
    "Queen bee": "Honeybee",
    "Quarter horse": "horse",
  };

  export function mascotFile(name: string) {
    return (artwork[name] ?? name.toLowerCase().replaceAll(" ", "-")) + ".png";
  }
</script>

<script lang="ts">
  let { id, large = false }: { id: number; large?: boolean } = $props();
</script>

{#if mascots[id]}
  <img
    class={{ large }}
    src={"/concepts/" + mascotFile(mascots[id])}
    title={mascots[id]}
    alt=""
    width={large ? 96 : 36}
    height={large ? 96 : 36}
  />
{/if}

<style>
  img {
    object-fit: contain;
    vertical-align: middle;
    margin-right: 8px;
  }
  .large {
    margin: 0 0 0 auto;
    flex: none;
  }
  @media (max-width: 600px) {
    .large {
      width: 72px;
      height: 72px;
    }
  }
</style>
