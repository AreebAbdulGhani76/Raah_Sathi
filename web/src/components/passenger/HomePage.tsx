"use client";

import { Bus, LayoutGrid, MapPin, type LucideIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { KarachiScene } from "@/components/brand/illustrations";
import { useApi } from "@/lib/api";
import { searchLink, type SearchValues } from "@/lib/search";
import type { DatasetInfo } from "@/lib/types";
import { SearchForm } from "./SearchForm";
import { SentenceSearch } from "./SentenceSearch";

export function HomePage() {
  const router = useRouter();
  const search = (values: SearchValues) => router.push(searchLink(values));

  return (
    <div className="relative overflow-hidden bg-linear-to-b from-white to-[#eaf4f8]">
      <KarachiScene
        tone="day"
        className="absolute top-0 right-0 hidden h-[34rem] w-[60%] [mask-image:linear-gradient(to_right,transparent,black_28%)] lg:block"
      />
      <div className="relative mx-auto max-w-6xl px-4 pt-12 pb-14 sm:px-6 lg:pt-16">
        <div className="max-w-xl">
          <h1 className="text-secondary text-4xl leading-tight font-extrabold sm:text-5xl lg:text-6xl">
            Find Your Bus Route in <span className="text-primary">Karachi</span>
          </h1>
          <p className="text-secondary mt-4 text-xl font-bold">Simple. Smart. Reliable.</p>
          <p className="mt-3 max-w-md text-lg">
            Tell us where you want to go, and we&rsquo;ll find the local bus routes listed for you.
          </p>
        </div>
        {/* On small screens the picture stands between the words and the search. */}
        <KarachiScene tone="day" className="mt-6 h-52 w-full rounded-t-xl sm:h-[27rem] lg:hidden" />
        <div className="panel relative z-10 -mt-6 p-4 sm:p-6 lg:mt-28">
          <SearchForm onSearch={search} />
        </div>
        <div className="bg-card/80 mt-5 rounded-xl border p-4 backdrop-blur sm:p-6">
          <SentenceSearch onSearch={search} />
        </div>
        <Numbers />
      </div>
    </div>
  );
}

function Numbers() {
  const { data } = useApi<DatasetInfo>({ path: "/api/dataset/info" });
  if (!data) return <div className="mt-10 h-16" />;
  return (
    <dl aria-label="Dataset" className="mt-10 grid grid-cols-2 gap-6 sm:grid-cols-3">
      <Number icon={Bus} name="Routes" value={data.route_count} />
      <Number icon={MapPin} name="Stops" value={data.stop_count} />
      <Number
        icon={LayoutGrid}
        name="Bus Categories"
        value={Object.keys(data.category_counts).length}
      />
    </dl>
  );
}

function Number({ icon: Icon, name, value }: { icon: LucideIcon; name: string; value: number }) {
  return (
    <div className="flex items-center gap-4">
      <Icon aria-hidden="true" className="text-primary size-9" />
      <div className="flex flex-col-reverse">
        <dt className="text-muted-foreground">{name}</dt>
        <dd className="text-secondary text-3xl font-extrabold">{value}</dd>
      </div>
    </div>
  );
}
