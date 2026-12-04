import { PaperNav } from "@/components/paper/PaperNav";

export default function PaperLayout({ children }: { children: React.ReactNode }) {
  return (<><PaperNav />{children}</>);
}
