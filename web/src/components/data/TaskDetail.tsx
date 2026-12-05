import Image from "next/image";
import { Card, Notice } from "@/components/ui";
import type { BenchTask } from "@/lib/types";

function Question({ text }: { text: string }) {
  return (
    <p className="text-sm">
      {text.split("`").map((part, i) =>
        i % 2 ? (
          <code key={i} className="rounded bg-surface-2 px-1 font-mono text-xs">
            {part}
          </code>
        ) : (
          part
        ),
      )}
    </p>
  );
}

function Answer({ task }: { task: BenchTask }) {
  return (
    <details className="text-sm">
      <summary className="cursor-pointer text-ink focus-visible:outline-2 focus-visible:outline-ink">
        Show stored answer
      </summary>
      <p className="tabnum mt-2 font-mono text-xs">{task.answer.length ? task.answer.join(", ") : "NONE"}</p>
    </details>
  );
}

export function TaskDetail({ main, twin }: { main: BenchTask; twin: BenchTask | undefined }) {
  return (
    <div className="grid gap-6 md:grid-cols-2">
      <Card className="space-y-3">
        <h3 className="font-medium">Main task {main.id}</h3>
        <Image
          src={main.image}
          alt={`Main task ${main.id} pipe network, ${main.nFixtures} fixtures`}
          width={1024}
          height={1024}
          className="aspect-square w-full rounded-lg bg-white object-contain"
        />
        <Question text={main.question} />
        <Answer task={main} />
      </Card>
      {twin ? (
        <Card className="space-y-3">
          <h3 className="font-medium">Twin {twin.id}</h3>
          <Image
            src={twin.image}
            alt={`Twin ${twin.id} of ${main.id}, with valve ${twin.flip} flipped`}
            width={1024}
            height={1024}
            loading="lazy"
            className="aspect-square w-full rounded-lg bg-white object-contain"
          />
          <p className="text-sm">
            The twin flips valve <span className="font-mono">{twin.flip}</span>. Everything else is the same.
          </p>
          <Answer task={twin} />
        </Card>
      ) : (
        <div className="self-start">
          <Notice>This task has no twin.</Notice>
        </div>
      )}
    </div>
  );
}
