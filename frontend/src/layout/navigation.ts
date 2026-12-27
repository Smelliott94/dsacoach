import {
  House,
  Map as MapIcon,
  BookOpen,
  CodeXml,
  Trophy,
  ChartColumn,
  MessagesSquare,
} from "@lucide/svelte";
export const navigation = [
  { name: "Today", key: "t", icon: House },
  { name: "Roadmap", key: "r", icon: MapIcon },
  { name: "Lessons", key: "l", icon: BookOpen },
  { name: "Practice", key: "p", icon: CodeXml },
  { name: "Challenge", key: "c", icon: Trophy },
  { name: "Progress", key: "s", icon: ChartColumn },
  { name: "Interview", key: "i", icon: MessagesSquare },
] as const;
export type Page = (typeof navigation)[number]["name"];
