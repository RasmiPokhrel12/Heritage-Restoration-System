const STEPS = [
  ['preprocessing', 'Preparing the image'],
  ['damage_detection', 'Finding the damage'],
  ['restoration', 'Rebuilding missing parts'],
  ['enhancement', 'Sharpening fine detail'],
  ['recognition', 'Identifying the monument'],
  ['retrieval', 'Looking up its history'],
];

export default function PipelineProgress({ job }) {
  const current = job.status === 'done' ? STEPS.length : STEPS.findIndex(([k]) => k === job.stage);
  return (
    <ol className="steps" aria-live="polite">
      {STEPS.map(([key, label], i) => {
        let state = 'todo';
        if (i < current) state = 'done';
        else if (i === current) state = job.status === 'failed' ? 'failed' : 'active';
        return (
          <li key={key} className={`steps__item steps__item--${state}`}>
            <span className="steps__dot" aria-hidden="true" />
            {label}
            <span className="sr-only">{state === 'done' ? ' (finished)' : state === 'active' ? ' (in progress)' : ''}</span>
          </li>
        );
      })}
    </ol>
  );
}
