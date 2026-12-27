<script module lang="ts">
  // Permanent concept IDs, independent of the order of lessons in a release.
  export const mascots =
    "snail rabbit Honeybee Bug crab hedgehog raccoon penguin frog turtle fox bird duck blowfish butterfly shark snake lizard panda elephant giraffe kangaroo monkey koala bear hamster mouse dog cat owl bat parrot flamingo octopus squid camel dolphin otter horse zebra tiger lion robot unicorn dragon whale seal".split(
      " ",
    );
</script>

<script lang="ts">
  let { id, large = false }: { id: number; large?: boolean } = $props();
</script>

{#if mascots[id]}
  <img
    class={{ large }}
    src={"/concepts/" + mascots[id] + ".png"}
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
