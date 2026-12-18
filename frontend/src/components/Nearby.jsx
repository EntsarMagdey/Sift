import { motion } from "framer-motion";
import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import { useResource } from "../hooks/useResource.js";
import { getArchive } from "../services/searchService.js";
import { documentPath } from "../utils/query.js";

const SHOWN = 6;

/**
 * The articles that stand next to this one in the archive. The map behind it puts articles that
 * use the same words close together (scripts/build_map.py), so neighbours share a subject.
 */
export function Nearby({ docId, reading }) {
  // The stage asked for the same map, so it is already loaded.
  const { data } = useResource("archive", getArchive);
  const here = data?.places.find(([id]) => id === docId);
  if (!here) return null;
  const [, x, y] = here;
  const nearest = data.places
    .filter(([id]) => id !== docId)
    .map(([id, px, py, title]) => ({ id, title, distance: Math.hypot(px - x, py - y) }))
    .toSorted((a, b) => a.distance - b.distance)
    .slice(0, SHOWN);

  return (
    <section aria-labelledby="nearby" className="no-print mt-16 border-t border-rule pt-10">
      <h2 id="nearby" className="title text-2xl">
        Nearby in the archive
      </h2>
      <p className="mt-1 mb-6 text-[15px] text-quiet">Articles that use the same words stand next to this one.</p>
      <ul className="grid gap-3 sm:grid-cols-2">
        {nearest.map((article, index) => (
          <motion.li
            key={article.id}
            initial={{ opacity: 0, y: 10 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.4, delay: index * 0.05 }}
          >
            <Link
              to={documentPath(article.id, reading)}
              className="group flex h-full items-center justify-between gap-4 rounded-2xl bg-sheet px-5 py-4 transition-colors hover:bg-wash"
            >
              <span className="title text-lg">{article.title}</span>
              <ArrowUpRight className="size-5 shrink-0 text-quiet transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-ink" aria-hidden />
            </Link>
          </motion.li>
        ))}
      </ul>
    </section>
  );
}
